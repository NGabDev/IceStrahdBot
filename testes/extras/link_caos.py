"""Caos no link de dados: fichas embaralhadas, site malcomportado, muita gente junta e queda ao gravar.

Uso: python testes/extras/link_caos.py [semente] [segundos]. Usa cópias em pasta temporária e um site de mentira.
"""
import asyncio
import copy
import gzip
import json
import random
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace as N
from unittest.mock import AsyncMock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parents[1])]
import logging

from aiohttp import web
from aiohttp.test_utils import TestServer

import bot

import isolar  # noqa: F401 (links de verdade ficam de fora)
from icebot.fichas import Arquivo, ErroDeFicha, Ficha, normalizar
from icebot.historico import Historico
from icebot.ice5e import Pedidos
from test_bot import dados_ficha

SEMENTE, SEGUNDOS = int(sys.argv[1]) if len(sys.argv) > 1 else 1, float(sys.argv[2]) if len(sys.argv) > 2 else 15
sorte = random.Random(SEMENTE)
logging.disable(logging.CRITICAL)
ESTRANHOS = [None, "", 0, -1, 10**30, 1.5, float("nan"), True, [], {}, [None], {"a": None}, "x" * 5000, "@everyone <@1>", "`**_", "\u0000", "🦇" * 300, "<b>", [[[]]]]
falhas = []


def it(uid):
    return N(user=N(id=uid, display_name="t"), guild_id=1, permissions=N(manage_guild=True),
             response=N(send_message=AsyncMock(), defer=AsyncMock()), followup=N(send=AsyncMock()))


def pontos(d, caminho=()):
    if isinstance(d, (dict, list)):
        for k in (d if isinstance(d, dict) else range(len(d))):
            yield d, k
            yield from pontos(d[k])


def embaralhar(d, vezes):
    for _ in range(vezes):
        dono, k = sorte.choice(list(pontos(d["character"])))
        acao = sorte.random()
        if acao < .25:
            del dono[k]
        elif acao < .35 and isinstance(dono, list):
            dono.extend(copy.deepcopy(dono) * 3)
        else:
            dono[k] = copy.deepcopy(sorte.choice(ESTRANHOS))


def conferir_resposta(i, onde):
    for c in i.followup.send.call_args_list + i.response.send_message.call_args_list:
        texto = c.args[0] if c.args else ""
        e = c.kwargs.get("embed")
        if len(texto) > 2000 or (e and (len(e) > 6000 or len(e.description or "") > 4096)):
            falhas.append(f"{onde}: resposta grande demais ({len(texto)})")
        if "sheet.ice5e.com/Seg" in texto + str(e and e.to_dict()):
            falhas.append(f"{onde}: o link apareceu na resposta")


def base():
    reais = [json.loads(p.read_text("utf-8")) for p in Path("fichas").glob("*.json")]
    return reais or [dados_ficha("Ana"), dados_ficha("Bia")]


def mesa(pasta, fichas):
    bot.arquivo = Arquivo(pasta / "f", pasta / "v.json")
    bot.historico, bot.pedidos, bot.links = Historico(pasta / "h.jsonl"), Pedidos(pasta / "p.json"), bot.link.Links(pasta / "l.json")
    for n, d in enumerate(fichas, 1):
        f = Ficha(copy.deepcopy(d))
        bot.arquivo.salvar(f)
        bot.arquivo.vincular(n, f.nome)
        bot.links.guardar(normalizar(f.nome), f"https://sheet.ice5e.com/Segredo{n:08}.json")


async def fichas_embaralhadas(fichas, fim):
    total = aceitas = 0
    while time.monotonic() < fim:
        n = sorte.randrange(len(fichas))
        d = copy.deepcopy(fichas[n]) | {"exportedAt": f"2099-01-01T00:00:{total % 60:02}.000Z", "calculated": {}}
        embaralhar(d, sorte.choice((1, 1, 2, 5, 30)))
        chave = normalizar(fichas[n]["character"]["details"]["name"])
        antes = bot.arquivo.fichas[chave]

        async def baixar(url, bruto=json.dumps(d)):
            return Ficha.de_bytes(bruto.encode("utf-8", "replace"))
        bot.link.baixar = baixar
        i = it(n + 1)
        total += 1
        try:
            await bot.ficha_atualizar.callback(i)
            aceitas += 1
            for cmd in (bot.ficha_ver, bot.ficha_analisar, bot.cmd_inventario, bot.ficha_atualizar):
                j = it(n + 1)
                await cmd.callback(j)
                conferir_resposta(j, cmd.name)
        except ErroDeFicha:
            if bot.arquivo.fichas[chave] is not antes:
                falhas.append("recusou, mas trocou a ficha")
        except Exception as e:
            falhas.append(f"{type(e).__name__}: {e}"[:200])
        conferir_resposta(i, "atualizar")
        if len(bot.arquivo.fichas) != len(fichas):
            falhas.append("apareceu ou sumiu ficha")
            break
        bot.arquivo.fichas[chave] = antes
    return total, aceitas


