"""Compara os números das regras com o SRD 5.1 (2014). A referência fica fora do projeto; sem ela, os testes são pulados."""
import json
import re
from pathlib import Path

import pytest

import bot

SRD = Path(__file__).resolve().parents[2] / "referencias" / "srd51"
pytestmark = pytest.mark.skipif(not SRD.exists(), reason="sem a referência do SRD 5.1 neste PC")
MOEDA = {"cp": "pc", "sp": "pp", "ep": "pe", "gp": "po", "pp": "pl"}


def simples(t: str) -> str:
    return re.sub(r"[^a-z]", "", t.lower())


def ler(nome: str) -> list[dict]:
    arq = SRD / f"5e-SRD-{nome}.json"
    return json.loads(arq.read_text("utf-8")) if arq.exists() else []


def paginas(tipo: str) -> dict[str, dict]:
    achadas = {}
    for e in bot.regras.entradas:
        if e["tipo"] == tipo and (m := re.search(r"\(([^()]+)\)$", e["nome"])):
            achadas.setdefault(simples(m[1]), e)
    return achadas


def erros_da_magia(s: dict, texto: str) -> list[str]:
    cab = texto.split("\n")[0]
    faltam = []
    if not ("truque" in cab if s["level"] == 0 else f"{s['level']}º" in cab):
        faltam.append(f"nível {s['level']}")
    if s["concentration"] != ("concentra" in cab.lower()):
        faltam.append("concentração")
    if s["ritual"] != ("ritual" in cab.lower()):
        faltam.append("ritual")
    if (r := re.match(r"(\d+) feet", s["range"])) and not re.search(rf"\b{r[1]} pés", cab):
        faltam.append(f"alcance {s['range']}")
    if (d := re.search(r"(\d+) (minute|hour|day|round)", s["duration"])) and not re.search(rf"\b{d[1]} (minuto|hora|dia|rodada)", cab):
        faltam.append(f"duração {s['duration']}")
    ingles = re.sub(r"(\d+d) (?=\d)", r"\1", " ".join(s["desc"] + s.get("higher_level", [])))
    if dados := set(re.findall(r"\d+d\d+", ingles)) - set(re.findall(r"\d+d\d+", texto)):
        faltam.append(f"dados {sorted(dados)}")
    if comp := [c for c in s["components"] if not re.search(rf"\b{c}\b", cab)]:
        faltam.append(f"componentes {comp}")
    return faltam


def erros_do_equipamento(q: dict, texto: str) -> list[str]:
    t = re.sub(r"(?<=\d)\.(?=\d{3}\b)", "", texto)  # 1.500 po
    faltam = []
    if not re.search(rf"\b{q['cost']['quantity']} {MOEDA[q['cost']['unit']]}\b", t):
        faltam.append(f"custo {q['cost']}")
    if q.get("weight") and not re.search(rf"\b{str(q['weight']).replace('.', '[.,]')} (lb|libra)", t):
        faltam.append(f"peso {q['weight']}")
    faltam += [f"dano {q[d]['damage_dice']}" for d in ("damage", "two_handed_damage") if q.get(d) and q[d]["damage_dice"] not in t]
    if q.get("armor_class") and not re.search(rf"\b{q['armor_class']['base']}\b", t):
        faltam.append(f"CA {q['armor_class']['base']}")
    return faltam


def test_magias_do_banco_batem_com_o_srd():
    banco = {k: e for k, e in paginas("Magia").items() if e["origem"] == "banco"}
    comuns = [(s, banco[simples(s["name"])]) for s in ler("Spells") if simples(s["name"]) in banco]
    assert len(comuns) > 120
    assert {e["nome"]: x for s, e in comuns if (x := erros_da_magia(s, e["texto"]))} == {}


def test_armas_e_armaduras_batem_com_o_srd():
    pag, ruins, n = paginas("Equipamento"), {}, 0
    for q in ler("Equipment"):
        if q.get("damage") or q.get("armor_class"):
            nomes = (q["name"], ", ".join(reversed(q["name"].split(", "))), q["name"].removesuffix(" Armor"))
            e = next((pag[simples(x)] for x in nomes if simples(x) in pag), None)
            n += 1
            if x := erros_do_equipamento(q, e["texto"]) if e else ["sem página"]:
                ruins[q["name"]] = x
    assert n > 40 and ruins == {}


def test_a_comparacao_acusa_numero_trocado():
    s = next(s for s in ler("Spells") if s["name"] == "Fireball")
    texto = paginas("Magia")["fireball"]["texto"]
    assert erros_da_magia(s, texto) == []
    assert erros_da_magia(s, texto.replace("8d6", "7d6")) and erros_da_magia(s, texto.replace("150 pés", "120 pés"))
    q = next(q for q in ler("Equipment") if q["name"] == "Greatsword")
    t = paginas("Equipamento")["greatsword"]["texto"]
    assert erros_do_equipamento(q, t) == [] and erros_do_equipamento(q, t.replace("2d6", "2d8"))
