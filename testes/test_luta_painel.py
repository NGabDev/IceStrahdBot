"""Botões da ficha do monstro: atacar, rolar iniciativa, dano por tipo e condições."""
import json

import pytest

import bot
from icebot.combate import Combate
from test_bot import mesa  # noqa: F401 (mesa é fixture)
from test_painel import cli, ok, texto  # noqa: F401 (cli é fixture)

ABRIR = "/api/monstro?nome="
MESA = {"canal": "77"}


@pytest.fixture
def luta(cli):  # noqa: F811
    ok(cli(("monstro_adicionar", {"quais": "3 bandidos, Vulto = espectro, Capanga +2"})))
    return cli


def test_condicao_diz_o_efeito_grava_e_respeita_imunidade(luta):
    r = texto(ok(luta(("monstro_condicao", {"qual": "3 bandidos", "quem": 2, "condicao": "prone", "nivel": 1}, MESA))))
    assert "caído" in r and "vantagem" in r and not luta.discord.canal.send.called
    assert Combate(bot.combate.arq).monstros[0]["condicoes"] == [{}, {}, {"prone": 1}]
    assert "caído" in json.dumps(ok(luta("/api/estado"))["combate"], ensure_ascii=False)
    r = texto(ok(luta(("monstro_condicao", {"qual": "Vulto", "condicao": "poisoned", "nivel": 1}))))
    assert "imune" in r and ok(luta(ABRIR + "Vulto"))["condicoes"] == [{}]
    ok(luta(("monstro_condicao", {"qual": "3 bandidos", "quem": 2, "condicao": "prone", "nivel": 0})))
    assert ok(luta(ABRIR + "3 bandidos"))["condicoes"] == [{}, {}, {}]


def test_condicao_estragada_no_arquivo_nao_trava(luta):
    d = json.loads(bot.combate.arq.read_text("utf-8"))
    for i, ruim in enumerate(([{"x": 1}], "nada", [{"prone": "sim"}])):
        d["monstros"][i]["condicoes"] = ruim
    bot.combate.arq.write_text(json.dumps(d), "utf-8")
    bot.combate = Combate(bot.combate.arq)
    assert ok(luta(ABRIR + "3 bandidos"))["condicoes"] == [{}, {}, {}]
