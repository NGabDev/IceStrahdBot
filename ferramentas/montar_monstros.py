"""Monta dados/monstros.json a partir do SRD 5.1 (2014, CC-BY-4.0) e das traduções de banco/monstros/.

Os números vêm direto da referência. Texto sem tradução entra em inglês, marcado com 🇬🇧.
Uso: python ferramentas/montar_monstros.py [--faltam]   (--faltam lista os textos ainda em inglês)
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from icebot import traducao  # noqa: E402

BANCO = RAIZ / "banco" / "monstros"
FONTE = RAIZ.parent / "referencias" / "srd51" / "5e-SRD-Monsters.json"


def pares(arquivo: str) -> dict[str, str]:
    return dict(p.split("=", 1) for p in (BANCO / arquivo).read_text("utf-8").strip().split(";"))


NOMES, TRACOS = pares("nomes.txt"), pares("tracos.txt")
_MOLDES = dict(l.split(" => ", 1) for l in (BANCO / "moldes.txt").read_text("utf-8").splitlines() if " => " in l)
MOLDES = {re.sub(r"\s+(?=\.|$)", "", k): v for k, v in _MOLDES.items()}
CORES = {"Black": "Negro", "Blue": "Azul", "Brass": "de Latão", "Bronze": "de Bronze", "Copper": "de Cobre", "Gold": "Dourado",
         "Green": "Verde", "Red": "Vermelho", "Silver": "Prateado", "White": "Branco"}
IDADES = {"Adult": "Adulto", "Ancient": "Ancião", "Young": "Jovem"}
TAMANHOS = {"Tiny": "Miúdo", "Small": "Pequeno", "Medium": "Médio", "Large": "Grande", "Huge": "Enorme", "Gargantuan": "Imenso"}
TIPOS = {"aberration": "aberração", "humanoid": "humanoide", "dragon": "dragão", "elemental": "elemental", "monstrosity": "monstruosidade",
         "construct": "constructo", "beast": "fera", "plant": "planta", "fiend": "corruptor", "ooze": "limo", "fey": "fada", "giant": "gigante",
         "undead": "morto-vivo", "celestial": "celestial"}
DANO = {"acid": "ácido", "bludgeoning": "concussão", "cold": "frio", "fire": "fogo", "force": "energia", "lightning": "elétrico",
        "necrotic": "necrótico", "piercing": "perfuração", "poison": "veneno", "psychic": "psíquico", "radiant": "radiante",
        "slashing": "corte", "thunder": "trovão"}
DEFESAS = {
    "bludgeoning, piercing, and slashing from nonmagical weapons": "concussão, perfuração e corte de armas não mágicas",
    "bludgeoning, piercing, and slashing from nonmagical weapons that aren't silvered": "concussão, perfuração e corte de armas não mágicas que não sejam de prata",
    "bludgeoning, piercing, and slashing from nonmagical weapons that aren't adamantine": "concussão, perfuração e corte de armas não mágicas que não sejam de adamante",
    "piercing and slashing from nonmagical weapons that aren't adamantine": "perfuração e corte de armas não mágicas que não sejam de adamante",
    "damage from spells": "dano de magias", "piercing from magic weapons wielded by good creatures": "perfuração de armas mágicas empunhadas por criaturas boas",
    "bludgeoning, piercing, and slashing from nonmagical attacks (from stoneskin)": "concussão, perfuração e corte de ataques não mágicos (pela magia pele de pedra)"}
CONDICOES = {"Blinded": "cego", "Charmed": "enfeitiçado", "Deafened": "surdo", "Exhaustion": "exaustão", "Frightened": "amedrontado",
             "Grappled": "agarrado", "Paralyzed": "paralisado", "Petrified": "petrificado", "Poisoned": "envenenado", "Prone": "caído",
             "Restrained": "impedido", "Stunned": "atordoado", "Unconscious": "inconsciente"}
SIGLAS = {"STR": "FOR", "DEX": "DES", "CON": "CON", "INT": "INT", "WIS": "SAB", "CHA": "CAR"}
PERICIAS = {"History": "História", "Perception": "Percepção", "Medicine": "Medicina", "Religion": "Religião", "Stealth": "Furtividade",
            "Persuasion": "Persuasão", "Insight": "Intuição", "Deception": "Enganação", "Arcana": "Arcanismo", "Athletics": "Atletismo",
            "Acrobatics": "Acrobacia", "Survival": "Sobrevivência", "Investigation": "Investigação", "Nature": "Natureza",
            "Intimidation": "Intimidação", "Performance": "Atuação"}
SENTIDOS = {"darkvision": "visão no escuro", "blindsight": "percepção às cegas", "tremorsense": "sentido sísmico", "truesight": "visão verdadeira"}
MOVER = {"walk": "", "fly": "voo ", "climb": "escalada ", "burrow": "escavação ", "swim": "natação "}
ATAQUE = {"Melee Weapon Attack": "Ataque corpo a corpo com arma", "Ranged Weapon Attack": "Ataque à distância com arma",
          "Melee or Ranged Weapon Attack": "Ataque com arma, corpo a corpo ou à distância", "Melee Spell Attack": "Ataque de magia corpo a corpo",
          "Ranged Spell Attack": "Ataque de magia à distância", "Melee or Ranged Spell Attack": "Ataque de magia, corpo a corpo ou à distância"}
TENDENCIAS = {
    "lawful": "leal", "neutral": "neutro", "chaotic": "caótico", "good": "bom", "evil": "mau", "unaligned": "sem tendência", "any alignment": "qualquer",
    "any chaotic alignment": "qualquer caótica", "any evil alignment": "qualquer má", "any non-good alignment": "qualquer que não seja boa",
    "any non-lawful alignment": "qualquer que não seja leal", "neutral good (50%) or neutral evil (50%)": "neutro e bom (50%) ou neutro e mau (50%)"}
IDIOMAS = [
    (r"understands infernal", "understands Infernal"), (r"works only with creatures that understand Abyssal", "só com quem entende Abissal"),
    (r"understands commands given in any language but can't speak", "entende ordens em qualquer idioma, mas não fala"),
    (r"understands all languages it (?:knew|spoke) in life but can't speak", "entende todos os idiomas que sabia em vida, mas não fala"),
    (r"understands the languages of its creator but can't speak", "entende os idiomas de quem a criou, mas não fala"),
    (r"understands (.*?) but (?:can't|doesn't) speak(?: it)?", r"entende \1, mas não fala"), (r"any languages it knew in life|the languages it knew in life", "os que sabia em vida"),
    (r"one language known by its creator", "um idioma de quem a criou"), (r"any one language \(usually Common\)", "um idioma qualquer (em geral, Comum)"),
    (r"any one language", "um idioma qualquer"), (r"any two languages", "dois idiomas quaisquer"), (r"any four languages", "quatro idiomas quaisquer"),
    (r"any six languages", "seis idiomas quaisquer"), (r"plus up to five other languages", "e até cinco outros"), (r"\(can't speak in boar form\)", "(não fala em forma de javali)"),
    (r"^all\b", "todos"), (r"\bplus\b", "e"), (r",? and ", " e "), (r"Thieves' cant", "Gíria de Ladrão"), (r"Deep Speech", "Dialeto Subterrâneo"),
    (r"Undercommon", "Subcomum"), (r"Common", "Comum"), (r"Winter Wolf", "Lobo do Inverno"), (r"Blink Dog", "Cão Teleportador"), (r"Giant Eagle", "Águia Gigante"),
    (r"Giant Elk", "Alce Gigante"), (r"Giant Owl", "Coruja Gigante"), (r"\bGiant\b", "Gigante"), (r"Draconic", "Dracônico"), (r"Abyssal", "Abissal"), (r"Elvish", "Élfico"),
    (r"Dwarvish", "Anão"), (r"Gnomish", "Gnômico"), (r"Sylvan", "Silvestre"), (r"Druidic", "Druídico"), (r"Celestial", "Celestial"), (r"Sphinx", "Esfinge")]
VEZES = {"one": "um", "two": "dois", "three": "três", "four": "quatro", "five": "cinco", "six": "seis", "seven": "sete"}
PARTES = {"bite": "mordida", "claws": "garras", "claw": "garra", "tail": "cauda", "beak": "bico", "talons": "garras (talons)", "horns": "chifres", "horn": "chifre",
          "hooves": "cascos", "fist": "punho", "fists": "punhos", "sting": "ferrão", "stinger": "ferrão", "tentacle": "tentáculo", "tentacles": "tentáculos",
          "beard": "barba", "slam": "pancada", "touch": "toque", "chains": "correntes", "horn attack": "chifre", "melee": "corpo a corpo", "ranged": "à distância"}
QUANDO = {"if used with two hands": "se usar as duas mãos", "if used with two hands to make a melee attack": "se usar as duas mãos num ataque corpo a corpo",
          "if wielded with two hands": "se usar as duas mãos", "with shillelagh": "com *shillelagh*", "while enlarged": "enquanto estiver aumentado",
          "in melee": "corpo a corpo", "at range": "à distância", "in Small or Medium form": "em forma Pequena ou Média",
          "if the swarm has half of its hit points or fewer": "se o enxame estiver com metade dos PV ou menos"}
faltam: Counter = Counter()


def metros(p) -> str:
    return f"{float(p) * 0.3:.1f}".rstrip("0").rstrip(".").replace(".", ",")


def pes(n) -> str:
    return f"{n} pés ({metros(n)} m)"


def nome_pt(en: str) -> str:
    if m := re.fullmatch(r"(Adult|Ancient|Young) (\w+) Dragon", en):
        return f"Dragão {CORES[m[2]]} {IDADES[m[1]]}"
    if m := re.fullmatch(r"(\w+) Dragon Wyrmling", en):
        return f"Filhote de Dragão {CORES[m[1]]}"
    return NOMES[en]


def molde(texto: str, nome: str) -> tuple[str, list[str]]:
    base = re.split(r"[,(/]", nome)[0].strip().lower()
    outros = {n for n in ("sphinx", "vampire", "mummy", "tyrannosaurus") if n in nome.lower()}
    for n in sorted({*outros, base, base.split()[-1], "dragon" if "dragon" in base else base}, key=len, reverse=True):
        texto = re.sub(rf"\b{re.escape(n)}\b", "@", texto, flags=re.I)
    texto = re.sub(r"\s+(?=\.|$)", "", re.sub(r"\s+", " ", texto))
    texto = re.sub(r"(?<=\d) ft\.(?= of the @ and aware)", " feet", texto)
    return re.sub(r"\d+", "#", texto).strip(), re.findall(r"\d+", texto)


def traduzir(texto: str, nome: str) -> str | None:
    chave, numeros = molde(texto, nome)
    if (pt := MOLDES.get(chave)) is None:
        return varios_ataques(chave)
    n = iter(numeros)
    return re.sub(r"\{pes\}|#", lambda m: pes(next(n)) if m[0] == "{pes}" else next(n), pt)


def nomes_de_magia() -> dict[str, str]:
    """'cure wounds' -> 'curar ferimentos', pelos nomes que a /regra já usa (o banco vale mais que o SRD)."""
    nomes = {}
    for arquivo in ("regras_srd.json", "regras_banco.json"):
        if (caminho := RAIZ / "dados" / arquivo).exists():
            dados = json.loads(caminho.read_text("utf-8"))
            for r in dados if isinstance(dados, list) else next(v for v in dados.values() if isinstance(v, list)):
                if r.get("tipo") == "Magia" and (m := re.fullmatch(r"(.+?) \((.+)\)", r["nome"])):
                    nomes[m[2].lower()] = m[1].lower()
    return nomes


MAGIAS = {"teleport": "teletransporte", "acid arrow": "flecha ácida", **nomes_de_magia()}
ATRIBUTOS = {"Intelligence": "Inteligência", "Wisdom": "Sabedoria", "Charisma": "Carisma"}
CONJURADORES = {"cleric": "clérigo", "wizard": "mago", "druid": "druida"}
OBSERVACOES = {"self only": "só em si", "any humanoid form": "qualquer forma humanoide", "air elemental only": "só elemental do ar", "fire elemental only": "só elemental do fogo",
               "can create wine instead of water": "pode criar vinho em vez de água"}


def conjuracao(texto: str) -> str | None:
    """Lista de magias de quem conjura. Qualquer pedaço desconhecido devolve None, e o texto fica marcado em inglês."""
    def magias(lista: str) -> str | None:
        saida = []
        for parte in lista.strip().rstrip(".").split(", "):
            m = re.fullmatch(r"([^(*]+?)(?: \(([^)]+)\))?(\*?)", parte.strip())
            if not m or m[1] not in MAGIAS or (m[2] and m[2] not in OBSERVACOES):
                return None
            saida.append(f"*{MAGIAS[m[1]]}*" + (f" ({OBSERVACOES[m[2]]})" if m[2] else "") + ("†" if m[3] else ""))
        return ", ".join(saida)
    texto = re.sub(r"’", "'", texto)
    atributo = re.search(r"spell ?casting ability is (\w+)(?: \(spell save DC (\d+)(?:, \+(\d+) to hit with spell attacks)?\))?", texto)
    marca = r"(At will|\d+/day(?: each)?|(?:- )?Cantrips \(at will\)|(?:- )?\d+(?:st|nd|rd|th) level \(\d+ slots?\)): "
    pedacos = re.split(marca, texto)
    if not atributo or len(pedacos) < 3:
        return None
    inicio, frases = pedacos[0], []
    if m := re.search(r"is an? (\d+)\w\w-level spellcaster", inicio):
        classe = re.search(r"following (\w+) spells prepared", inicio)
        frases.append(f"Conjura como {CONJURADORES[classe[1]]} de {m[1]}º nível.")
    frases.append(f"Atributo: {ATRIBUTOS[atributo[1]]}" + (f" (CD {atributo[2]}" + (f", +{atributo[3]} para acertar" if atributo[3] else "") + ")" if atributo[2] else "") + ".")
    if "no material components" in inicio:
        frases.append("Sem componentes materiais.")
    elif "only verbal components" in inicio:
        frases.append("Só componentes verbais.")
    elif "no components" in inicio:
        frases.append("Sem componentes.")
    if m := re.search(r"can cast ([\w ]+) and ([\w ]+) at will", inicio):
        frases.append(f"**À vontade:** {magias(m[1] + ', ' + m[2])}.")
    nota = ""
    if m := re.search(r" ?\* The \w+ casts these spells on itself before combat\.", pedacos[-1]):
        pedacos[-1], nota = pedacos[-1][:m.start()], " († conjura em si antes do combate.)"
    for rotulo, itens in zip(pedacos[1::2], pedacos[2::2]):
        if (lista := magias(itens)) is None:
            return None
        if m := re.match(r"(\d+)/day( each)?", rotulo):
            rotulo = f"{m[1]} por dia" + (" cada" if m[2] else "")
        elif m := re.search(r"(\d+)\w\w level \((\d+)", rotulo):
            rotulo = f"{m[1]}º nível ({m[2]} espaço{'s' if m[2] != '1' else ''})"
        else:
            rotulo = "Truques" if "Cantrips" in rotulo else "À vontade"
        frases.append(f"**{rotulo}:** {lista}.")
    return " ".join(frases) + nota


def idiomas(texto: str) -> str:
    if texto:
        texto = re.sub(r"telepathy (\d+) ft\.?", lambda m: f"telepatia {pes(m[1])}", texto)
        for a, b in IDIOMAS:
            texto = re.sub(a, b, texto)
    return texto or "nenhum"


def tendencia(texto: str) -> str:
    return TENDENCIAS.get(texto) or " e ".join(TENDENCIAS[p] for p in texto.split())


def varios_ataques(texto: str) -> str | None:
    """'The troll makes three attacks: one with its bite and two with its claws.'"""
    def parte(en: str) -> str | None:
        arma = traducao.item(en.title()).lower()
        return PARTES.get(en) or (arma if arma != en else None)
    if m := re.fullmatch(r"The @ (?:can )?makes? (\w+) (\w+) attacks\.?", texto):
        return f"Faz {VEZES[m[1]]} ataques de {p}." if m[1] in VEZES and (p := parte(m[2])) else None
    m = re.fullmatch(r"The @ (?:can )?makes? (\w+) (melee )?attacks: ((?:,? ?(?:and )?\w+ with its \w+)+)\.?", texto)
    if not m or m[1] not in VEZES:
        return None
    itens = [(VEZES.get(n), parte(p)) for n, p in re.findall(r"(\w+) with its (\w+)", m[3])]
    if any(None in i for i in itens):
        return None
    frases = [f"{n} de {p}" for n, p in itens]
    return f"Faz {VEZES[m[1]]} ataques{' corpo a corpo' if m[2] else ''}: {', '.join(frases[:-1])} e {frases[-1]}."


def dano(texto: str) -> str | None:
    """Traduz '7 (1d8 + 3) piercing damage plus 3 (1d6) fire damage'; None se houver algo além de dano."""
    um = r"(\d+)(?: \(([^)]+)\))? (\w+) damage"
    t = re.sub(r"^, ", "", texto.strip().rstrip("."))
    t = re.sub(r"(damage), (?=\d+ \(\d+d\d+\)[\w ]*damage)", r"\1 or ", t)
    partes = re.split(rf"(,? plus |,? or )(?={um})", t)
    saida, i = "", 0
    while i < len(partes):
        m = re.fullmatch(rf"{um}( .+)?", partes[i])
        if not m or m[3] not in DANO or (m[4] and m[4].strip() not in QUANDO):
            return None
        saida += m[1] + (f" ({m[2]})" if m[2] else "") + f" de {DANO[m[3]]}" + (f" {QUANDO[m[4].strip()]}" if m[4] else "")
        if i + 1 < len(partes):
            saida += (", mais " if m[4] else " mais ") if "plus" in partes[i + 1] else " ou "
        i += 5  # separador e os três grupos do padrão adiante
    return saida


def ataque(texto: str, nome: str) -> str | None:
    m = re.fullmatch(r"([\w ]+ Attack): ?\+(\d+) to hit((?: \(\+\d+ to hit with shillelagh\))?, .*?)\.? Hit: ?(.*)", re.sub(r"\s+", " ", texto))
    if not m or m[1] not in ATAQUE:
        return None
    alvo = re.sub(r"^(?: \(\+(\d+) to hit with shillelagh\))?, ", lambda x: f"(+{x[1]} com *shillelagh*), " if x[1] else "", m[3])
    for a, b in ((r"reach (\d+) ft\.?", lambda x: f"alcance {pes(x[1])}"),
                 (r"range (\d+)/(\d+) ft\.?", lambda x: f"distância {x[1]}/{x[2]} pés ({metros(x[1])}/{metros(x[2])} m)"),
                 (r"range (\d+) ft\.?", lambda x: f"distância {pes(x[1])}"),
                 (r"one (\w+) or smaller creature$", lambda x: f"uma criatura de tamanho {TAMANHOS.get(x[1], x[1])} ou menor"),
                 (r"one creature in the swarm's space$", lambda x: "uma criatura no espaço do enxame"),
                 (r"one target in the swarm's space$", lambda x: "um alvo no espaço do enxame"), (r"one prone creature$", lambda x: "uma criatura caída"),
                 (r"one willing creature, or a creature that is grappled by the \w+, incapacitated, or restrained$",
                  lambda x: "uma criatura que aceite, ou que esteja agarrada por esta, incapacitada ou impedida"),
                 (r"one target not grappled by the \w+$", lambda x: "um alvo que esta criatura não esteja agarrando"),
                 (r"one target$", lambda x: "um alvo"), (r"one creature$", lambda x: "uma criatura"), (r"\bor\b", lambda x: "ou")):
        alvo = re.sub(a, b, alvo)
    if re.search(r"\b(one|the|target|creature|reach|range)\b", alvo):
        return None
    efeito = m[4]
    if (feito := dano(efeito)) is None:
        cortes = [c for c in re.finditer(r"(?<= damage)(\.|, and) ", efeito) if dano(efeito[:c.start()])]
        feito, resto = "", efeito
        if cortes:
            feito, resto = dano(efeito[:cortes[-1].start()]) + ". ", efeito[cortes[-1].end():]
        resto = resto[0].upper() + resto[1:]
        if (pt := traduzir(resto, nome)) is None:
            faltam[resto] += 1
            pt = f"🇬🇧 {resto}"
        feito += pt
    return f"{ATAQUE[m[1]]}: +{m[2]} para acertar{" " if alvo.startswith("(") else ", "}{alvo}. Acerto: {feito}".rstrip(".") + "."


def habilidade(a: dict, nome: str) -> str:
    en, uso = re.fullmatch(r"(.*?)(?: \((.*)\))?", a["name"]).groups()
    titulo = TRACOS.get(en) or traducao.item(en)
    if uso:
        uso = re.sub(r"Recharge (\d)-(\d)", r"recarga \1-\2", re.sub(r"Recharge 6", "recarga 6", uso))
        uso = re.sub(r"(\d+)/Day", r"\1 por dia", uso).replace("Costs 2 Actions", "custa 2 ações").replace("Costs 3 Actions", "custa 3 ações")
        uso = re.sub(r"Recharges? after a Short or Long Rest", "recarrega após descanso curto ou longo", uso)
        for a_en, a_pt in (("1/Turn", "1 por turno"), ("Hag Form Only", "só em forma de bruxa"), ("Bite in Beast Form", "mordida em forma de fera"),
                           ("Boar or Hybrid Form Only", "só em forma de javali ou híbrida"), ("Object Form Only", "só em forma de objeto"),
                           ("Oni Form Only", "só em forma de oni"), ("Fiend Form Only", "só em forma de corruptor")):
            uso = uso.replace(a_en, a_pt)
        titulo += f" ({uso})"
    if u := a.get("usage"):
        if u["type"] == "recharge on roll":
            limite = "recarga 6" if u["min_value"] == 6 else f"recarga {u['min_value']}-6"
        elif u["type"] == "per day":
            limite = f"{u['times']} por dia"
        else:
            limite = "recarrega após descanso curto ou longo"
        titulo += f" ({limite})"
    texto = re.sub(r"\s+", " ", a.get("desc") or "").strip()  # uma linha só, para a marca 🇬🇧 valer para o texto todo
    pt = traduzir(texto, nome) or (conjuracao(texto) if a.get("spellcasting") else None) or ataque(texto, nome)
    if pt is None:
        faltam[texto] += 1
        pt = f"🇬🇧 {texto}"
    return f"- **{titulo}:** {pt}"


def lista(nomes: list[str]) -> str:
    return "; ".join(DEFESAS.get(n) or DANO[n] if n in DEFESAS or n in DANO else ", ".join(DANO.get(x, x) for x in n.split(", ")) for n in nomes)


def ficha(m: dict) -> dict:
    en, sinal = m["name"], lambda n: f"{n:+d}"
    nd = {0.125: "1/8", 0.25: "1/4", 0.5: "1/2"}.get(m["challenge_rating"], str(int(m["challenge_rating"])))
    tipo = TIPOS.get(m["type"], "enxame de feras Miúdas" if "swarm" in m["type"] else m["type"])
    cas = []
    for c in m["armor_class"]:
        porque = {"natural": "armadura natural", "armor": ", ".join(traducao.item(x["name"]) for x in c.get("armor") or []),
                  "spell": f"com {MAGIAS.get((c.get('spell') or {}).get('name', '').lower(), 'magia')}",
                  "condition": CONDICOES.get((c.get("condition") or {}).get("name", ""), "")}.get(c["type"], "")
        cas.append(str(c["value"]) + (f" ({porque})" if porque else ""))
    desloc = [f"{MOVER[k]}{pes(re.match(r'[0-9]+', v)[0])}" for k, v in m["speed"].items() if k in MOVER]
    atrs = [("FOR", "strength"), ("DES", "dexterity"), ("CON", "constitution"), ("INT", "intelligence"), ("SAB", "wisdom"), ("CAR", "charisma")]
    resist = [f"{SIGLAS[p['proficiency']['name'][-3:]]} {sinal(p['value'])}" for p in m["proficiencies"] if p["proficiency"]["name"].startswith("Sav")]
    pericias = [f"{PERICIAS[p['proficiency']['name'][7:]]} {sinal(p['value'])}" for p in m["proficiencies"] if p["proficiency"]["name"].startswith("Skill")]
    sentidos = [f"{SENTIDOS[k]} {pes(re.match(r'[0-9]+', v)[0])}" for k, v in m["senses"].items() if k in SENTIDOS]
    linhas = [f"*{TAMANHOS[m['size']]} · {tipo} · tendência: {tendencia(m['alignment'])}*",
              f"**CA:** {' ou '.join(cas)} · **PV:** {m['hit_points']} ({m['hit_points_roll']})",
              "**Deslocamento:** " + ", ".join(desloc) + (" (paira)" if m["speed"].get("hover") else ""),
              " · ".join(f"{s} {m[k]} ({sinal((m[k] - 10) // 2)})" for s, k in atrs)]
    for rotulo, valor in (("Testes de resistência", ", ".join(resist)), ("Perícias", ", ".join(pericias)),
                          ("Vulnerável a", lista(m["damage_vulnerabilities"])), ("Resistente a", lista(m["damage_resistances"])),
                          ("Imune a", lista(m["damage_immunities"])),
                          ("Imune às condições", ", ".join(condicoes_imunes(m["condition_immunities"])))):
        if valor:
            linhas.append(f"**{rotulo}:** {valor}")
    linhas += [f"**Sentidos:** {', '.join([*sentidos, 'Percepção passiva ' + str(m['senses']['passive_perception'])])}",
               f"**Idiomas:** {idiomas(m['languages'])}", f"**ND:** {nd} ({m['xp']} XP) · **Proficiência:** +{m['proficiency_bonus']}"]
    for titulo, chave in (("Características", "special_abilities"), ("Ações", "actions"), ("Reações", "reactions"), ("Ações lendárias", "legendary_actions")):
        if m.get(chave):
            linhas += ["", f"__{titulo}__", *(habilidade(a, en) for a in m[chave])]
    return {"nome": nome_pt(en), "en": en, "nd": nd, "tipo": tipo, "texto": "\n".join(linhas)}


def condicoes_imunes(lista: list[dict]) -> list[str]:
    """Em 6 monstros a fonte repete Blinded no lugar de Deafened (a lista vem em ordem alfabética)."""
    nomes = []
    for c in lista:
        nomes.append(CONDICOES["Deafened" if c["name"] == "Blinded" and "cego" in nomes else c["name"]])
    return nomes


def main() -> None:
    fichas = sorted((ficha(m) for m in json.loads(FONTE.read_text("utf-8"))), key=lambda f: f["nome"])
    (RAIZ / "dados" / "monstros.json").write_text(json.dumps(fichas, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
    ingles = sum("🇬🇧" in f["texto"] for f in fichas)
    print(f"{len(fichas)} monstros; {len(fichas) - ingles} todos em português; {len(faltam)} textos ainda em inglês")
    if "--faltam" in sys.argv:
        print("\n".join(f"{n} {t}" for t, n in faltam.most_common()))


if __name__ == "__main__":
    main()
