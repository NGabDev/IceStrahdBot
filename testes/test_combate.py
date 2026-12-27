"""/combate: painel do Mestre, monstros entrando e saindo no meio, e /iniciativa usando o combate montado."""
import asyncio
import json
import re
from unittest.mock import AsyncMock

import pytest

import bot
from icebot.fichas import ErroDeFicha, Ficha
from test_bot import dados_ficha, interacao, mesa  # noqa: F401 (mesa é fixture)


@pytest.fixture
def grupo(mesa):  # noqa: F811
    mesa.vincular(2, "Bia")
    mesa.salvar(Ficha(dados_ficha("Sem Dono")))
    return mesa


def mestre():
    it = interacao(9, mestre=True)
    it.response.send_modal, it.response.edit_message = AsyncMock(), AsyncMock()
    it.response.is_done = lambda: False
    return it


def iniciativa(**k):
    it = mestre()
    k.setdefault("quem", "combate")
    asyncio.run(bot.cmd_iniciativa.callback(it, **k))
    return it.response.send_message.call_args.kwargs["embed"].description


def test_rolar_so_um_personagem(grupo):
    it = mestre()
    asyncio.run(bot.cmd_iniciativa.callback(it, quem="bia"))
    k = it.response.send_message.call_args.kwargs
    assert "Bia" in k["embed"].title and "Ana" not in str(k["embed"].to_dict()) and not k["ephemeral"]
    assert bot.historico.ler()[-1]["ficha"] == "bia"
    it.followup.send.assert_not_awaited()
    with pytest.raises(ErroDeFicha):
        iniciativa(quem="ninguém")


def test_jogador_nao_escolhe_quem(grupo):
    with pytest.raises(ErroDeFicha, match="Mestre"):
        asyncio.run(bot.cmd_iniciativa.callback(interacao(1), quem="Bia"))
    assert asyncio.run(bot.completar_quem(interacao(1), "")) == []


