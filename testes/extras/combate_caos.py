"""Muitos cliques em qualquer ordem no /combate, com quedas do bot no meio. Uso: python testes/extras/combate_caos.py [semente] [segundos]"""
import asyncio
import random
import re
import sys
import time
from collections import Counter
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import isolar  # noqa: E402,F401 (tira os dados reais do caminho)
import bot  # noqa: E402
from icebot.fichas import ErroDeFicha  # noqa: E402
from test_combate import mestre, publico  # noqa: E402
import tempfile  # noqa: E402

rs = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
fim = time.time() + (float(sys.argv[2]) if len(sys.argv) > 2 else 15)
bot.historico = bot.Historico(Path(tempfile.mkdtemp()) / "h.jsonl")
MONSTROS = ["lobo", "3 lobos", "Vulto = vampiro", "Capanga +2", "zzz", "", "=", "a" * 90, "goblin", "@everyone +1", "**x** +3"]
contas = Counter()


async def passo():
    it, painel = mestre(), bot.PainelCombate()
    if rs.random() < .6:
        it.message = object()
    pecas = {p.custom_id: p for p in painel.children}
    acao = rs.choices(["jogadores", "tirar", "adicionar", "rolar", "encerrar", "queda", "remover", "combate", "iniciativa", "um"], [4, 3, 6, 4, .5, 2, 2, 2, 4, 2])[0]
    antes = dict(bot.combate.rolados)
    if acao == "queda":
        bot.combate = bot.Combate(bot.combate.arq)
        assert bot.combate.rolados == antes, "a queda perdeu rolagens"
    elif acao in ("jogadores", "tirar"):
        if p := pecas.get(acao):
            p._values = rs.sample([o.value for o in p.options], rs.randint(p.min_values, p.max_values))
            await p.callback(it)
    elif acao == "adicionar":
        j = bot.JanelaMonstros()
        j.quais._value = ", ".join(rs.choices(MONSTROS, k=rs.randint(1, 4)))
        await j.on_submit(it)
    elif acao in ("rolar", "encerrar"):
        await pecas[acao].callback(it)
    elif acao == "remover":
        await bot.monstro_remover.callback(it, rs.choice(MONSTROS))
    elif acao == "combate":
        await bot.cmd_combate.callback(it)
    else:
        await bot.cmd_iniciativa.callback(it, rs.choice((-1, 0, 1)), quem="combate" if acao == "iniciativa" else rs.choice(list(bot.fichas_da_mesa())))
    contas[acao] += 1
    texto = publico(it)
    assert "ampiro" not in texto, "a mesa viu quem é o Vulto"
    if "º **" in texto:
        totais = [int(t) for t in re.findall(r"^\d+º \*\*.*: (-?\d+)\*\*", texto, re.M)]
        assert totais == sorted(totais, reverse=True) and len(totais) == len(bot.no_combate()) + len(bot.combate.monstros)
    if acao not in ("encerrar", "um"):
        assert all(bot.combate.rolados.get(k) == v for k, v in antes.items()), "alguém que já tinha rolado mudou de número"
    assert len(bot.painel_combate().description) <= 4096


while time.time() < fim:
    try:
        asyncio.run(passo())
    except ErroDeFicha:
        contas["recusado com explicação"] += 1
print("combate:", sum(contas.values()), "ações, nenhuma falha |", dict(contas))
