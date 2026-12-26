"""Monta dados/regras.json a partir do SRD 5.1 (2014). Rode de novo só se mudar as fontes.

Uso: python ferramentas/montar_regras.py <pasta srd51> <pasta texto do PHB>
Do PHB entra apenas o número da página, nunca o texto. Monstros, itens mágicos e
seções de Mestre ficam de fora de propósito: o bot é para os jogadores.
"""
import json
import re
import sys
from pathlib import Path

SECOES = {  # lista do que PODE entrar
    "The Order of Combat", "Movement and Position", "Actions in Combat", "Making an Attack", "Cover",
    "Damage and Healing", "Mounted Combat", "Underwater Combat", "Ability Scores and Modifiers",
    "Advantage and Disadvantage", "Proficiency Bonus", "Ability Checks", "Using Each Ability",
    "Saving Throws", "Time", "Movement", "The Environment", "Resting", "Between Adventures",
    "What Is a Spell?", "Casting a Spell", "Standard Exchange Rates", "Attunement",
    "Wearing and Wielding Items", "Activating an Item",
}
LIMITE = 3500


def fatiar(texto):
    partes, atual = [], ""
    for par in re.split(r"\n\s*\n", texto.strip()):
        while len(par) > LIMITE:
            partes += [atual] if atual else []
            atual, corte = "", par.rfind("\n", 0, LIMITE)
            corte = corte if corte > 0 else LIMITE
            partes.append(par[:corte])
            par = par[corte:].lstrip("\n")
        if atual and len(atual) + len(par) > LIMITE:
            partes.append(atual)
            atual = ""
        atual = f"{atual}\n\n{par}" if atual else par
    return partes + ([atual] if atual.strip() else [])


def main(srd, phb):
    def ler(nome):
        return json.loads((srd / f"5e-SRD-{nome}.json").read_text("utf-8"))

    paginas = {}
    for arq in sorted(phb.glob("*.txt")):
        if arq.name.startswith(("00_", "39_")):  # sumário e índice
            continue
        pagina = None
        for linha in arq.read_text("utf-8").splitlines():
            if m := re.match(r"=== PDF (\d+)", linha):
                pagina = int(m[1])
            elif pagina and 3 < len(linha.strip()) < 60 and linha.strip().upper() == linha.strip():
                paginas.setdefault(re.sub(r"[^A-Z]+", " ", linha).strip(), []).append(pagina)

    entradas = []

    def add(nome, tipo, texto):
        texto = texto.replace("***", "**").strip()
        if not texto:
            return
        partes = fatiar(texto)
        achadas = sorted(set(paginas.get(re.sub(r"[^A-Z]+", " ", nome.upper()).strip(), [])))
        for i, parte in enumerate(partes, 1):
            entradas.append({
                "nome": nome if len(partes) == 1 else f"{nome} ({i}/{len(partes)})",
                "tipo": tipo, "texto": parte, "pdf": achadas if len(achadas) <= 3 else [],
            })

    for x in ler("Conditions"):
        add(x["name"], "Condição", "\n".join(x["desc"]))
    for x in ler("Rule-Sections"):
        if x["name"] not in SECOES:
            continue
        titulo, corpo = x["name"], []
        for linha in x["desc"].splitlines() + ["# fim"]:
            if m := re.match(r"#+\s+(.*)", linha):
                add(titulo, "Regra", "\n".join(corpo))
                titulo, corpo = m[1].strip(" *#"), []
            else:
                corpo.append(linha)
    for x in ler("Spells"):
        comp = ", ".join(x["components"]) + (f" ({x['material']})" if x.get("material") else "")
        nivel = f"nível {x['level']}" if x["level"] else "truque"
        topo = (f"*{x['school']['name']}, {nivel}{' (ritual)' if x['ritual'] else ''}*\n"
                f"**Tempo:** {x['casting_time']} · **Alcance:** {x['range']}\n**Componentes:** {comp}\n"
                f"**Duração:** {'Concentração, ' if x['concentration'] else ''}{x['duration']}\n"
                f"**Classes:** {', '.join(c['name'] for c in x['classes'])}")
        texto = "\n\n".join([topo, *x["desc"]])
        if x.get("higher_level"):
            texto += "\n\n**Em níveis superiores:** " + " ".join(x["higher_level"])
        add(x["name"], "Magia", texto)
    vistos = set()
    for x in ler("Features"):
        if (x["name"], x["class"]["name"]) not in vistos:
            vistos.add((x["name"], x["class"]["name"]))
            add(x["name"], f"{x['class']['name']} {x['level']}", "\n\n".join(x["desc"]))
    for x in ler("Traits"):
        racas = ", ".join(r["name"] for r in x["races"] + x["subraces"])
        add(x["name"], f"Traço: {racas}"[:60], "\n\n".join(x["desc"]))
    for x in ler("Equipment"):
        linhas = [f"**Categoria:** {x['equipment_category']['name']}"]
        if c := x.get("cost"):
            linhas.append(f"**Custo:** {c['quantity']} {c['unit']}")
        if x.get("weight"):
            linhas.append(f"**Peso:** {x['weight']} lb")
        if d := x.get("damage"):
            linhas.append(f"**Dano:** {d['damage_dice']} {d['damage_type']['name']}")
        if d := x.get("two_handed_damage"):
            linhas.append(f"**Duas mãos:** {d['damage_dice']}")
        if x.get("properties"):
            linhas.append("**Propriedades:** " + ", ".join(p["name"] for p in x["properties"]))
        if a := x.get("armor_class"):
            des = " + Des" + (f" (máx. {a['max_bonus']})" if a.get("max_bonus") else "") if a["dex_bonus"] else ""
            linhas.append(f"**CA:** {a['base']}{des}")
        if x.get("str_minimum"):
            linhas.append(f"**Força mínima:** {x['str_minimum']}")
        if x.get("stealth_disadvantage"):
            linhas.append("**Furtividade:** desvantagem")
        add(x["name"], "Equipamento", "\n".join(linhas + ["", *(x.get("desc") or [])]))

    destino = Path(__file__).resolve().parent.parent / "dados" / "regras.json"
    destino.write_text(json.dumps(entradas, ensure_ascii=False, indent=0), "utf-8")
    print(len(entradas), "entradas;", sum(bool(e["pdf"]) for e in entradas), "com página do PHB")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
