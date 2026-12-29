"""Aba Magias: o que a ficha tem, o que cada magia rola e o que chega ao alvo."""
import re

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
    assert g["direto"] and 6 <= g["danos"][0][0] <= 15  # os três dardos
    assert maga(("magia", {"personagem": "Ana", "magia": "Detect Magic"}))[0][0] == 200  # sem dado: só avisa a mesa que conjurou


def test_magia_que_nao_esta_na_ficha(maga):
    assert maga(("magia", {"personagem": "Ana", "magia": "Fireball"}))[0][0] == 400


def test_golpes_de_le_teste_e_cura():
    assert golpes_de("**Teste de resistência: Destreza, CD 13** · passou: metade\n**Dano: 9** de fogo\n-# 3d6")[0] == {
        "total": None, "critico": False, "falha": False, "danos": [[9, "fogo"]], "efeito": "", "salva": "Destreza", "cd": 13, "metade": True}
    assert golpes_de("**Cura: 7 PV**")[0]["cura"] == 7


# --- magia num espaço maior ------------------------------------------------------
def no(nome, espaco, mod=3, nivel=20):
    r = magias.no_espaco(magias.ler(PAGINA[nome], nivel, mod), espaco)
    return [x["dados"] for x in r["rolagens"]], r["vezes"]


@pytest.mark.parametrize("nome, espaco, dados, vezes", [
    ("Burning Hands", 1, ["3d6"], 1), ("Burning Hands", 3, ["5d6"], 1), ("Cure Wounds", 4, ["4d8+3"], 1), ("Sleep", 2, ["7d8"], 1),
    ("False Life", 3, ["1d4+14"], 1), ("Magic Missile", 1, ["1d4+1"], 3), ("Magic Missile", 3, ["1d4+1"], 5), ("Scorching Ray", 2, ["2d6"], 3),
    ("Scorching Ray", 9, ["2d6"], 10), ("Hail of Thorns", 5, ["5d10"], 1), ("Hail of Thorns", 9, ["6d10"], 1), ("Flame Blade", 3, ["3d6"], 1),
    ("Flame Blade", 4, ["4d6"], 1), ("Flame Blade", 7, ["5d6"], 1), ("Spiritual Weapon", 4, ["2d8+3"], 1), ("Melf's Acid Arrow", 3, ["5d4", "3d4"], 1),
    ("Lightning Arrow", 5, ["6d8", "4d8"], 1), ("Disintegrate", 7, ["13d6+40"], 1), ("Ice Storm", 6, ["4d8", "4d6"], 1), ("Wall of Ice", 8, ["14d6", "7d6"], 1),
    ("Arcane Hand", 6, ["6d8", "4d6"], 1), ("Call Lightning", 5, ["5d10", "1d10"], 1), ("Wall of Thorns", 7, ["8d8", "8d8"], 1), ("Fireball", 9, ["14d6"], 1),
    ("Chain Lightning", 8, ["10d8"], 1), ("Bless", 5, ["1d4"], 1), ("Hex", 5, ["1d6"], 1), ("Searing Smite", 2, ["2d6"], 1),
])
def test_cada_espaco_rola_os_seus_dados(nome, espaco, dados, vezes):
    assert no(nome, espaco) == (dados, vezes)


@pytest.mark.parametrize("nivel, feixes", [(1, 1), (5, 2), (11, 3), (20, 4)])
def test_feixes_do_raio_mistico(nivel, feixes):
    assert no("Eldritch Blast", 0, nivel=nivel) == (["1d10"], feixes)


# o texto da base diz que a magia cresce, e o leitor não tem como saber qual dado: fica como no espaço normal, com o aviso
SEM_CONTA = {"Delayed Blast Fireball", "Elemental Weapon", "Flame Strike"}


