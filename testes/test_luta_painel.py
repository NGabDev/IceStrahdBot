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


def test_espectro_toma_espadada_e_a_conta_fica_gravada(luta):
    r = ok(luta(("monstro_dano", {"qual": "Vulto", "partes": [{"quanto": "9", "tipo": "corte"}], "origem": "comum"}, MESA)))
    assert "metade" in texto(r) and "22 → **18" in texto(r) and not luta.discord.canal.send.called
    assert Combate(bot.combate.arq).monstros[1]["pv"] == [18]
    ok(luta(("monstro_dano", {"qual": "Vulto", "partes": [{"quanto": "9", "tipo": "corte"}, {"quanto": "5", "tipo": "radiante"}, {"quanto": "30", "tipo": "veneno"}],
                              "origem": "magica"})))
    assert ok(luta(ABRIR + "Vulto"))["pv"] == [4]
    r = ok(luta(("monstro_dano", {"qual": "Vulto", "partes": [{"quanto": "2d6+10", "tipo": ""}], "origem": "comum"})))
    assert "0 PV" in texto(r) and ok(luta(ABRIR + "Vulto"))["pv"] == [0]


def test_dano_so_em_um_do_grupo(luta):
    ok(luta(("monstro_dano", {"qual": "3 bandidos", "quem": 1, "partes": [{"quanto": "4", "tipo": "corte"}], "origem": "comum"})))
    assert ok(luta(ABRIR + "3 bandidos"))["pv"] == [11, 7, 11]


def test_iniciativa_de_um_monstro(luta):
    r = ok(luta(("monstro_iniciativa", {"qual": "Vulto"}, MESA)))
    assert "Vulto" in texto(r) and not luta.discord.canal.send.called  # a ordem ainda não foi mostrada
    total = bot.combate.monstro("Vulto")["total"]
    assert total is not None and bot.combate.monstro("Capanga")["total"] is None
    ok(luta(("combate_rolar", {}, MESA)))
    assert bot.combate.monstro("Vulto")["total"] == total  # rolar a de todos mantém
    ok(luta(("monstro_iniciativa", {"qual": "Vulto"}, MESA)))
    assert luta.discord.canal.send.call_count == 2 and "Ordem" in luta.discord.canal.send.call_args.kwargs["embed"].title


def test_condicao_estragada_no_arquivo_nao_trava(luta):
    d = json.loads(bot.combate.arq.read_text("utf-8"))
    for i, ruim in enumerate(([{"x": 1}], "nada", [{"prone": "sim"}])):
        d["monstros"][i]["condicoes"] = ruim
    bot.combate.arq.write_text(json.dumps(d), "utf-8")
    bot.combate = Combate(bot.combate.arq)
    assert ok(luta(ABRIR + "3 bandidos"))["condicoes"] == [{}, {}, {}]
