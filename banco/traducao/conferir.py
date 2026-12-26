"""Confere uma tradução contra o original. Uso: python banco/traducao/conferir.py magias_1 [...]"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf8")
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
from validar import PERMITIDO, PROIBIDO  # noqa: E402

PT = {e["nome"] for p in (AQUI.parent / "pacotes").glob("*.json") for e in json.loads(p.read_text("utf-8"))}
PT |= {e["nome"] for e in json.loads((AQUI.parents[1] / "dados/regras_notion.json").read_text("utf-8"))["entradas"]}
INGLES = re.compile(r"\b(the|you|your|and|with|that|this|when|must|each|target|creature|damage|feet|action|until|which|from)\b", re.I)
NUM = re.compile(r"\d+d\d+|\d+(?:,\d{3})*(?:/\d+)?")


def numeros(t):
    t = re.sub(r"(\d+d) (?=\d)", r"\1", t)  # "10d 10" no original
    return Counter(n.replace(",", "").replace(".", "") for n in NUM.findall(re.sub(r"(?<=\d)[.](?=\d{3}\b)", ",", t)))


def conferir(nome):
    orig = {e["id"]: e for e in json.loads((AQUI / "lotes" / f"{nome}.json").read_text("utf-8"))}
    ruins, vistos = [], set()
    for e in json.loads((AQUI / "prontos" / f"{nome}.json").read_text("utf-8")):
        o = orig.get(e.get("id"))
        q = f"[{e.get('id')}] {o and o['nome']}: "
        if not o or e["id"] in vistos:
            ruins.append(q + "id desconhecido ou repetido")
            continue
        vistos.add(e["id"])
        if set(e) == {"id", "coberto_por"}:
            if e["coberto_por"] not in PT:
                ruins.append(q + f"não existe página com o nome {e['coberto_por']!r}")
            continue
        if set(e) != {"id", "nome", "tipo", "texto", "chaves"}:
            ruins.append(q + f"campos errados: {sorted(e)}")
            continue
        if not re.fullmatch(r"[^()]+ \(.+\)", e["nome"]) or len(e["nome"]) > 100:
            ruins.append(q + 'nome precisa ser "Português (English)", até 100 letras')
        faltam = numeros(o["texto"]) - numeros(e["texto"])
        if faltam:
            ruins.append(q + f"números do original que faltam: {dict(faltam)}")
        if len(ing := INGLES.findall(re.sub(r"\([^)]*\)|\*[^*\n]+\*", "", e["texto"]))) > 0:
            ruins.append(q + f"sobrou inglês: {ing[:5]}")
        if not 0 < len(e["texto"]) <= 3900:
            ruins.append(q + f"texto com {len(e['texto'])} letras")
        # as descrições do equipamento são resumidas à mão; o resto é tradução integral
        if o["tipo"] != "Equipamento" and len(o["texto"]) > 200 and len(e["texto"]) < 0.7 * len(o["texto"]):
            ruins.append(q + "bem mais curto que o original: faltou algo?")
        if e["texto"].count("**") % 2:
            ruins.append(q + "negrito sem fechar")
        if m := PROIBIDO.search(PERMITIDO.sub("", json.dumps(e, ensure_ascii=False))):
            ruins.append(q + f"termo proibido: {m[0]}")
        if not isinstance(e["chaves"], list) or not 1 <= len(e["chaves"]) <= 10:
            ruins.append(q + "use de 1 a 10 chaves")
    ruins += [f"[{i}] {orig[i]['nome']}: falta traduzir" for i in orig.keys() - vistos]
    return ruins, len(vistos)


if __name__ == "__main__":
    falhou = False
    for nome in sys.argv[1:]:
        r, n = conferir(nome)
        falhou |= bool(r)
        print(f"{nome}: {n} entradas,", "OK" if not r else f"{len(r)} problemas")
        print("\n".join("  " + x for x in r))
    sys.exit(falhou)
