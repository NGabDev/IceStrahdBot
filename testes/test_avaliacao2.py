"""O que a segunda avaliação às cegas achou (28/12/2026): desfazer, morte, condições e erros claros."""
import pytest

import bot
from icebot.condicoes import contra
from test_bot import mesa  # noqa: F401 (mesa é fixture)
from test_ficha_monstro import ABRIR
from test_painel import NA_MESA, cli, ok, texto  # noqa: F401 (cli é fixture)
from test_vez import luta  # noqa: F401 (luta é fixture)

ANA = {"personagem": "Ana"}


def erro(respostas):
    assert respostas[0][0] == 400, respostas
    return respostas[0][1]["erro"]


def do(luta, comando, **campos):  # noqa: F811
    return ok(luta((comando, campos)))


def jogador(luta):  # noqa: F811
    return next(j for j in ok(luta("/api/estado"))["combate"]["jogadores"] if j["nome"].startswith("Ana"))


def dado(monkeypatch, n):
    monkeypatch.setattr("random.randint", lambda a, b: min(b, n))


def test_desfazer_traz_de_volta_quem_saiu_e_nao_o_dano_antigo(luta):  # noqa: F811
    do(luta, "monstro_dano", qual="Vulto", quem=0, partes=[{"quanto": "5", "tipo": "radiante"}], origem="magia")
    pv = ok(luta(ABRIR + "Vulto"))["pv"]
    do(luta, "combate_jogadores", quais=[])
    assert not jogador(luta)["dentro"]
    assert "saída de Ana" in ok(luta("/api/estado"))["combate"]["desfazer"]
    assert "saída de Ana" in texto(do(luta, "combate_desfazer"))
    assert jogador(luta)["dentro"] and ok(luta(ABRIR + "Vulto"))["pv"] == pv


def test_desfazer_traz_de_volta_o_monstro_com_a_vida_e_o_lugar_que_tinha(luta):  # noqa: F811
    do(luta, "monstro_dano", qual="Vulto", quem=0, partes=[{"quanto": "5", "tipo": "radiante"}], origem="magia")
    antes = [m for m in bot.combate.monstros]
    do(luta, "monstro_remover", qual="Vulto")
    assert "Vulto" not in [m["nome"] for m in bot.combate.monstros]
    do(luta, "combate_desfazer")
    assert bot.combate.monstros == antes
    do(luta, "combate_desfazer")  # e o dano de antes ainda se desfaz
    f = ok(luta(ABRIR + "Vulto"))
    assert f["pv"] == [f["pv_maximo"]]


def test_quem_so_entra_nao_vira_algo_para_desfazer(luta):  # noqa: F811
    todos = [j["chave"] for j in ok(luta("/api/estado"))["combate"]["jogadores"]]
    do(luta, "combate_jogadores", quais=todos)
    assert ok(luta("/api/estado"))["combate"]["desfazer"] == ""


def cair(luta):  # noqa: F811
    do(luta, "jogador_editar", **ANA, pv=0)


@pytest.mark.parametrize("n, morte", [(12, [1, 0]), (5, [0, 1]), (1, [0, 2])])
def test_teste_contra_a_morte_marca_sozinho(luta, monkeypatch, n, morte):  # noqa: F811
    cair(luta)
    assert jogador(luta)["morte"] == [0, 0]
    dado(monkeypatch, n)
    do(luta, "morte", **ANA)
    assert jogador(luta)["morte"] == morte
    do(luta, "combate_desfazer")
    assert jogador(luta)["morte"] == [0, 0]


def test_tres_marcas_e_20_natural(luta, monkeypatch):  # noqa: F811
    cair(luta)
    dado(monkeypatch, 12)
    for _ in range(4):
        r = do(luta, "morte", **ANA)
    assert jogador(luta)["morte"] == [3, 0] and "estável" in texto(r).lower()
    dado(monkeypatch, 20)
    do(luta, "morte", **ANA)
    assert jogador(luta)["pv"][0] == 1 and jogador(luta)["morte"] == [0, 0]


def test_de_pe_o_teste_nao_marca_nada(luta, monkeypatch):  # noqa: F811
    dado(monkeypatch, 5)
    do(luta, "jogador_editar", **ANA, pv=8)
    do(luta, "morte", **ANA)
    assert jogador(luta)["morte"] == [0, 0]


def test_dano_em_quem_esta_com_0_pv_e_uma_falha(luta):  # noqa: F811
    cair(luta)
    r = do(luta, "jogador_dano", **ANA, partes=[{"quanto": "1", "tipo": "corte"}])
    assert jogador(luta)["morte"] == [0, 1] and "crítico" in texto(r)


def test_mestre_acerta_as_marcas_na_mao_e_a_cura_apaga(luta):  # noqa: F811
    cair(luta)
    do(luta, "jogador_editar", **ANA, morte=[2, 1])
    assert jogador(luta)["morte"] == [2, 1]
    for ruim in ([4, 0], [1], "x", [True, 0]):
        erro(luta(("jogador_editar", ANA | {"morte": ruim})))
    do(luta, "jogador_editar", **ANA, pv=3)
    assert jogador(luta)["morte"] == [0, 0]
    assert bot.Combate(bot.combate.arq).feridos == bot.combate.feridos  # sobrevive a desligar


def test_se_acertar_chega_ao_mestre_e_nunca_a_mesa(luta, monkeypatch):  # noqa: F811
    dado(monkeypatch, 15)
    r = ok(luta(("monstro_atacar", {"qual": "Vulto", "golpe": 0}, NA_MESA)))
    assert r["golpes"][0]["efeito"]
    visto = " ".join(str(c.kwargs["embed"].to_dict()) for c in luta.discord.canal.send.call_args_list)
    assert r["golpes"][0]["efeito"][:25] not in visto and "Se acertar" not in visto


def test_condicoes_dizem_o_que_muda_no_ataque(luta):  # noqa: F811
    do(luta, "monstro_condicao", qual="2 lobos", quem=1, condicao="prone", nivel=1)
    m = next(m for m in ok(luta("/api/estado"))["combate"]["monstros"] if m["nome"] == "2 lobos")
    assert m["pesa"][0] == {"ataca": "", "apanha": ""}
    assert "desvantagem" in m["pesa"][1]["ataca"] and "5 pés" in m["pesa"][1]["apanha"]
    do(luta, "jogador_condicao", **ANA, condicao="restrained", nivel=1)
    assert "vantagem" in jogador(luta)["pesa"]["apanha"]


def test_contra_segue_os_efeitos_do_livro():
    from icebot.luta import EFEITOS
    for c, efeito in EFEITOS.items():
        assert bool(contra([c])) == ("quem o ataca" in efeito.lower() and c != "exhaustion"), c


@pytest.mark.parametrize("campo, valor, diz", [("ca", 999, "0 a 99"), ("pv_maximo", 0, "1 a 9999"), ("bonus", 90, "-20 a 50"), ("nome", " ", "60 letras")])
def test_erro_diz_o_campo_e_o_limite(luta, campo, valor, diz):  # noqa: F811
    assert diz in erro(luta(("monstro_editar", {"qual": "Vulto", campo: valor})))


def test_dano_sem_resistencia_nao_repete_o_numero(luta):  # noqa: F811
    t = texto(do(luta, "monstro_dano", qual="2 lobos", quem=0, partes=[{"quanto": "3", "tipo": "corte"}], origem="comum"))
    assert "3 de corte" in t and "3 de corte →" not in t
