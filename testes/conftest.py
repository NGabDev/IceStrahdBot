import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

import bot
from icebot.historico import Historico
from icebot.ice5e import Pedidos


@pytest.fixture(autouse=True)
def sem_tocar_nos_dados_reais(tmp_path, monkeypatch):
    monkeypatch.setattr(bot, "historico", Historico(tmp_path / "historico.jsonl"))
    monkeypatch.setattr(bot, "pedidos", Pedidos(tmp_path / "pedidos.json"))
