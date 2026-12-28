"""Teste do bot no Vercel: o Discord chama um endereço nosso a cada comando, sem ficar conectado.

Usa os mesmos comandos do bot.py. Por enquanto, só /regra e /regras.
"""
import asyncio
import json
import os
import time
import urllib.request
from pathlib import Path
from types import SimpleNamespace

import discord
from discord import app_commands
from nacl.exceptions import BadSignatureError
from nacl.signing import VerifyKey

import bot
from icebot.historico import Historico
from icebot.painel import quadro

COMANDOS = {c.name: c for c in (bot.cmd_regra, bot.cmd_regras)}
SO_QUEM_PEDIU = 64
_medidas = {"acordou_agora": True, "lista": ""}


class SemHistorico(Historico):
    """O disco do Vercel não guarda nada: o histórico vai precisar de banco."""
    def __init__(self):
        super().__init__(Path("historico.jsonl"))

    def registrar(self, *_, **__) -> None:
        pass


def preparar() -> None:
    bot.historico = SemHistorico()


def confere(publica: str, assinatura: str, quando: str, corpo: bytes) -> bool:
    """O pedido veio mesmo do Discord?"""
    try:
        VerifyKey(bytes.fromhex(publica)).verify(quando.encode() + corpo, bytes.fromhex(assinatura))
        return True
    except (ValueError, TypeError, BadSignatureError):
        return False


def acordou_agora() -> bool:
    """Verdadeiro só no primeiro pedido desde que o Vercel ligou esta cópia."""
    agora, _medidas["acordou_agora"] = _medidas["acordou_agora"], False
    return agora


def demora(pedido: dict) -> int:
    """Milissegundos desde que o Discord criou o pedido: já conta a viagem e o tempo de acordar."""
    return round(time.time() * 1000 - discord.utils.snowflake_time(int(pedido["id"])).timestamp() * 1000)


class Interacao:
    """Faz o papel da interação do Discord e guarda a resposta."""
    command = None

    def __init__(self):
        self.user = SimpleNamespace(id=0, display_name="")
        self.response = SimpleNamespace(send_message=self._mandar)
        self.dados = {}

    async def _mandar(self, texto: str = "", *, embed=None, ephemeral: bool = False) -> None:
        self.dados = {"allowed_mentions": {"parse": []}}
        if texto:
            self.dados["content"] = texto
        if embed:
            self.dados["embeds"] = [embed.to_dict()]
        if ephemeral:
            self.dados["flags"] = SO_QUEM_PEDIU


def atender(pedido: dict) -> dict:
    if pedido["type"] == 1:
        return {"type": 1}
    dados = pedido.get("data", {})
    opcoes = {o["name"]: o.get("value") for o in dados.get("options", [])}
    if dados.get("name") not in COMANDOS or pedido["type"] not in (2, 4):
        return {"type": 4, "data": {"content": "Este teste só tem /regra e /regras.", "flags": SO_QUEM_PEDIU}}
    estado = "acordando" if acordou_agora() else "acordado"
    if pedido["type"] == 4:
        achados = asyncio.run(bot.completar_regra(None, str(opcoes.get("busca", ""))))
        _medidas["lista"] = f"{demora(pedido)} ms ({estado})"
        print("lista:", _medidas["lista"], flush=True)
        return {"type": 8, "data": {"choices": [c.to_dict() for c in achados]}}
    it = Interacao()
    asyncio.run(COMANDOS[dados["name"]].callback(it, str(opcoes.get("busca", "")), bool(opcoes.get("publico"))))
    medida = f"resposta: {demora(pedido)} ms ({estado}) · última lista: {_medidas['lista'] or 'sem medida'}"
    print(medida, flush=True)
    for e in it.dados.get("embeds", []):
        e["footer"] = {"text": f"{e.get('footer', {}).get('text', '')}\n{medida}".strip()}
    return {"type": 4, "data": it.dados}


# --- página --------------------------------------------------------------------
def buscar(texto: str) -> dict:
    inicio = time.perf_counter()
    achados = asyncio.run(bot.completar_regra(None, texto[:200]))
    return {"achados": [{"id": c.value[1:], "nome": c.name} for c in achados], "acordou_agora": acordou_agora(),
            "ms_no_codigo": round((time.perf_counter() - inicio) * 1000)}


def regra(numero: str) -> dict | None:
    if not (numero.isascii() and numero.isdigit() and int(numero) < len(bot.regras.entradas)):
        return None
    it = Interacao()
    asyncio.run(bot.cmd_regra.callback(it, f"#{int(numero)}"))
    return quadro(discord.Embed.from_dict(it.dados["embeds"][0]))


# --- registro dos comandos no bot de teste ------------------------------------
def comandos() -> list[dict]:
    arvore = app_commands.CommandTree(discord.Client(intents=discord.Intents.none()))
    return [c.to_dict(arvore) for c in COMANDOS.values()]


def _discord(metodo: str, caminho: str, token: str, corpo=None):
    p = urllib.request.Request("https://discord.com/api/v10" + caminho, method=metodo,
                               data=None if corpo is None else json.dumps(corpo).encode(),
                               headers={"Authorization": f"Bot {token}", "Content-Type": "application/json",
                                        "User-Agent": "DiscordBot (https://discord.com, 1.0)"})
    with urllib.request.urlopen(p, timeout=10) as r:
        return json.loads(r.read())


def registrar() -> tuple[int, dict]:
    """Repetir não faz mal: a lista de comandos é sempre a mesma."""
    token = os.environ.get("DISCORD_TOKEN", "").strip()
    if not token:
        return 400, {"erro": "Falta a variável DISCORD_TOKEN no Vercel. Depois de criar, publique de novo."}
    try:
        app = _discord("GET", "/applications/@me", token)["id"]
        feitos = _discord("PUT", f"/applications/{app}/commands", token, comandos())
    except (OSError, ValueError, KeyError) as erro:
        print("registro falhou:", type(erro).__name__, getattr(erro, "code", ""), flush=True)
        return 502, {"erro": "O Discord não aceitou. Confira se o token é o do bot de teste."}
    return 200, {"registrados": [c["name"] for c in feitos]}
