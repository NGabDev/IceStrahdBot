"""Toca em tudo na /ficha, ao acaso, com fichas inventadas esquisitas, pelo caminho do Vercel. Nada sai deste PC.

Uso: python testes/extras/ficha_caos.py [semente] [segundos]
Cada tela passa pelos limites do Discord (ver celular.py). Além disso: nunca "Algo deu errado", sempre há como voltar,
jogada secreta nunca vai para a mesa, e o espaço de magia só muda de um em um, sem passar do total.
"""
import copy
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
from celular import Celular, tudo  # noqa: E402
from icebot import nuvem, telas  # noqa: E402
from icebot.condicoes import CONDICOES  # noqa: E402
from icebot.fichas import Ficha, normalizar  # noqa: E402
from test_bot import dados_ficha  # noqa: E402
from test_nuvem import MESA, MESTRE, BancoFalso  # noqa: E402

semente, segundos = int(sys.argv[1]) if sys.argv[1:] else 1, float(sys.argv[2]) if sys.argv[2:] else 20
sorte, falhas, contas = random.Random(semente), [], Counter()
random.seed(semente)
# nomes de magia de verdade, para a tela ter textos longos, ataques e curas
NOMES = [e["nome"].rsplit("(", 1)[-1].rstrip(")") for e in bot.regras.entradas if e["tipo"] == "Magia"]
LONGO = "Espada Ancestral do Guardião da Névoa Eterna " * 6


def ficha(nome, muda=lambda c: None):
    d = dados_ficha(nome)
    muda(d["character"])
    Ficha(copy.deepcopy(d))  # se a ficha inventada for inválida, avisa aqui
    return json.dumps(d)


def magias(c, quantas, niveis=9, classe="Wizard"):
    c["details"]["classes"] = [{"name": classe, "level": 17, "hitDie": "d6", "isStartingClass": True}]
    c["magic"] = {"spellcastingAbility": "intelligence", "spellSlots": {f"level{i}": {"max": 4, "remaining": 4} for i in range(1, niveis + 1)},
                  "spells": [{"name": n, "level": i % (niveis + 1), "prepared": i % 3 > 0, "concentration": i % 4 == 0, "ritual": i % 5 == 0}
                             for i, n in enumerate(sorte.sample(NOMES, quantas))]}


def estranha(c):
    magias(c, 30, 2)
    c["magic"]["spells"] += [{"name": "Magia Inventada " + LONGO, "level": 1}, {"name": "Fire Bolt", "level": 0}, {"name": "Fire Bolt", "level": 0},
                             {"level": 1}, "lixo", {"name": "Guiding Bolt", "level": 1}]
    c["equipment"]["items"] = [{"name": LONGO, "quantity": 10**9, "description": LONGO * 40, "notes": "@everyone " + LONGO}, {"name": "Rope"}, {"name": "Rope"}]
    c["combat"]["weapons"] += [{"name": LONGO, "damage": "1d6", "damageType": "slashing", "properties": "light, versatile (1d8)"}] * 2
    c["activeConditions"] = list(CONDICOES)
    c["combat"]["exhaustion"] = 3


def guerreiro(c):
    c["details"]["classes"] = [{"name": "Barbarian", "level": 9, "hitDie": "d12", "isStartingClass": True}, {"name": "Rogue", "level": 5}, {"name": "Fighter", "level": 6}]
    arma = c["combat"]["weapons"][0]
    c["combat"]["weapons"] = [arma | {"name": f"Arma {i}", "properties": "light" if i % 2 else "versatile (1d10)"} for i in range(20)]
    c["equipment"]["items"] = [{"name": f"Coisa {i}", "quantity": i % 4, "weight": i} for i in range(60)]


FICHAS = [ficha("Comum"), ficha("Conjuradora", lambda c: magias(c, 40)), ficha("Muitas Magias", lambda c: magias(c, 60, 2, "Bard")), ficha("Estranha *_~`|", estranha),
          ficha("Guerreiro", guerreiro), ficha("Caída", lambda c: c["combat"]["hitPoints"].update(current=0)),
          ficha("Vazia", lambda c: (c["combat"].update(weapons=[]), c["equipment"].update(items=[])))]
BUSCAS = ["agarrar", "bola de fogo", "zzzz", "", "#3", "*" * 200, "estou caído", "machado"]
VALORES = ["1d4", "2", "+3", "", "1d6+2", "abc", "99999d99999", "1d", "-1", "10d10kh1", "1d4 + 1"]

m = None


