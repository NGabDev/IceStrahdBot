"""Espaços de magia na Mesa: conjurar gasta, Desfazer devolve, e uma versão nova da ficha volta a mandar."""
import json

import pytest

import bot
from icebot.combate import Combate
from test_bot import mesa  # noqa: F401 (mesa é fixture)
from test_magias import maga  # noqa: F401 (maga é fixture)
from test_painel import cli, ok, texto  # noqa: F401 (cli é fixture)
from test_vez import luta  # noqa: F401 (luta é fixture)


@pytest.fixture
def usa(maga):  # noqa: F811
    """Ana: 1º nível 2 de 3 na ficha, 2º nível 1 de 1."""
    bot.achar("ana").c["magic"]["spellSlots"]["level2"] = {"max": 1, "remaining": 1}
    return maga


def espacos(cli):  # noqa: F811
    return next(f for f in ok(cli("/api/estado"))["fichas"] if f["chave"] == "ana")["espacos"]


def magia(cli, nome="Burning Hands", **k):  # noqa: F811
    return ok(cli(("magia", {"personagem": "Ana", "magia": nome} | k)))


def test_conjurar_gasta_um_e_desfazer_devolve(usa):
    assert espacos(usa) == [[1, 2, 3, 2], [2, 1, 1, 1]]  # nível, restam, total, na ficha
    r = magia(usa, espaco=1)
    assert espacos(usa) == [[1, 1, 3, 2], [2, 1, 1, 1]] and "1 de 3" in texto(r) and len(r["golpes"]) == 1
    assert ok(usa("/api/ficha?nome=ana"))["magias"]["espacos"] == [[1, 1, 3], [2, 1, 1]]
    assert "magia de Ana" in ok(usa("/api/estado"))["combate"]["desfazer"]
    ok(usa(("combate_desfazer", {})))
    assert espacos(usa)[0] == [1, 2, 3, 2]


def test_espaco_maior_gasta_o_maior_e_lembra_da_regra(usa):
    r = magia(usa, espaco=2)
    assert [e[1] for e in espacos(usa)] == [2, 0] and "2º" in texto(r) and "some" in texto(r)


def test_sem_espaco_avisa_e_deixa(usa):
    for _ in range(2):
        magia(usa, espaco=1)
    r = magia(usa, espaco=1)
    assert "Sem espaço" in texto(r) and r["golpes"] and espacos(usa)[0][1] == 0
    ok(usa(("combate_desfazer", {})))  # o que não gastou não vira passo para desfazer
    assert espacos(usa)[0][1] == 1


def test_sem_gastar_nao_muda_nada(usa):
    magia(usa)
    magia(usa, espaco=0)
    magia(usa, "Acid Splash")
    assert espacos(usa)[0][1] == 2 and ok(usa("/api/estado"))["combate"]["desfazer"] == ""


@pytest.mark.parametrize("nome, espaco", [("Acid Splash", 1), ("Burning Hands", 3), ("Fireball", 1), ("Burning Hands", 10), ("Burning Hands", "1"), ("Burning Hands", True)])
def test_pedido_errado_nao_rola_nem_gasta(usa, nome, espaco):
    antes = len(bot.historico.ler(50))
    assert usa(("magia", {"personagem": "Ana", "magia": nome, "espaco": espaco}))[0][0] == 400
    assert espacos(usa)[0][1] == 2 and len(bot.historico.ler(50)) == antes


def test_espaco_menor_que_a_magia_e_recusado(usa):
    bot.achar("ana").c["magic"]["spells"].append({"name": "Scorching Ray", "level": 2, "prepared": True})
    assert usa(("magia", {"personagem": "Ana", "magia": "Scorching Ray", "espaco": 1}))[0][0] == 400
    assert [e[1] for e in espacos(usa)] == [2, 1]


def test_ataque_de_magia_tambem_gasta(usa):
    campos = {"personagem": "Ana", "arma": "Ray of Sickness", "magia": "Ray of Sickness", "espaco": 1}
    r = ok(usa(("ataque", campos)))
    assert espacos(usa)[0][1] == 1 and len(r["golpes"]) == 1 and "1 de 3" in texto(r)
    assert usa(("ataque", campos | {"arma": "não existe"}))[0][0] == 400 and espacos(usa)[0][1] == 1
    assert usa(("ataque", campos | {"magia": "Fireball"}))[0][0] == 400


def test_corrigir_na_mao_ate_o_total(usa):
    ok(usa(("espacos", {"personagem": "Ana", "nivel": 1, "restam": 3})))
    assert espacos(usa)[0] == [1, 3, 3, 2]
    for nivel, restam in ((1, 4), (5, 0), (1, -1)):
        assert usa(("espacos", {"personagem": "Ana", "nivel": nivel, "restam": restam}))[0][0] == 400
    ok(usa(("combate_desfazer", {})))
    assert espacos(usa)[0][1] == 2


def test_fica_guardado_depois_do_combate_e_da_queda(usa):
    magia(usa, espaco=1)
    ok(usa(("combate_encerrar", {})))
    assert espacos(usa)[0][1] == 1
    bot.combate.abrir(["ana"])
    assert espacos(usa)[0][1] == 1 and Combate(bot.combate.arq).gastos == bot.combate.gastos != {}


def test_funciona_sem_combate(usa):
    ok(usa(("combate_encerrar", {})))
    magia(usa, espaco=1)
    assert espacos(usa)[0][1] == 1


def test_ficha_nova_volta_a_valer(usa):
    magia(usa, espaco=1)
    bot.achar("ana").exportada = "2030-01-01T10:00:00Z"
    assert espacos(usa)[0][1] == 2
    magia(usa, espaco=1)
    assert espacos(usa)[0][1] == 1


@pytest.mark.parametrize("ruim", ["x", [], {"ana": 1}, {"ana": {"versao": 1, "restam": {}}}, {"ana": {"versao": "", "restam": {"1": -2}}}, {"ana": {"versao": "", "restam": {"a": 1}}}])
def test_arquivo_estragado_nao_derruba(tmp_path, ruim):
    arq = tmp_path / "combate.json"
    arq.write_text(json.dumps({"aberto": True, "jogadores": ["ana"], "gastos": ruim}), "utf-8")
    c = Combate(arq)
    assert c.aberto and c.gastos == {}
