"""Checagem automática de formato e de termos proibidos. Uso: python banco/validar.py arquivo.json [...]"""
import json
import re
import sys

sys.stdout.reconfigure(encoding="utf8")
PROIBIDO = re.compile(r"strahd|bar[oó]via|ravenloft|vistani|van richten|vampir|casa da morte|death house|curse of", re.I)
# nome oficial de uma magia do Livro do Jogador, não é spoiler
PERMITIDO = re.compile(r"vampiric touch|toque vamp[ií]rico", re.I)
CAMPOS = {"nome", "tipo", "texto", "pdf", "chaves", "fonte"}


def problemas(caminho, vistos):
    ruins = []
    try:
        with open(caminho, encoding="utf-8") as f:
            lista = json.load(f)
    except ValueError as e:
        return [f"JSON inválido: {e}"], 0
    for i, e in enumerate(lista):
        q = f"[{i}] {str(e.get('nome'))[:50]}: "
        if set(e) != CAMPOS:
            ruins.append(q + f"campos {sorted(set(e) ^ CAMPOS)}")
            continue
        t = e["texto"]
        if not re.fullmatch(r".+ \([^()]+\)", e["nome"]):
            ruins.append(q + 'nome fora do padrão "Português (English)"')
        if e["nome"].lower() in vistos:
            ruins.append(q + f"repetido em {vistos[e['nome'].lower()]}")
        vistos[e["nome"].lower()] = caminho
        if not 60 <= len(t) <= 3500:
            ruins.append(q + f"texto com {len(t)} caracteres")
        if re.search(r"^\s*\||</?\w+>|https?://", t, re.M):
            ruins.append(q + "tabela, HTML ou link no texto")
        if t.count("**") % 2:
            ruins.append(q + "negrito sem fechar")
        if m := PROIBIDO.search(PERMITIDO.sub("", json.dumps(e, ensure_ascii=False))):
            ruins.append(q + f"termo proibido: {m[0]}")
        if not isinstance(e["pdf"], list) or any(not re.fullmatch(r"\d{1,3}(-\d{1,3})?", str(p)) for p in e["pdf"]):
            ruins.append(q + "pdf precisa ser lista de páginas em texto")
        elif e["fonte"].startswith("PHB") and not e["pdf"]:
            ruins.append(q + "fonte PHB sem página")
        if not 3 <= len(e["chaves"]) <= 10:
            ruins.append(q + "use de 3 a 10 chaves")
    return ruins, len(lista)


if __name__ == "__main__":
    vistos, falhou = {}, False
    for c in sys.argv[1:]:
        r, n = problemas(c, vistos)
        falhou |= bool(r)
        print(f"{c}: {n} entradas,", "OK" if not r else f"{len(r)} problemas")
        print("\n".join("  " + x for x in r))
    sys.exit(falhou)
