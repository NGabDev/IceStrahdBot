"""O que a terceira passada do QA achou (29/12), na Mesa: PV temporários, exaustão 4 e morte na hora."""
import json

import pytest

import bot
from icebot import painel
from icebot.combate import Combate
from icebot.fichas import Ficha
from test_avaliacao import dano, jogador
from test_bot import dados_ficha, mesa  # noqa: F401 (mesa é fixture)
from test_painel import cli, ok, texto  # noqa: F401 (cli é fixture)
from test_vez import luta as luta_do_painel  # noqa: F401


@pytest.fixture
def luta(luta_do_painel):  # noqa: F811
    """muda(função) troca a ficha da Ana antes de bater nela."""
    def muda(como):
        d = dados_ficha("Ana")
        como(d["character"])
        bot.arquivo.salvar(Ficha(d))
        return luta_do_painel
    return muda


def com_temporarios(n):
    return lambda c: c["combat"]["hitPoints"].update(temporary=n)


def exausta(c):
    c["combat"]["exhaustion"] = 4


def area(cli, quanto):  # noqa: F811
    return texto(ok(cli(("dano_area", {"alvos": [{"quem": "j:ana", "n": 0, "passou": False}], "partes": [{"quanto": quanto, "tipo": "fogo"}], "origem": "magia"}))))


# --- PV temporários (PDF 199)
def test_pv_temporarios_caem_antes_dos_outros(luta):
    cli = luta(com_temporarios(10))  # noqa: F811
    dito = texto(ok(cli(("jogador_dano", dano("6")))))
    assert jogador(cli)["pv"] == [38, 38] and jogador(cli)["temp"] == 4 and "temporários: 10 → **4**" in dito
    dito = texto(ok(cli(("jogador_dano", dano("6")))))
    assert jogador(cli)["pv"] == [36, 38] and jogador(cli)["temp"] == 0 and "38 → **36 PV**" in dito
    assert Combate(bot.combate.arq).feridos["ana"]["temp"] == 0  # não voltam se o bot reiniciar
    ok(cli(("combate_desfazer", {})))
    assert jogador(cli)["temp"] == 4 and jogador(cli)["pv"] == [38, 38]


@pytest.mark.parametrize("bater", [lambda cli, n: texto(ok(cli(("jogador_dano", dano(str(n)))))), area])
def test_morte_na_hora_desconta_os_temporarios(luta, bater):
    cli = luta(com_temporarios(10))  # noqa: F811
    assert "morre na hora" not in bater(cli, 80)  # 80 - 10 - 38 = 32, menos que 38
    assert jogador(cli)["pv"][0] == 0 and jogador(cli)["temp"] == 0
    ok(cli(("combate_desfazer", {})))
    assert jogador(cli)["temp"] == 10
    assert "morre na hora" in bater(cli, 86)


def test_temporario_que_segura_tudo_nao_marca_falha_em_quem_esta_caido(luta):
    def caida(c):
        c["combat"]["hitPoints"].update(current=0, temporary=10)
    cli = luta(caida)  # noqa: F811
    ok(cli(("jogador_dano", dano("6"))))
    assert jogador(cli)["morte"] == [0, 0] and jogador(cli)["temp"] == 4
    ok(cli(("jogador_dano", dano("6"))))
    assert jogador(cli)["morte"] == [0, 1]


def test_temporario_estragado_no_arquivo_volta_ao_da_ficha(tmp_path):
    arq = tmp_path / "combate.json"
    for ruim in (-1, "9", True, 10**9):
        arq.write_text(json.dumps({"feridos": {"ana": {"pv": 3, "condicoes": {}, "versao": "x", "temp": ruim}}}), "utf-8")
        assert Combate(arq).feridos["ana"] == {"pv": 3, "condicoes": {}, "versao": "x"}


def test_descanso_longo_acaba_com_os_temporarios(luta):
    cli = luta(com_temporarios(10))  # noqa: F811
    ok(cli(("combate_encerrar", {})))
    ok(cli(("descanso_longo", {"quais": ["ana"]})))
    assert painel.temporarios_de(bot, bot.arquivo.fichas["ana"]) == 0


# --- exaustão 4 (PDF 292): o PV máximo é a metade em toda tela
@pytest.mark.parametrize("bater", [lambda cli, n: texto(ok(cli(("jogador_dano", dano(str(n)))))), area])
def test_exaustao_4_vale_metade_na_mesa_tambem(luta, bater):
    cli = luta(exausta)  # noqa: F811
    assert jogador(cli)["pv"] == [19, 19]
    assert "morre na hora" not in bater(cli, 20) and jogador(cli)["pv"] == [0, 19]
    ok(cli(("combate_desfazer", {})))
    assert "morre na hora" in bater(cli, 38)


