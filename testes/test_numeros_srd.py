"""Compara os números das regras com o SRD 5.1 (2014). A referência fica fora do projeto; sem ela, os testes são pulados."""
import json
import re
from pathlib import Path

import pytest

import bot

SRD = Path(__file__).resolve().parents[2] / "referencias" / "srd51"
com_srd = pytest.mark.skipif(not SRD.exists(), reason="sem a referência do SRD 5.1 neste PC")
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


@com_srd
def test_magias_do_banco_batem_com_o_srd():
    banco = {k: e for k, e in paginas("Magia").items() if e["origem"] == "banco"}
    comuns = [(s, banco[simples(s["name"])]) for s in ler("Spells") if simples(s["name"]) in banco]
    assert len(comuns) > 120
    assert {e["nome"]: x for s, e in comuns if (x := erros_da_magia(s, e["texto"]))} == {}


@com_srd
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


@com_srd
def test_a_comparacao_acusa_numero_trocado():
    s = next(s for s in ler("Spells") if s["name"] == "Fireball")
    texto = paginas("Magia")["fireball"]["texto"]
    assert erros_da_magia(s, texto) == []
    assert erros_da_magia(s, texto.replace("8d6", "7d6")) and erros_da_magia(s, texto.replace("150 pés", "120 pés"))
    q = next(q for q in ler("Equipment") if q["name"] == "Greatsword")
    t = paginas("Equipamento")["greatsword"]["texto"]
    assert erros_do_equipamento(q, t) == [] and erros_do_equipamento(q, t.replace("2d6", "2d8"))


# magias que o SRD não tem: valores conferidos com o texto do PHB 2014 em 27/12/2026 (dados, pés, duração, concentração)
CONFERIDAS_NO_LIVRO = {
    "Armor of Agathys": ("", "", "1 hora", False),
    "Arms of Hadar": ("1d6 2d6", "10", "", False),
    "Aura of Vitality": ("2d6", "30", "1 minuto", True),
    "Beast Sense": ("", "", "1 hora", True),
    "Blade Ward": ("", "", "1 rodada", False),
    "Blinding Smite": ("3d8", "", "1 minuto", True),
    "Chromatic Orb": ("1d8 3d8", "90", "", False),
    "Cloud of Daggers": ("2d4 4d4", "60", "1 minuto", True),
    "Compelled Duel": ("", "30", "1 minuto", True),
    "Conjure Barrage": ("3d8", "60", "", False),
    "Cordon of Arrows": ("1d6", "5", "8 hora", False),
    "Crown of Madness": ("", "120", "1 minuto", True),
    "Crusader's Mantle": ("1d4", "", "1 minuto", True),
    "Dissonant Whispers": ("1d6 3d6", "60", "", False),
    "Elemental Weapon": ("1d4 2d4 3d4", "", "1 hora", True),
    "Ensnaring Strike": ("1d6", "", "1 minuto", True),
    "Feign Death": ("", "", "1 hora", False),
    "Friends": ("", "", "1 minuto", True),
    "Hail of Thorns": ("1d10 6d10", "", "1 minuto", True),
    "Hex": ("1d6", "90", "1 hora", True),
    "Hunger of Hadar": ("2d6", "150", "1 minuto", True),
    "Leomund's Tiny Hut": ("", "10", "1 minuto", False),
    "Lightning Arrow": ("1d8 2d8 4d8", "", "1 minuto", True),
    "Melf's Acid Arrow": ("1d4 2d4 4d4", "90", "", False),
    "Nystul's Magic Aura": ("", "", "24 hora", False),
    "Phantasmal Force": ("1d6", "60", "1 minuto", True),
    "Ray of Sickness": ("1d8 2d8", "60", "", False),
    "Searing Smite": ("1d6", "", "1 minuto", True),
    "Tasha's Hideous Laughter": ("", "30", "1 minuto", True),
    "Tenser's Floating Disk": ("", "30", "1 hora", False),
    "Thorn Whip": ("1d6 2d6 3d6 4d6", "30", "", False),
    "Thunderous Smite": ("2d6", "", "1 minuto", True),
    "Witch Bolt": ("1d12", "30", "1 minuto", True),
    "Wrathful Smite": ("1d6", "", "1 minuto", True),
}


@pytest.mark.parametrize("nome", CONFERIDAS_NO_LIVRO)
def test_magia_fora_do_srd_continua_como_no_livro(nome):
    texto = paginas("Magia")[simples(nome)]["texto"]
    cab = texto.split("\n")[0]
    pes, dura = re.search(r"(\d+) pés", cab), re.search(r"(\d+) (minuto|hora|dia|rodada)", cab)
    assert CONFERIDAS_NO_LIVRO[nome] == (" ".join(sorted(set(re.findall(r"\d+d\d+", texto)))), pes[1] if pes else "",
                                         dura[0] if dura else "", "concentra" in cab.lower())


