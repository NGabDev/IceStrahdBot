"""Junta banco/pacotes/*.json (páginas conferidas) em dados/regras_banco.json. Para sem gravar se algo falhar na validação."""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "banco"))
from validar import problemas  # noqa: E402

vistos, entradas, ruins = {}, [], []
for arq in sorted((RAIZ / "banco" / "pacotes").glob("*.json")):
    r, _ = problemas(arq, vistos)
    ruins += [f"{arq.name} {x}" for x in r]
    if not r:
        entradas += [{**e, "origem": "banco"} for e in json.loads(arq.read_text("utf-8"))]
if ruins:
    sys.exit("Nada gravado:\n" + "\n".join(ruins))
saida = RAIZ / "dados" / "regras_banco.json"
saida.write_text(json.dumps(entradas, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
print(f"{len(entradas)} entradas em {saida.name}")