def test_todas_as_magias_com_dados_em_todos_os_espacos():
    """Refaz a conta a partir da frase da base, por outro caminho, e mostra o que ficou de fora (rode com -s)."""
    nao_leu, outra_coisa, contas = {}, {}, 0
    for nome, texto in PAGINA.items():
        lida = magias.ler(texto, 20, 3)
        frase = next((li.replace("*", "") for li in texto.split("\n") if "Em níveis superiores" in li), "")
        if not lida["rolagens"] or not frase:
            assert not lida["sobe"] and not lida["falta"], nome
            continue
        if lida["falta"]:
            (nao_leu if lida["falta"] == "dados" else outra_coisa)[nome] = frase
            assert all(no(nome, e) == no(nome, 1) for e in range(1, 10)), nome
            continue
        contas += 1
        desde, cada = int(re.search(r"acima do (\d)º", frase)[1]), 2 if "dois níveis" in frase else 1
        assert re.search(rf"\b{desde}º nível", texto.split("\n__")[0].split("Em níveis superiores")[0]), nome  # o nível da frase é o da magia
        ganho = sum(int(n) for n in re.findall(r"(?:\+|em )(\d+)(?=d\d| PV| dardo| raio)", frase.split("até o máximo")[0]))
        antes, vezes = no(nome, desde)
        for espaco in range(desde + 1, 10):
            depois, mais = no(nome, espaco)
            subiu = sum(int(d.split("d")[0]) - int(a.split("d")[0]) + int((d.split("+") + ["0"])[1]) - int((a.split("+") + ["0"])[1]) for a, d in zip(antes, depois)) + mais - vezes
            juntas = 2 if re.search(r"os dois (danos|tipos)", frase) else 1
            assert subiu == ganho * juntas * ((espaco - desde) // cada) or "máximo" in frase, (nome, espaco, antes, depois)
            for d in depois:
                rolar(d)
    print(f"\n{contas} magias com a conta feita. Não soube ler: {nao_leu}\nMuda outra coisa, não os dados: {sorted(outra_coisa)}")
    assert set(nao_leu) == SEM_CONTA and contas >= 50


def test_conjurar_num_espaco_maior(usa_ana):
    bot.achar("ana").c["magic"]["spells"] += [{"name": n, "level": 1, "prepared": True} for n in ("Magic Missile", "Bless", "Guiding Bolt")]
    r = ok(usa_ana(("magia", {"personagem": "Ana", "magia": "Burning Hands", "espaco": 2})))
    m = r["mensagens"][0]
    assert "(2º nível)" in m["titulo"] and "4d6" in m["texto"] and "some" not in r["mensagens"][1]["texto"]
    cheio, meio = map(int, re.search(r"\*\*Falhou: (\d+)\*\* de fogo · \*\*Passou: (\d+)\*\*", m["texto"]).groups())
    assert meio == cheio // 2 and "metade" not in m["texto"]
    g, = r["golpes"]
    assert g["metade"] and g["danos"] == [[cheio, "fogo"]] and g["salva"] == "Destreza"
    m = ok(usa_ana(("magia", {"personagem": "Ana", "magia": "Magic Missile", "espaco": 2})))["mensagens"][0]
    um = re.search(r"\*\*Dano: (\d+)\*\* de energia\n-# 4 dardos: ([\d +]+) = (\d+)", m["texto"])
    assert um and um[1] == um[3] and sum(map(int, um[2].split(" + "))) == int(um[1]) and um[2].count("+") == 3
    assert "veja na regra" in ok(usa_ana(("magia", {"personagem": "Ana", "magia": "Bless", "espaco": 2})))["mensagens"][1]["texto"]


def test_ataque_num_espaco_maior(usa_ana):
    bot.achar("ana").c["magic"]["spells"] += [{"name": n, "level": n_, "prepared": True} for n, n_ in (("Guiding Bolt", 1), ("Scorching Ray", 2))]
    bot.achar("ana").c["magic"]["spellSlots"]["level3"] = {"max": 9, "remaining": 9}
    atacar = lambda nome, **k: ok(usa_ana(("ataque", {"personagem": "Ana", "arma": nome, "magia": nome} | k)))["mensagens"][0]  # noqa: E731
    textos = [atacar("Guiding Bolt", espaco=3) for _ in range(30)]
    assert all("(3º nível)" in m["titulo"] for m in textos) and any("6d6" in m["texto"] for m in textos)
    raios = atacar("Scorching Ray", espaco=3)
    assert raios["texto"].count("**Ataque:") == 4 and "4º raio" in raios["texto"]
    assert atacar("Scorching Ray", espaco=2)["texto"].count("**Ataque:") == 3
    assert "nível" not in atacar("Fire Bolt")["titulo"]


@pytest.fixture
def usa_ana(maga):
    bot.achar("ana").c["magic"]["spellSlots"]["level2"] = {"max": 9, "remaining": 9}
    return maga
