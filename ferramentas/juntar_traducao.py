"""Junta banco/traducao/prontos/*.json em dados/regras_srd.json. Para sem gravar se a conferência achar problema."""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
TRAD = RAIZ / "banco" / "traducao"
sys.path.insert(0, str(TRAD))
from conferir import conferir  # noqa: E402

PDF_CERTO = {656: [80]}  # Timeless Body do Monge: o SRD aponta a página do Druida
entradas, cobertas, ruins, nomes = [], {}, [], {}
for lote in sorted((TRAD / "lotes").glob("*.json")):
    r, _ = conferir(lote.stem)
    ruins += [f"{lote.stem} {x}" for x in r]
    originais = {e["id"]: e for e in json.loads(lote.read_text("utf-8"))}
    for e in json.loads((TRAD / "prontos" / lote.name).read_text("utf-8")):
        o = originais[e["id"]]
        if "coberto_por" in e:
            cobertas.setdefault(e["coberto_por"], []).append(o["nome"])
            continue
        if e["nome"] in nomes:
            ruins.append(f"nome repetido: {e['nome']} ({nomes[e['nome']]} e {lote.stem})")
        nomes[e["nome"]] = lote.stem
        entradas.append({"nome": e["nome"], "tipo": e["tipo"], "texto": e["texto"], "chaves": e["chaves"],
                         "pdf": PDF_CERTO.get(e["id"], o["pdf"]), "origem": "srd"})
if ruins:
    sys.exit("Nada gravado:\n" + "\n".join(ruins))
saida = RAIZ / "dados" / "regras_srd.json"
saida.write_text(json.dumps({"entradas": entradas, "cobertas": cobertas}, ensure_ascii=False, indent=1) + "\n",
                 "utf-8", newline="\n")
print(f"{len(entradas)} entradas e {sum(map(len, cobertas.values()))} nomes já cobertos em {saida.name}")
