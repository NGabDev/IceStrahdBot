"""Aba Magias: o que a ficha tem, o que cada magia rola e o que chega ao alvo."""
import pytest

import bot
from icebot import magias
from icebot.dados import rolar
from icebot.painel import golpes_de
from test_bot import mesa  # noqa: F401 (mesa é fixture)
from test_painel import cli, ok  # noqa: F401 (cli é fixture)
from test_vez import luta  # noqa: F401 (luta é fixture)

PAGINA = {e["nome"].rsplit("(", 1)[1][:-1]: e["texto"] for e in bot.regras.entradas if e["tipo"] == "Magia" and e["nome"].endswith(")")}


def ler(nome, nivel=2, mod=3):
    r = magias.ler(PAGINA[nome], nivel, mod)
    return r["salva"], r["metade"], [tuple(x.values()) for x in r["rolagens"]]


@pytest.mark.parametrize("nome, certo", [
    ("Burning Hands", ("Destreza", True, [("3d6", "dano", "fogo")])),
    ("Sacred Flame", ("Destreza", False, [("1d8", "dano", "radiante")])),
    ("Acid Splash", ("Destreza", False, [("1d6", "dano", "ácido")])),
    ("Cure Wounds", ("", False, [("1d8+3", "cura", "")])),
    ("Healing Word", ("", False, [("1d4+3", "cura", "")])),
    ("False Life", ("", False, [("1d4+4", "temporarios", "")])),
    ("Magic Missile", ("", False, [("1d4+1", "dano", "energia")])),
    ("Sleep", ("", False, [("5d8", "outro", "")])),
    ("Guidance", ("", False, [("1d4", "outro", "")])),
    ("Faerie Fire", ("Destreza", False, [])),
    ("Entangle", ("Força", False, [])),
    ("Shield", ("", False, [])),
])
def test_le_o_que_a_magia_rola(nome, certo):
    assert ler(nome) == certo


@pytest.mark.parametrize("nivel, dados", [(4, "1d8"), (5, "2d8"), (10, "2d8"), (11, "3d8"), (17, "4d8")])
def test_truque_cresce_com_o_nivel(nivel, dados):
    assert ler("Sacred Flame", nivel)[2][0][0] == dados


def test_modificador_negativo_e_sem_conjuracao():
    assert ler("Cure Wounds", mod=-1)[2] == [("1d8-1", "cura", "")]
    assert ler("Cure Wounds", mod=None)[2] == []  # sem o atributo, a conta sairia errada


def test_toda_pagina_de_magia_e_lida_sem_quebrar():
    for nome, texto in PAGINA.items():
        for r in magias.ler(texto, 20, 5)["rolagens"]:
            rolar(r["dados"])
            assert r["tipo"] == "" or r["tipo"] in magias.luta.TIPOS, nome


@pytest.fixture
def maga(luta):  # noqa: F811
    f = bot.achar("ana")
    m = lambda n, nivel, **k: {"name": n, "level": nivel, "prepared": True} | k  # noqa: E731
    f.c["magic"] = {"spellcastingAbility": "intelligence", "spellSlots": {"level1": {"max": 3, "remaining": 2}}, "spells": [
        m("Sleep", 1), m("Fire Bolt", 0), m("Burning Hands", 1), m("Cure Wounds", 1), m("Detect Magic", 1, prepared=False, ritual=True), m("Magia Inventada", 1),
        m("Ray of Sickness", 1), m("Acid Splash", 0), "lixo", {"level": 1}]}
    return luta


def test_ficha_traz_as_magias(maga):
    r = ok(maga("/api/ficha?nome=ana"))["magias"]
    assert r["cd"] == 11 and r["ataque"] == 3 and r["espacos"] == [[1, 2, 3]]
    por = {m["valor"]: m for m in r["lista"]}
    assert [m["nivel"] for m in r["lista"]] == sorted(m["nivel"] for m in r["lista"]) and len(por) == 8
    assert por["Fire Bolt"]["nome"] == "Raio de Fogo" and por["Fire Bolt"]["ataque"] == "Fire Bolt" and por["Fire Bolt"]["rolagens"] == []
    assert por["Burning Hands"]["salva"] == "Destreza" and "cone" in por["Burning Hands"]["texto"]
    assert not por["Detect Magic"]["preparada"] and por["Detect Magic"]["ritual"]
    assert por["Magia Inventada"]["texto"] == "" and por["Magia Inventada"]["rolagens"] == []


def test_quem_nao_tem_magia_vem_vazio(luta):  # noqa: F811
    assert ok(luta("/api/ficha?nome=ana"))["magias"]["lista"] == []


def test_magia_com_teste_chega_ao_alvo(maga):
    r = ok(maga(("magia", {"personagem": "Ana", "magia": "Burning Hands"})))
    g, = r["golpes"]
    assert g["salva"] == "Destreza" and g["cd"] == 11 and g["metade"] and 3 <= g["danos"][0][0] <= 18 and g["danos"][0][1] == "fogo"
    assert "CD 11" in r["mensagens"][0]["texto"]


def test_cura_e_as_outras(maga):
    g, = ok(maga(("magia", {"personagem": "Ana", "magia": "Cure Wounds"})))["golpes"]
    assert 1 <= g["cura"] <= 8 and g["danos"] == []
    assert ok(maga(("magia", {"personagem": "Ana", "magia": "Sleep"})))["golpes"] == []
    bot.achar("ana").c["magic"]["spells"].append({"name": "Magic Missile", "level": 1, "prepared": True})
    g, = ok(maga(("magia", {"personagem": "Ana", "magia": "Magic Missile"})))["golpes"]
    assert g["direto"] and 2 <= g["danos"][0][0] <= 5
    assert maga(("magia", {"personagem": "Ana", "magia": "Detect Magic"}))[0][0] == 200  # sem dado: só avisa a mesa que conjurou


def test_magia_que_nao_esta_na_ficha(maga):
    assert maga(("magia", {"personagem": "Ana", "magia": "Fireball"}))[0][0] == 400


def test_golpes_de_le_teste_e_cura():
    assert golpes_de("**Teste de resistência: Destreza, CD 13** · passou: metade\n**Dano: 9** de fogo\n-# 3d6")[0] == {
        "total": None, "critico": False, "falha": False, "danos": [[9, "fogo"]], "efeito": "", "salva": "Destreza", "cd": 13, "metade": True}
    assert golpes_de("**Cura: 7 PV**")[0]["cura"] == 7
