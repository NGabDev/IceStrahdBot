import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent)]

from portas import soltar_portas

soltar_portas()  # antes de qualquer teste abrir um laço

import pytest

import bot
from icebot.combate import Combate
from icebot.historico import Historico
from icebot.link import Links
from icebot.sala import Sala
from icebot.sessoes import Sessoes


@pytest.fixture(autouse=True)
def sem_tocar_nos_dados_reais(tmp_path, monkeypatch):
    monkeypatch.setattr(bot, "historico", Historico(tmp_path / "historico.jsonl"))
    monkeypatch.setattr(bot, "combate", Combate(tmp_path / "combate.json"))
    monkeypatch.setattr(bot, "sessoes", Sessoes(tmp_path / "sessoes.json"))
    monkeypatch.setattr(bot, "sala", Sala(tmp_path / "sala.json"))
    monkeypatch.setattr(bot, "links", Links(tmp_path / "links.json"))
    if hasattr(bot.monstros, "usar"):
        bot.monstros.usar(None)  # os monstros da mesa são do Mestre: os testes usam só os inventados
