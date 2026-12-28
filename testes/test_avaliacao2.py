"""O que a segunda avaliação às cegas achou (28/12/2026): desfazer, morte, condições e erros claros."""
import pytest

import bot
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


def test_se_acertar_chega_ao_mestre_e_nunca_a_mesa(luta, monkeypatch):  # noqa: F811
    dado(monkeypatch, 15)
    r = ok(luta(("monstro_atacar", {"qual": "Vulto", "golpe": 0}, NA_MESA)))
    assert r["golpes"][0]["efeito"]
    visto = " ".join(str(c.kwargs["embed"].to_dict()) for c in luta.discord.canal.send.call_args_list)
    assert r["golpes"][0]["efeito"][:25] not in visto and "Se acertar" not in visto


@pytest.mark.parametrize("campo, valor, diz", [("ca", 999, "0 a 99"), ("pv_maximo", 0, "1 a 9999"), ("bonus", 90, "-20 a 50"), ("nome", " ", "60 letras")])
def test_erro_diz_o_campo_e_o_limite(luta, campo, valor, diz):  # noqa: F811
    assert diz in erro(luta(("monstro_editar", {"qual": "Vulto", campo: valor})))


def test_dano_sem_resistencia_nao_repete_o_numero(luta):  # noqa: F811
    t = texto(do(luta, "monstro_dano", qual="2 lobos", quem=0, partes=[{"quanto": "3", "tipo": "corte"}], origem="comum"))
    assert "3 de corte" in t and "3 de corte →" not in t