def test_exaustao_posta_na_mesa_corta_e_tirar_nao_cura(luta):
    cli = luta(lambda c: None)  # noqa: F811
    ok(cli(("jogador_condicao", {"personagem": "Ana", "condicao": "exhaustion", "nivel": 4})))
    assert jogador(cli)["pv"] == [19, 19]
    ok(cli(("jogador_dano", dano("5"))))
    ok(cli(("jogador_condicao", {"personagem": "Ana", "condicao": "exhaustion", "nivel": 0})))
    assert jogador(cli)["pv"] == [14, 38]


# --- quem morreu na hora não é mandado testar
def test_morte_na_hora_nao_pede_teste_ao_jogador(luta):
    cli = luta(lambda c: None)  # noqa: F811
    ok(cli(("jogador_dano", dano("80"))))
    assert jogador(cli)["morte"] == [0, 3]
    ok(cli(("combate_desfazer", {})))
    assert jogador(cli)["morte"] == [0, 0] and jogador(cli)["pv"] == [38, 38]
    area(cli, 80)
    assert jogador(cli)["morte"] == [0, 3]


# --- o que fica guardado não se perde em outro golpe
def test_area_nao_devolve_os_temporarios_ja_gastos(luta):
    cli = luta(com_temporarios(10))  # noqa: F811
    area(cli, 12)
    assert jogador(cli)["temp"] == 0 and jogador(cli)["pv"] == [36, 38]
    area(cli, 5)
    assert jogador(cli)["temp"] == 0 and jogador(cli)["pv"] == [31, 38]


def test_area_nao_libera_outro_teste_contra_a_morte(luta):
    cli = luta(lambda c: c["combat"]["hitPoints"].update(current=0))  # noqa: F811
    c = bot.combate
    c.vez, c.rodada = "j:ana", 2
    c.ferido("ana", bot.arquivo.fichas["ana"].versao)
    c.marcar_teste("ana")
    area(cli, 3)
    assert c.testou_agora("ana")


def rapido(cli, monkeypatch, dado):  # noqa: F811
    """Os dois lobos atacam a Ana, com dano médio (7 cada um)."""
    monkeypatch.setattr("icebot.dados.random.randint", lambda a, b: min(b, dado))
    g = next(i for i, g in enumerate(ok(cli("/api/monstro?nome=2 lobos"))["golpes"]) if "ordida" in g["nome"])
    return texto(ok(cli(("monstros_atacar", {"qual": "2 lobos", "golpe": g, "alvos": [{"quem": "j:ana", "n": 0}], "medio": True}))))


def test_turno_rapido_tira_antes_os_temporarios(luta, monkeypatch):
    cli = luta(com_temporarios(10))  # noqa: F811
    rapido(cli, monkeypatch, 15)
    assert jogador(cli)["temp"] == 0 and jogador(cli)["pv"] == [34, 38]
    rapido(cli, monkeypatch, 15)
    assert jogador(cli)["temp"] == 0 and jogador(cli)["pv"] == [20, 38]
    ok(cli(("combate_desfazer", {}), ("combate_desfazer", {})))
    assert jogador(cli)["temp"] == 10 and jogador(cli)["pv"] == [38, 38]


def test_turno_rapido_que_mata_na_hora_marca_as_falhas(luta, monkeypatch):
    def fraca(c):
        c["combat"]["hitPoints"].update(current=1, maximum=6)
    cli = luta(fraca)  # noqa: F811
    assert "morre na hora" in rapido(cli, monkeypatch, 15) and jogador(cli)["morte"] == [0, 3]


# --- sair da exaustão 4 não cura (PDF 292: o que cai é o máximo)
def test_sair_da_exaustao_4_nao_devolve_pv(luta):
    cli = luta(lambda c: None)  # noqa: F811
    exausta = lambda n: ("jogador_condicao", {"personagem": "Ana", "condicao": "exhaustion", "nivel": n})  # noqa: E731
    ok(cli(exausta(4)))
    assert jogador(cli)["pv"] == [19, 19]
    ok(cli(("jogador_editar", {"personagem": "Ana", "pv": 30}), exausta(3)))
    assert jogador(cli)["pv"] == [19, 38]
    ok(cli(("combate_desfazer", {}), ("combate_desfazer", {}), ("combate_desfazer", {})))
    assert jogador(cli)["pv"] == [38, 38]
