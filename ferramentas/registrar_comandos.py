"""Manda a lista de comandos do bot para o Discord. Rode no PC quando um comando mudar: o Vercel não faz isso sozinho."""
import asyncio
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import discord  # noqa: E402
from dotenv import dotenv_values  # noqa: E402

import bot  # noqa: E402


async def main() -> None:
    env = dotenv_values(RAIZ / ".env", encoding="utf-8-sig")
    servidor = discord.Object(int(env["GUILD_ID"]))
    async with discord.Client(intents=discord.Intents.none()) as cliente:
        arvore = discord.app_commands.CommandTree(cliente)
        bot.registrar(arvore)
        arvore.copy_global_to(guild=servidor)
        await cliente.login(env["DISCORD_TOKEN"].strip())
        print("Comandos no Discord:", len(await arvore.sync(guild=servidor)))


if __name__ == "__main__":
    asyncio.run(main())
