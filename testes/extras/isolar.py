"""Os testes longos usam as fichas reais: aqui os links saem do caminho, para nunca consultar o Ice5e nem trocar a ficha de alguém."""
import sys
import tempfile
from pathlib import Path

import bot

sys.path.append(str(Path(__file__).resolve().parent.parent))
from portas import soltar_portas

soltar_portas()

bot.combate = bot.Combate(Path(tempfile.mkdtemp()) / "combate.json")
bot.links = bot.link.Links(Path(tempfile.mkdtemp()) / "links.json")


async def _proibido(url):
    raise AssertionError("teste tentou consultar o Ice5e")


baixar_de_verdade = bot.link.baixar  # só para falar com um site de mentira
bot.link.baixar = _proibido
