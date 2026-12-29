"""Botões e janelas não dependem da memória: valem depois de reiniciar o bot, no PC e na nuvem."""
import asyncio
import json
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock

import discord
import pytest

import bot
from icebot.fichas import Ficha
from test_bot import dados_ficha
from test_nuvem import MESA, MESTRE, mesa, pedido, usar  # noqa: F401 (mesa é fixture)


def no_pc(nome, tipo=3, quem=1, mestre=False, valores=None, **dados):
    it = SimpleNamespace(type=discord.InteractionType(tipo), user=SimpleNamespace(id=quem, display_name="p"), guild_id=MESA,
                         permissions=SimpleNamespace(manage_guild=mestre), client=SimpleNamespace(guild_id_da_mesa=MESA),
                         message=SimpleNamespace(id=time.time()), command=None, edit_original_response=AsyncMock(),
                         data={"custom_id": nome, "component_type": 2 if valores is None else 3, "values": valores or [], **dados},
                         followup=SimpleNamespace(send=AsyncMock()))
    it.response = SimpleNamespace(send_message=AsyncMock(), edit_message=AsyncMock(), send_modal=AsyncMock(), defer=AsyncMock(), is_done=lambda: False)
    asyncio.run(bot.Bot.on_interaction(SimpleNamespace(), it))
    return it


@pytest.fixture
def pc(tmp_path, monkeypatch):
    a = bot.Arquivo(tmp_path / "f", tmp_path / "v.json")
    a.salvar(Ficha(dados_ficha("Ana")))
    a.vincular(1, "Ana")
    monkeypatch.setattr(bot, "arquivo", a)
    return a


def test_painel_do_combate_de_ontem_funciona_no_pc(pc):
    bot.combate.abrir(["ana"])
    it = no_pc("encerrar", mestre=True)
    it.response.edit_message.assert_awaited_once()
    assert not bot.combate.aberto
    bot.combate.abrir(["ana"])
    it = no_pc("encerrar")
    assert "Só o Mestre" in it.response.send_message.call_args.args[0] and bot.combate.aberto


def test_nenhuma_tela_fica_guardada_na_memoria_do_bot():
    """Guardada, a biblioteca também responderia ao clique, em dobro."""
    async def ir():
        return bot.PainelCombate().is_finished(), bot.JanelaMonstros().is_finished()
    assert asyncio.run(ir()) == (True, True)


def intrometer(mesa):  # noqa: F811
    """Outra cópia do bot grava o combate logo depois da próxima leitura desta."""
    ler, uma = mesa.banco.mudancas, []

    def lido(versoes):
        r = ler(versoes)
        if not uma:
            uma.append(1)
            versao, texto = mesa.banco.arquivos["dados/combate.json"]
            d = json.loads(texto)
            d["monstros"].append({"nome": "De outra cópia", "bonus": 1, "de": "x", "total": None, "quantos": 1})
            mesa.banco.arquivos["dados/combate.json"] = (versao + 1, json.dumps(d))
        return r
    mesa.banco.mudancas = lido


def test_janela_de_monstros_tenta_de_novo_quando_perde_a_corrida(mesa):  # noqa: F811
    usar(mesa, "combate", MESTRE)
    intrometer(mesa)
    r = mesa.atender(pedido(5, {"custom_id": "monstros", "components": [{"type": 1, "components": [{"type": 4, "custom_id": "quais", "value": "Capanga +2"}]}]}, MESTRE))
    assert "instante" not in json.dumps(r, ensure_ascii=False)
    assert {m["nome"] for m in json.loads(mesa.banco.arquivos["dados/combate.json"][1])["monstros"]} == {"De outra cópia", "Capanga"}
