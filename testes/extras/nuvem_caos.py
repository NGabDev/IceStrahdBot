"""Usa a versão do Vercel como a mesa usaria, com um banco na memória. Nada sai deste PC.

Uso: python testes/extras/nuvem_caos.py [semente] [segundos]
1. Todos os comandos dos jogadores, com cada ficha guardada no PC.
2. Combate com outra cópia do bot gravando no meio do comando: nada pode sumir, e quem perde a corrida lê "mesmo instante".
"""
import json
import random
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ), str(RAIZ / "testes")]
import isolar  # noqa: E402, F401 (nunca consulta o Ice5e)
import bot  # noqa: E402
from icebot import nuvem  # noqa: E402
from icebot.fichas import ATRIBUTOS, Ficha  # noqa: E402
from test_bot import dados_ficha  # noqa: E402
from test_nuvem import MESA, MESTRE, BancoFalso, comando, pedido  # noqa: E402

semente, segundos = int(sys.argv[1]) if sys.argv[1:] else 1, float(sys.argv[2]) if sys.argv[2:] else 20
sorte, falhas, contas = random.Random(semente), [], Counter()
textos = [p.read_text("utf-8") for p in sorted((RAIZ / "fichas").glob("*.json"))] or [json.dumps(dados_ficha(n)) for n in ("Um", "Dois")]
fichas = [Ficha.de_bytes(t.encode()) for t in textos]


class Banco(BancoFalso):
    intruso = None  # o que a outra cópia faz logo depois da leitura desta

    def mudancas(self, versoes):
        lido = super().mudancas(versoes)
        if self.intruso:
            self.intruso()
        return lido


async def rede(self, rota, sessao=None, **k):
    return {"interaction": {"id": "9", "type": 2}} if "/callback" in rota.path else {
        "id": "9", "channel_id": "5", "author": {"id": "8", "username": "b", "discriminator": "0", "avatar": None}, "content": "",
        "timestamp": "2026-12-28T00:00:00+00:00", "edited_timestamp": None, "tts": False, "mention_everyone": False, "mentions": [],
        "mention_roles": [], "attachments": [], "embeds": [], "pinned": False, "type": 0}
nuvem.AsyncWebhookAdapter.request = rede


def nova_mesa(banco):
    return nuvem.Mesa(banco, Path(tempfile.mkdtemp(prefix="caos")), MESA)


def conferir(rotulo, r):
    t = json.dumps(r or {}, ensure_ascii=False)
    contas[rotulo.split()[0]] += 1
    if "Algo deu errado" in t:
        falhas.append(f"{rotulo}: {t[:200]}")
    for e in (r or {}).get("data", {}).get("embeds", []):  # limites do Discord
        if len(e.get("title") or "") > 256 or len(e.get("description") or "") > 4096 or len(json.dumps(e, ensure_ascii=False)) > 7500:
            falhas.append(f"{rotulo}: grande demais")
    return t


gravar_no_disco = nuvem.Arquivo._gravar
banco = Banco()
banco.importar({f"fichas/{i}.json": t for i, t in enumerate(textos)}
               | {"dados/vinculos.json": json.dumps({str(100 + i): bot.normalizar(f.nome) for i, f in enumerate(fichas)})}, [])
m = nova_mesa(banco)
for i, f in enumerate(fichas):
    def ir(caminho, **k):
        return conferir(f"{caminho} [{i}]", m.atender(pedido(2, comando(caminho, **k), 100 + i)))
    if f.nome not in ir("ficha ver"):
        falhas.append(f"ficha {i} não é a do dono")
    for c in ("ficha analisar", "ficha atualizar", "inventario", "iniciativa", "morte", "historico", "ajuda"):
        ir(c)
    for t in bot.TESTES:
        ir("teste", qual=t)
    for a in ATRIBUTOS:
        ir("salvaguarda", atributo=a)
    for arma in bot.nomes_de_ataque(f):
        ir("ataque", arma=arma, vezes=2)
m.fechar()
print("fichas:", len(fichas), dict(contas), flush=True)

CAMINHO = "dados/combate.json"
banco2, fim, n, erros, esperados, vez = Banco(), time.time() + segundos, 0, Counter(), set(), [0]
nuvem.Arquivo._gravar = staticmethod(gravar_no_disco)
banco2.importar({c: t for c, t in banco.tudo()[0].items() if "versoes" not in c}, [])
m = nova_mesa(banco2)
conferir("combate", m.atender(pedido(2, comando("combate"), MESTRE)))


def outra_copia():
    if sorte.random() < 0.4:
        versao, texto = banco2.arquivos[CAMINHO]
        d = json.loads(texto)
        vez[0] += 1
        nome = f"Outro{vez[0]}"
        d["monstros"] = d["monstros"][-8:] + [{"nome": nome, "bonus": 1, "de": "x", "total": None, "quantos": 1}]
        esperados.clear()
        esperados.update(x["nome"] for x in d["monstros"])
        banco2.arquivos[CAMINHO] = (versao + 1, json.dumps(d))
banco2.intruso = outra_copia


while time.time() < fim and not falhas:
    n += 1
    corridas = vez[0]
    if len(esperados) < 6 or sorte.random() < 0.4:
        nome = f"Bicho{n}"
        t = conferir("adicionar", m.atender(pedido(5, {"custom_id": "monstros", "components": [{"type": 1, "components": [
            {"type": 4, "custom_id": "quais", "value": f"{nome} +2"}]}]}, MESTRE)))
        if "Entraram" in t:
            esperados.add(nome)
    else:
        nome = sorte.choice(sorted(esperados))
        t = conferir("tirar", m.atender(pedido(2, comando("monstro remover", qual=nome), MESTRE)))
        if "saiu do combate" in t:
            esperados.discard(nome)
    perdeu = "mesmo instante" in t
    erros["perdeu a corrida"] += perdeu
    if perdeu and vez[0] == corridas:
        falhas.append(f"passo {n}: avisou corrida sem haver uma")
    agora = {x["nome"] for x in json.loads(banco2.arquivos[CAMINHO][1])["monstros"]}
    if agora != esperados:
        falhas.append(f"passo {n}: sumiu {esperados - agora}, sobrou {agora - esperados}")
m.fechar()
print(f"semente {semente}: {n} mudanças, {vez[0]} no meio de um comando, {dict(erros)}")
print("FALHAS:" if falhas else "tudo certo", *falhas[:10], sep="\n")
sys.exit(bool(falhas))