async def site_malcomportado(baixar, bom):
    corpo = json.dumps(bom).encode()

    async def pingado(r):
        s = web.StreamResponse()
        await s.prepare(r)
        for k in range(0, len(corpo), max(1, len(corpo) // 20)):
            await s.write(corpo[k:k + max(1, len(corpo) // 20)])
            await asyncio.sleep(.005)
        return s

    async def bomba(r):  # 200 MB que viajam como 200 KB
        return web.Response(body=gzip.compress(b" " * 200_000_000, 1), headers={"Content-Encoding": "gzip"})

    async def cortado(r):
        s = web.StreamResponse(headers={"Content-Length": str(len(corpo))})
        await s.prepare(r)
        await s.write(corpo[:len(corpo) // 2])
        r.transport.close()
        return s

    async def infinito(r):
        s = web.StreamResponse()
        await s.prepare(r)
        try:
            while True:
                await s.write(b" " * 65536)
        except (ConnectionError, asyncio.CancelledError):
            return s

    async def gzip_falso(r):
        return web.Response(body=corpo, headers={"Content-Encoding": "gzip"})
    casos = {"pingado": (pingado, True), "bomba": (bomba, False), "cortado": (cortado, False), "infinito": (infinito, False), "gzip_falso": (gzip_falso, False)}
    app = web.Application()
    for nome, (f, _) in casos.items():
        app.router.add_get(f"/{nome}", f)
    async with TestServer(app) as s:
        for nome, (_, deve) in casos.items():
            t = time.perf_counter()
            try:
                await baixar(str(s.make_url("/" + nome)))
                ok = True
            except ErroDeFicha:
                ok = False
            except Exception as e:
                ok = None
                falhas.append(f"site {nome}: {type(e).__name__}: {e}"[:200])
            if ok is not None and ok != deve:
                falhas.append(f"site {nome}: {'aceitou' if ok else 'recusou'}")
            print(f"  site {nome}: {time.perf_counter() - t:.2f}s")


async def multidao(fichas):
    """Todos atualizam muitas vezes, com respostas fora de ordem: no fim vale a mais nova de cada um."""
    relogio, ultimo = 0, {}

    async def baixar(url):
        nonlocal relogio
        n = int(url[-13:-5]) - 1
        relogio += 1
        meu = relogio
        d = copy.deepcopy(fichas[n]) | {"exportedAt": f"2199-01-01T{meu // 3600:02}:{meu // 60 % 60:02}:{meu % 60:02}.000Z"}
        d["character"]["equipment"]["currency"] = {"gold": meu}
        ultimo[n] = meu
        await asyncio.sleep(sorte.random() * .05)
        return Ficha(d)
    bot.link.baixar = baixar
    pessoas = [n + 1 for n in range(len(fichas)) for _ in range(15)]
    sorte.shuffle(pessoas)
    await asyncio.gather(*(bot.ficha_atualizar.callback(it(p)) for p in pessoas))
    for n, d in enumerate(fichas):
        tem = bot.arquivo.fichas[normalizar(d["character"]["details"]["name"])].moedas.get("po")
        if tem != ultimo[n]:
            falhas.append(f"multidão: ficou {tem} e a mais nova era {ultimo[n]}")
    return len(pessoas)


async def queda_ao_gravar(pasta, fichas):
    """Disco cheio ou queda no meio: ao religar, todas as fichas e links continuam lá."""
    original = bot.os.replace if hasattr(bot, "os") else None
    import icebot.fichas as F
    for _ in range(20):
        async def baixar(url):
            d = copy.deepcopy(fichas[0]) | {"exportedAt": "2299-01-01T00:00:00.000Z"}
            d["character"]["equipment"]["currency"] = {"gold": sorte.randrange(9999)}
            return Ficha(d)
        bot.link.baixar = baixar
        conta, alvo = 0, sorte.randrange(1, 4)

        def cair(a, b):
            nonlocal conta
            conta += 1
            if conta == alvo:
                raise OSError("queda")
            return original(a, b)
        F.os.replace = cair
        try:
            await bot.ficha_atualizar.callback(it(1))
        except OSError:
            pass
        finally:
            F.os.replace = original
        novo = Arquivo(pasta / "f", pasta / "v.json")
        if len(novo.fichas) != len(fichas) or novo.problemas or not bot.link.Links(pasta / "l.json").de(normalizar(novo.do_jogador(1).nome)):
            falhas.append(f"queda: {novo.problemas}")
            break


async def main():
    fichas, baixar = base(), isolar.baixar_de_verdade
    with tempfile.TemporaryDirectory() as t:
        pasta = Path(t)
        mesa(pasta, fichas)
        await site_malcomportado(baixar, fichas[0])
        total, aceitas = await fichas_embaralhadas(fichas, time.monotonic() + SEGUNDOS)
        mesa(pasta, fichas)
        print(f"  {total} fichas embaralhadas ({aceitas} ainda utilizáveis); {await multidao(fichas)} atualizações juntas")
        await queda_ao_gravar(pasta, fichas)
    print(f"semente {SEMENTE}: {len(falhas)} falhas", *sorted(set(falhas))[:12], sep="\n  ")
    return bool(falhas)


sys.exit(asyncio.run(main()))
