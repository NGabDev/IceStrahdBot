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


def test_se_acertar_chega_ao_mestre_e_nunca_a_mesa(luta, monkeypatch):  # noqa: F811
    dado(monkeypatch, 15)
    r = ok(luta(("monstro_atacar", {"qual": "Vulto", "golpe": 0}, NA_MESA)))
    assert r["golpes"][0]["efeito"]
    visto = " ".join(str(c.kwargs["embed"].to_dict()) for c in luta.discord.canal.send.call_args_list)
    assert r["golpes"][0]["efeito"][:25] not in visto and "Se acertar" not in visto
