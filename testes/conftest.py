import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

import bot
from icebot.historico import Historico
from icebot.link import Links


@pytest.fixture(autouse=True)
def sem_tocar_nos_dados_reais(tmp_path, monkeypatch):
    monkeypatch.setattr(bot, "historico", Historico(tmp_path / "historico.jsonl"))
    monkeypatch.setattr(bot, "links", Links(tmp_path / "links.json"))
