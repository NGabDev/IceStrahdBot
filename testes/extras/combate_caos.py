"""Muitos cliques em qualquer ordem no /combate, com quedas do bot no meio. Uso: python testes/extras/combate_caos.py [semente] [segundos]"""
import asyncio
import random
import re
import sys
import time
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import isolar  # noqa: E402,F401 (tira os dados reais do caminho)
import bot  # noqa: E402
import discord  # noqa: E402
from icebot.fichas import ErroDeFicha  # noqa: E402
from celular import conferir_limites, tudo  # noqa: E402
from test_combate import mestre, publico  # noqa: E402
import tempfile  # noqa: E402

rs = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
fim = time.time() + (float(sys.argv[2]) if len(sys.argv) > 2 else 15)
bot.historico = bot.Historico(Path(tempfile.mkdtemp()) / "h.jsonl")
MONSTROS = ["lobo", "3 lobos", "Vulto = vampiro", "Capanga +2", "zzz", "", "=", "a" * 90, "goblin", "@everyone +1", "**x** +3"]
contas = Counter()


def tocar(it, p, escrito=None):
    """Um toque numa peça da tela, ou a resposta de uma janela."""
    it.type, it.message = discord.InteractionType.component if escrito is None else discord.InteractionType.modal_submit, SimpleNamespace(id=1)
    it.data = {"custom_id": p["custom_id"]}
    if escrito is not None:
        it.data["components"] = [{"type": 1, "components": [{"type": 4, "custom_id": "quais", "value": escrito}]}]
    elif p["type"] == 3:
        it.data["values"] = rs.sample([o["value"] for o in p["options"]], rs.randint(p["min_values"], p["max_values"]))
    return bot.tela_combate.clique(bot, it)


async def passo():
    it, monstros = mestre(), ", ".join(rs.choices(MONSTROS, k=rs.randint(1, 4)))
    pecas = [p for t in ("ini", "gente", "fim") for p in tudo(bot.tela_combate.Tela(bot).montar(t).to_components()) if p.get("custom_id") and not p.get("disabled")]
    acao = rs.choices(["toque", "velho", "janela", "queda", "remover", "adicionar", "combate", "iniciativa", "um"], [12, 3, 5, 2, 2, 2, 2, 3, 2])[0]
    antes, marca = dict(bot.combate.rolados), (bot.combate.vez, bot.combate.rodada)
    qual, erro = "", None
    try:
        if acao == "queda":
            bot.combate = bot.Combate(bot.combate.arq)
            assert bot.combate.rolados == antes, "a queda perdeu rolagens"
        elif acao == "toque":
            p = rs.choice(pecas)
            qual = p["custom_id"].split(":")[1]
            if qual in ("enc", "des") and rs.random() < .8:  # senão a luta nunca cresce
                return
            velhos.append(p)
            await tocar(it, p)
        elif acao == "velho" and velhos:
            p = rs.choice(velhos)
            qual = p["custom_id"].split(":")[1]
            await tocar(it, p)
            if qual == "vez" and p["custom_id"].split(":")[2] != MARCA["agora"]:
                assert (bot.combate.vez, bot.combate.rodada) == marca, "um painel antigo passou a vez"
        elif acao == "janela":
            await tocar(it, {"custom_id": f"c:jm::{rs.choice(('ini', 'gente'))}"}, monstros)
        elif acao == "remover":
            await bot.monstro_remover.callback(it, rs.choice(MONSTROS))
        elif acao == "adicionar":
            await bot.entrar_monstros(it, monstros)
        elif acao == "combate":
            await bot.cmd_combate.callback(it)
        elif acao != "velho":
            await bot.cmd_iniciativa.callback(it, rs.choice((-1, 0, 1)), quem="combate" if acao == "iniciativa" else rs.choice(list(bot.fichas_da_mesa())))
    except ErroDeFicha as e:
        erro = e
    contas[qual or acao] += 1
    texto = publico(it)
    assert "ampiro" not in texto, "a mesa viu quem é o Vulto"
    if "º **" in texto and acao not in ("um",):
        totais = [int(t) for t in re.findall(r"^\d+º \*\*.*: (-?\d+)\*\*", texto, re.M)]
        assert totais == sorted(totais, reverse=True) and len(totais) == len(bot.no_combate()) + len(bot.combate.monstros)
    if qual not in ("enc", "des", "abr") and acao != "um":
        assert all(bot.combate.rolados.get(k) == v for k, v in antes.items()), "alguém que já tinha rolado mudou de número"
    for t in ("ini", "gente", "fim"):
        conferir_limites(bot.tela_combate.Tela(bot, "⚠️ " + "x" * 2000).montar(t).to_components())
    MARCA["agora"] = bot.tela_combate.Tela(bot).marca()
    if erro:
        raise erro


velhos, MARCA = [], {"agora": ""}
while time.time() < fim:
    try:
        asyncio.run(passo())
    except ErroDeFicha:
        contas["recusado com explicação"] += 1
print("combate:", sum(contas.values()), "ações, nenhuma falha |", dict(contas))