CLASSES = {"barbarian": 12, "paladin": 10, "ranger": 10, "rogue": 8, "druid": 8, "warlock": 8, "wizard": 6}  # dado de vida
LIVRO_VENCE = {("warlock", 4, "invocações"): 2}  # o arquivo do SRD diz 3; o livro (PDF 107) diz 2


def pagina_da_classe(classe: str) -> str:
    return next(e["texto"] for e in bot.regras.entradas if "visão geral" in e["nome"] and e["nome"].lower().endswith(f"({classe})"))


def erros_da_classe(classe: str, texto: str) -> list[str]:
    ruins = [] if re.search(rf"1d{CLASSES[classe]} por nível", texto) else ["dado de vida"]
    linhas = {int(m[1]): m[0] for m in re.finditer(r"^- \*\*(\d)º.*$", texto, re.M)}
    for n in (n for n in ler("Levels") if n["class"]["index"] == classe and n["level"] <= 5 and not n.get("subclass")):
        nivel, linha = n["level"], linhas.get(n["level"], "")
        c, s = n.get("class_specific") or {}, n.get("spellcasting") or {}
        espacos = {(q, k) for k in range(1, 10) if (q := s.get(f"spell_slots_level_{k}"))}
        if {(int(q), int(k)) for q, k in re.findall(r"(\d) (?:espaços? )?de (\d)º", linha)} != espacos:
            ruins.append(f"{nivel}º espaços {espacos}")
        for nome, certo, padrao in (
                ("truques", s.get("cantrips_known"), r"(\d) truques"), ("magias", s.get("spells_known"), r"(\d) magias"),
                ("invocações", c.get("invocations_known"), r"(?:Invocações Místicas \(|; )(\d)(?:\)| invocações)"),
                ("Fúrias", c.get("rage_count"), r"(\d) Fúrias"), ("dano da Fúria", c.get("rage_damage_bonus"), r"\+(\d)\):"),
                ("Ataque Furtivo", (c.get("sneak_attack") or {}).get("dice_count"), r"(\d)d6")):
            certo = LIVRO_VENCE.get((classe, nivel, nome), certo)
            if certo and ((m := re.search(padrao, linha)) is None or int(m[1]) != certo):
                ruins.append(f"{nivel}º {nome} {certo}")
        prof = n["prof_bonus"]
        if not (re.search(rf"\((?:proficiência )?\+{prof}\b", linha) or "+2 do 1º ao 4º nível, +3 no 5º" in texto):
            ruins.append(f"{nivel}º proficiência +{prof}")
    return ruins


@com_srd
@pytest.mark.parametrize("classe", CLASSES)
def test_tabela_da_classe_bate_com_o_srd(classe):
    assert erros_da_classe(classe, pagina_da_classe(classe)) == []


@com_srd
@pytest.mark.parametrize("classe, certo, errado", [
    ("barbarian", "3 Fúrias; +2", "4 Fúrias; +2"), ("barbarian", "+2; 2 Fúrias; +2", "+2; 2 Fúrias; +3"), ("barbarian", "1d12 por", "1d10 por"),
    ("paladin", "2 de 2º", "3 de 2º"), ("paladin", "(+3;", "(+2;"), ("ranger", "4 magias", "5 magias"), ("rogue", "3d6", "4d6"),
    ("druid", "4 de 1º e 3 de 2º", "4 de 1º e 2 de 2º"), ("wizard", "4 truques", "5 truques"), ("wizard", "+3 no 5º", "+4 no 5º"),
    ("warlock", "3 invocações", "4 invocações"), ("warlock", "Místicas (2)", "Místicas (3)"), ("warlock", "2 espaços de 3º", "2 espaços de 2º")])
def test_a_comparacao_da_classe_acusa_numero_trocado(classe, certo, errado):
    texto = pagina_da_classe(classe)
    assert certo in texto and erros_da_classe(classe, texto.replace(certo, errado, 1))


@com_srd
def test_proficiencia_do_1_ao_20_bate_com_o_srd():
    texto = next(e["texto"] for e in bot.regras.entradas if e["nome"].endswith("(Character Advancement)"))
    certos = {n["level"]: n["prof_bonus"] for n in ler("Levels") if n["class"]["index"] == "wizard" and not n.get("subclass")}
    assert {int(n): int(p) for n, p in re.findall(r"\*\*Nível (\d+):\*\* [\d.]+ XP, \+(\d)", texto)} == certos and len(certos) == 20
