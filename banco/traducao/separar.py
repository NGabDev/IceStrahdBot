"""Separa em lotes o que ainda está em inglês. Uso: python banco/traducao/separar.py"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
import bot  # noqa: E402

srd = json.loads((RAIZ / "dados" / "regras.json").read_text("utf-8"))
sobram = {(e["nome"], e["tipo"], tuple(e["pdf"])) for e in bot.regras.entradas if not e.get("origem")}
itens = [{"id": i, **{k: e[k] for k in ("nome", "tipo", "texto", "pdf")}} for i, e in enumerate(srd)
         if (e["nome"], e["tipo"], tuple(e["pdf"])) in sobram]
grupos = {"equipamento": [], "regras_tracos": [], "classes_a": [], "classes_b": []}
magias = []
for e in itens:
    t = e["tipo"].split()[0]
    if e["tipo"] == "Magia":
        magias.append(e)
    elif e["tipo"] == "Equipamento":
        grupos["equipamento"].append(e)
    elif e["tipo"] == "Regra" or e["tipo"].startswith("Traço"):
        grupos["regras_tracos"].append(e)
    else:
        grupos["classes_a" if t in ("Bard", "Cleric", "Fighter", "Monk", "Sorcerer") else "classes_b"].append(e)
alvo, lote, soma = sum(len(m["texto"]) for m in magias) / 4, 1, 0
for m in magias:
    grupos.setdefault(f"magias_{lote}", []).append(m)
    soma += len(m["texto"])
    if soma > alvo * lote and lote < 4:
        lote += 1
for nome, g in grupos.items():
    (RAIZ / "banco/traducao/lotes" / f"{nome}.json").write_text(json.dumps(g, ensure_ascii=False, indent=1), "utf-8")
    print(nome, len(g), sum(len(e["texto"]) for e in g))
