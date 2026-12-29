"""A janelinha do Owlbear: o que ela pode mostrar, o código da sala e a rota pública."""
import json

import pytest

import bot
from icebot import sala
from test_bot import mesa  # noqa: F401 (mesa é fixture)

CAMPOS = {"aberto", "rodada", "vez", "depois", "ordem", "mudou_ha"}


@pytest.fixture
def luta(mesa):  # noqa: F811
    """Um combate cheio de segredo: disfarce, PV, CA, notas, condições, iniciativa e gastos de magia."""
    c = bot.combate
    c.abrir(["ana"])
    c.adicionar([("Vulto", 7, "vampiro"), ("Capanga", 2, "sem ficha"), ("2 lobos", 2, "Lobo")])
    c.rolados = {"ana": [31415, "d20 (18) + 777"]}
    for nome, total in (("Vulto", 31999), ("Capanga", 31222), ("2 lobos", 31111)):
        c.monstro(nome)["total"] = total
    c.editar("Vulto", {"ca": 87, "pv_maximo": 4321, "pv": [4242], "notas": "foge para a cripta", "texto": "**CA:** 87 mordida secreta"}, None)
    c.condicao("Vulto", 0, "poisoned", 1)
    c.mudar_pv("ana", 6789)
    c.condicao_de_jogador("ana", "frightened", 1)
    c.gastos = {"ana": {"versao": "versao-da-ficha", "restam": {"1": 97}}}
    c.lembrar("dano de 555 em Vulto", "m:Vulto")
    c.rolado, c.vez, c.rodada, c.frente = True, "m:Vulto", 3, ["j:ana"]
    c.gravar()
    return c


def publica(mudou_ha=42):
    return sala.publica(bot.combate, bot.ordem_do_combate(), mudou_ha)


# --- o que pode sair -------------------------------------------------------------
def test_mostra_so_nomes_vez_depois_e_rodada(luta):
    assert publica() == {"aberto": True, "rodada": 3, "vez": 0, "depois": 1, "ordem": ["Vulto", "Ana", "Capanga", "2 lobos"], "mudou_ha": 42}


def test_nada_do_mestre_vaza(luta):
    guardado, saiu = luta.arq.read_text("utf-8"), json.dumps(publica(), ensure_ascii=False)
    segredos = ("vampiro", "Lobo", "sem ficha", "87", "4321", "4242", "cripta", "mordida", "poisoned", "6789", "frightened", "versao-da-ficha",
                "97", "555", "31415", "31999", "31222", "31111", "777", "m:", "j:", "ana")
    assert [s for s in segredos if s not in guardado] == []  # o segredo existe mesmo: o teste olha para algo
    assert [s for s in segredos if s in saiu] == []
    assert not [n for n in ("envenenad", "amedrontad", "caiu", "pv", "ca\"", "total", "quem") if n in saiu.lower()]


def test_campo_novo_no_combate_nao_sai_sozinho(luta):
    """A resposta é montada campo a campo: o que alguém acrescentar amanhã fica de fora até ser escolhido."""
    luta.segredo = "o conde"
    for m in luta.monstros:
        m["segredo"] = "o conde"
    ordem = [o | {"segredo": "o conde"} for o in bot.ordem_do_combate()]
    r = sala.publica(luta, ordem, 0)
    assert r.keys() == CAMPOS and "conde" not in json.dumps(r)
    assert all(type(n) is str for n in r["ordem"])


def test_antes_da_iniciativa_nao_diz_quem_vai_entrar(luta):
    luta.rolado = False
    assert publica() == {"aberto": False}
    luta.rolado, luta.aberto = True, False
    assert publica() == {"aberto": False}


def test_monstro_que_ainda_nao_rolou_nao_aparece(luta):
    luta.adicionar([("Emboscada", 1, "sem ficha")])
    assert "Emboscada" not in json.dumps(publica())


def test_ordem_pronta_mas_ninguem_comecou(luta):
    luta.vez, luta.rodada = None, 0
    r = publica()
    assert (r["vez"], r["depois"], r["rodada"]) == (None, None, 0) and len(r["ordem"]) == 4


def test_quem_caiu_fica_na_lista_sem_marca_e_o_depois_pula(luta):
    luta.dar_a_vez(bot.ordem_do_combate(), "j:ana")
    antes = publica()
    luta.editar("Capanga", {"pv_maximo": 9, "pv": [0]}, None)
    r = publica()
    assert r["ordem"] == antes["ordem"] and r["ordem"][r["depois"]] == "2 lobos"
    assert r.keys() == CAMPOS


def test_diz_os_mesmos_nomes_que_o_discord(luta):
    for quem in ("m:Vulto", "j:ana", "m:Capanga", "m:2 lobos"):
        luta.dar_a_vez(bot.ordem_do_combate(), quem)
        r, e = publica(), bot.painel_da_vez()
        assert e.title == f"▶️ Vez de {r['ordem'][r['vez']]}" and e.description == f"Rodada {r['rodada']} · depois: {r['ordem'][r['depois']]}"


def test_sozinho_na_luta_nao_ha_depois(luta):
    luta.escolher([])
    for nome in ("Capanga", "2 lobos"):
        luta.remover(nome)
    r = publica()
    assert r["ordem"] == ["Vulto"] and r["vez"] == 0 and r["depois"] is None


def test_todos_sairam_e_a_vez_perdida(luta):
    luta.vez = "m:quem já saiu"
    assert publica()["vez"] is None and publica()["depois"] is None
    luta.escolher([])
    for m in list(luta.monstros):
        luta.remover(m["nome"])
    assert publica() == {"aberto": False}
