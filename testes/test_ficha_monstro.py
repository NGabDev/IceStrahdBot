"""Ficha do monstro que está no combate: abre e edita pelo painel. A mudança vale só naquele combate."""
import json

import pytest

import bot
from icebot.combate import Combate
from test_bot import mesa  # noqa: F401 (mesa é fixture)
from test_painel import cli, ok  # noqa: F401 (cli é fixture)

ABRIR = "/api/monstro?nome="


@pytest.fixture
def luta(cli):  # noqa: F811
    ok(cli(("monstro_adicionar", {"quais": "3 lobos, Capanga +2, Vulto = vampiro"})))
    return cli


def editar(cli, **campos):  # noqa: F811
    return cli(("monstro_editar", {"qual": "3 lobos"} | campos))[0]


def test_abre_com_os_numeros_do_livro(luta):
    f = ok(luta(ABRIR + "3 lobos"))
    assert f["nome"] == "3 lobos" and f["ca"] == 13 and f["pv_maximo"] == 11 and f["pv"] == [11, 11, 11] and f["bonus"] == 2
    assert "Mordida" in f["texto"] and not f["texto_mudado"]
    assert "ampiro" in ok(luta(ABRIR + "Vulto"))["de"]


def test_monstro_so_com_bonus_abre_em_branco(luta):
    f = ok(luta(ABRIR + "Capanga"))
    assert f["ca"] is None and f["pv"] == [None] and f["pv_maximo"] is None and f["texto"] == ""
    ok(luta(("monstro_editar", {"qual": "Capanga", "pv_maximo": 20, "ca": 14, "texto": "**Clava:** +4"})))
    f = ok(luta(ABRIR + "Capanga"))
    assert f["pv"] == [20] and f["ca"] == 14 and f["texto"] == "**Clava:** +4"


def test_cada_mudanca_fica_gravada_e_sobrevive_a_queda(luta):
    for campos in ({"pv": [11, 4, 0]}, {"ca": 15}, {"notas": "o do meio fugiu"}, {"bonus": 5}, {"total": 17}):
        assert editar(luta, **campos)[0] == 200
    m = Combate(bot.combate.arq).monstros[0]
    assert (m["pv"], m["ca"], m["notas"], m["bonus"], m["total"]) == ([11, 4, 0], 15, "o do meio fugiu", 5, 17)
    f = ok(luta(ABRIR + "3 lobos"))
    assert f["pv"] == [11, 4, 0] and "**CA:** 15" in f["texto"]  # o texto não desmente o campo
    e = ok(luta("/api/estado"))["combate"]["monstros"][0]
    assert e["pv"] == [11, 4, 0] and e["ca"] == 15 and "texto" not in e


def test_mudar_o_maximo_ajusta_quem_estava_inteiro(luta):
    editar(luta, pv=[11, 4, 0])
    editar(luta, pv_maximo=20)
    assert ok(luta(ABRIR + "3 lobos"))["pv"] == [20, 4, 0]
    editar(luta, pv_maximo=3)
    assert ok(luta(ABRIR + "3 lobos"))["pv"] == [3, 3, 0]


def test_texto_editado_e_volta_ao_original(luta):
    original = ok(luta(ABRIR + "3 lobos"))["texto"]
    editar(luta, texto="Só meu")
    f = ok(luta(ABRIR + "3 lobos"))
    assert f["texto"] == "Só meu" and f["texto_mudado"]
    assert "Mordida" in bot.monstros.buscar("lobo", 1)[0]["texto"]  # o monstro do livro não muda
    editar(luta, texto=None)
    assert ok(luta(ABRIR + "3 lobos"))["texto"] == original


def test_trocar_o_nome(luta):
    assert editar(luta, nome="Alcateia")[0] == 200
    f = ok(luta(ABRIR + "Alcateia"))
    assert f["pv"] == [11, 11, 11] and "Mordida" in f["texto"]
    status, r = luta(("monstro_editar", {"qual": "Alcateia", "nome": "vulto"}))[0]
    assert status == 400 and "já" in r["erro"]


def test_valor_errado_nao_grava(luta):
    antes = bot.combate.arq.read_text("utf-8")
    for campos in ({"pv": [1, 2]}, {"pv": [1, 2, "x"]}, {"pv": [1, 2, -1]}, {"pv": [1, 2, 12]}, {"ca": "alta"}, {"ca": True}, {"pv_maximo": 0}, {"nome": " "},
                   {"bonus": 999}, {"texto": "x" * 50_000}, {}):
        assert editar(luta, **campos)[0] == 400, campos
    assert luta(("monstro_editar", {"qual": "Ninguém", "ca": 1}))[0][0] == 400
    assert luta(ABRIR + "Ninguém")[0][0] == 400
    assert bot.combate.arq.read_text("utf-8") == antes


def test_nada_da_edicao_vai_para_a_mesa(luta):
    assert luta(("monstro_editar", {"qual": "Vulto", "notas": "fraco a sol", "pv": [1]}, {"canal": "77"}))[0][0] == 200
    assert not luta.discord.canal.send.called
    ok(luta(("combate_rolar", {}, {"canal": "77"})))
    visto = luta.discord.canal.send.call_args.kwargs["embed"].description
    assert "sol" not in visto and "ampiro" not in visto and "PV" not in visto


def test_combate_salvo_antes_desta_funcao_ou_estragado_ainda_abre(luta):
    d = json.loads(bot.combate.arq.read_text("utf-8"))
    d["monstros"][0] |= {"pv": "muitos", "ca": [], "pv_maximo": -3, "notas": 5, "texto": {}, "quantos": 99999}
    del d["monstros"][1]["quantos"]
    bot.combate.arq.write_text(json.dumps(d), "utf-8")
    bot.combate = Combate(bot.combate.arq)
    f = ok(luta(ABRIR + "3 lobos"))
    assert f["ca"] == 13 and f["pv_maximo"] == 11 and set(f["pv"]) == {11} and f["notas"] == ""
    assert ok(luta(ABRIR + "Capanga"))["pv"] == [None]