async def rede(self, rota, sessao=None, **k):
    if k.get("payload"):
        m.enviados.append((rota.path, k["payload"]))
    return {"interaction": {"id": "9", "type": 2}} if "/callback" in rota.path else {
        "id": "9", "channel_id": "5", "author": {"id": "8", "username": "b", "discriminator": "0", "avatar": None}, "content": "",
        "timestamp": "2026-12-28T00:00:00+00:00", "edited_timestamp": None, "tts": False, "mention_everyone": False, "mentions": [],
        "mention_roles": [], "attachments": [], "embeds": [], "pinned": False, "type": 0}
nuvem.AsyncWebhookAdapter.request = rede


async def baixar(url):
    """O Ice5e de mentira: igual, mudada, fora do ar."""
    f = sorte.choice(list(bot.arquivo.fichas.values()))
    d = copy.deepcopy(f.dados) | {"exportedAt": f"20{sorte.randint(27, 90)}-01-01T00:00:00Z"}
    if sorte.random() < 0.3:
        raise bot.link.ErroDeLink("O Ice5e não respondeu.")
    if sorte.random() < 0.5:
        d["character"]["combat"]["hitPoints"]["current"] = sorte.randint(0, 9)
    return Ficha(d)
bot.link.baixar = baixar


def gastos():
    return {k: bot.painel_web.espacos_de(bot, f) for k, f in bot.arquivo.fichas.items()}


banco = BancoFalso()
banco.importar({f"fichas/{i}.json": t for i, t in enumerate(FICHAS)} | {"dados/links.json": json.dumps({normalizar("Comum"): "https://sheet.ice5e.com/abcdefgh1234.json"}),
                "dados/vinculos.json": json.dumps({str(100 + i): normalizar(Ficha.de_bytes(t.encode()).nome) for i, t in enumerate(FICHAS)})}, [])
m = nuvem.Mesa(banco, Path(tempfile.mkdtemp(prefix="ficha")), MESA)
m.enviados = []
celulares = [Celular(m, 100 + i) for i in range(len(FICHAS))] + [Celular(m, MESTRE), Celular(m, 999)]
fim, passos = time.time() + segundos, 0
while time.time() < fim and not falhas:
    cel, n = sorte.choice(celulares), 0
    rastro = ["abrir"]
    try:
        cel.abrir()
        for n in range(sorte.randint(1, 25)):
            passos += 1
            antes, publicos, particulares = gastos(), len(cel.publicos), len(cel.particulares)
            botoes = [p for p in tudo(cel.pecas) if p["type"] == 2 and not p.get("disabled")]
            assert any(p["label"] in ("Voltar", "Início", "Resistir", "Regras") for p in botoes), "sem saída"
            p = sorte.choice([*botoes, *cel.menus, *cel.menus])
            if p["type"] == 2:
                rastro.append(p["label"])
                cel.clicar(p["custom_id"])
            else:
                quais = sorte.sample([o["value"] for o in p["options"]], sorte.randint(p.get("min_values", 1), p.get("max_values", 1)))
                rastro.append(f"{p['placeholder']}: {quais}")
                cel.clicar(p["custom_id"], quais)
            contas[p["custom_id"].split(":")[1]] += 1
            if cel.janela:
                campos = [c["custom_id"] for c in tudo(cel.janela["components"]) if "custom_id" in c]
                dito = {c: sorte.choice(BUSCAS if c == "busca" else ["https://sheet.ice5e.com/abcdefgh1234.json", "http://x.y/z", "oi"] if c == "endereco" else VALORES) for c in campos}
                rastro.append(str(dito))
                cel.escrever(**dito)
                contas["janela"] += 1
            if sorte.random() < 0.05:  # painel aberto há muito tempo: o mesmo toque de novo
                telas.recentes.clear()
                banco.toques.clear()
            assert "Algo deu errado" not in cel.dito(), "erro sem explicação"
            assert len(cel.particulares) == particulares, cel.particulares[-1]  # tudo é dito na própria tela
            if ":n1." in p["custom_id"] or ":v1." in p["custom_id"] or ":d1." in p["custom_id"]:
                if p["custom_id"].split(":")[1] not in ("ini", "pub", "ir") and "ini" not in json.dumps(rastro[-1]):
                    assert len(cel.publicos) == publicos, "jogada secreta apareceu para a mesa"
            agora = gastos()
            for k in antes:
                for nivel, (restam, total) in agora[k].items():
                    assert 0 <= restam <= total, (k, nivel, restam, total)
                    if p["custom_id"].split(":")[1] == "cas":
                        assert antes[k][nivel][0] - restam in (0, 1)
    except Exception as erro:  # noqa: BLE001
        falhas.append(f"{type(erro).__name__}: {str(erro)[:400]}\n  {' > '.join(rastro[-8:])}"[:1200])
m.fechar()
print(f"semente {semente}: {passos} toques em {len(FICHAS)} fichas, {dict(contas.most_common())}")
print("FALHAS:" if falhas else "tudo certo", *falhas[:10], sep="\n")
sys.exit(bool(falhas))
