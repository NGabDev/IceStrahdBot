"""Busca nas regras de 2014: páginas do Notion em português e o SRD 5.1 em inglês."""
import json
import re
from pathlib import Path

from .fichas import normalizar

# nome em inglês -> nomes em português
PT = {
    "Blinded": "cego", "Charmed": "enfeitiçado", "Deafened": "surdo", "Exhaustion": "exaustão",
    "Frightened": "amedrontado", "Grappled": "agarrado", "Incapacitated": "incapacitado",
    "Invisible": "invisível", "Paralyzed": "paralisado", "Petrified": "petrificado",
    "Poisoned": "envenenado", "Prone": "caído, derrubado", "Restrained": "contido, impedido",
    "Stunned": "atordoado", "Unconscious": "inconsciente",
    "Grappling": "agarrar", "Shoving a Creature": "empurrar", "Opportunity Attacks": "ataque de oportunidade",
    "Two-Weapon Fighting": "combate com duas armas", "Cover": "cobertura", "Surprise": "surpresa",
    "Initiative": "iniciativa", "Reactions": "reação", "Bonus Actions": "ação bônus",
    "Dash": "disparada, correr", "Disengage": "desengajar", "Dodge": "esquivar", "Help": "ajudar",
    "Hide": "esconder", "Ready": "preparar ação", "Search": "procurar", "Use an Object": "usar um objeto",
    "Attack": "atacar", "Cast a Spell": "conjurar uma magia", "Critical Hits": "acerto crítico",
    "Short Rest": "descanso curto", "Long Rest": "descanso longo", "Death Saving Throws": "salvaguarda contra a morte",
    "Falling Unconscious": "cair inconsciente", "Stabilizing a Creature": "estabilizar",
    "Temporary Hit Points": "pontos de vida temporários", "Healing": "cura",
    "Instant Death": "morte instantânea", "Damage Resistance and Vulnerability": "resistência e vulnerabilidade",
    "Advantage and Disadvantage": "vantagem e desvantagem", "Proficiency Bonus": "bônus de proficiência",
    "Concentration": "concentração", "Rituals": "ritual", "Components": "componentes",
    "Saving Throws": "salvaguarda, teste de resistência", "Difficult Terrain": "terreno difícil",
    "Being Prone": "estar caído, levantar", "Falling": "queda", "Suffocating": "sufocar",
    "Vision and Light": "visão e luz", "Lifting and Carrying": "capacidade de carga, peso",
    "Passive Checks": "teste passivo, percepção passiva", "Hiding": "esconder, furtividade",
    "Working Together": "trabalhar juntos, ajuda", "Group Checks": "teste em grupo", "Contests": "disputa",
    "Attunement": "sintonização", "Melee Attacks": "ataque corpo a corpo, ataque desarmado", "Underwater Combat": "combate submerso",
    "Mounted Combat": "combate montado", "Jumping": "pular, salto", "Travel Pace": "ritmo de viagem",
    "Rage": "fúria", "Sneak Attack": "ataque furtivo", "Cunning Action": "ação ardilosa",
    "Divine Smite": "golpe divino, destruição divina", "Lay on Hands": "cura pelas mãos",
    "Expertise": "especialização", "Unarmored Defense": "defesa sem armadura", "Reckless Attack": "ataque descuidado",
    "Danger Sense": "sentido de perigo", "Fighting Style": "estilo de luta", "Favored Enemy": "inimigo favorito",
    "Natural Explorer": "explorador natural", "Arcane Recovery": "recuperação arcana", "Wild Shape": "forma selvagem",
    "Eldritch Invocations": "invocações místicas", "Pact Magic": "magia de pacto", "Extra Attack": "ataque extra",
    "Darkvision": "visão no escuro", "Fey Ancestry": "ancestralidade feérica", "Lucky": "sortudo",
    "Fireball": "bola de fogo", "Magic Missile": "mísseis mágicos", "Shield": "escudo arcano, escudo",
    "Mage Armor": "armadura arcana", "Cure Wounds": "curar ferimentos", "Healing Word": "palavra curativa",
    "Bless": "bênção", "Bane": "perdição", "Detect Magic": "detectar magia", "Identify": "identificar",
    "Misty Step": "passo nebuloso", "Eldritch Blast": "rajada mística", "Guiding Bolt": "raio guia",
    "Spiritual Weapon": "arma espiritual", "Protection from Poison": "proteção contra veneno",
    "Hunter's Mark": "marca do caçador", "Hideous Laughter": "riso histérico", "Sleep": "sono",
    "Invisibility": "invisibilidade", "Charm Person": "enfeitiçar pessoa", "Hold Person": "imobilizar pessoa",
    "Minor Illusion": "ilusão menor", "Mage Hand": "mãos mágicas", "Prestidigitation": "prestidigitação",
    "Fire Bolt": "raio de fogo", "Sacred Flame": "chama sagrada", "Guidance": "orientação", "Light": "luz",
    "Goodberry": "bom fruto", "Entangle": "constrição", "Faerie Fire": "fogo das fadas",
    "Find Familiar": "convocar familiar", "Burning Hands": "mãos flamejantes", "Thunderwave": "onda trovejante",
    "Counterspell": "contramágica", "Dispel Magic": "dissipar magia", "Revivify": "revivificar",
    "Dagger": "adaga", "Shortsword": "espada curta", "Longsword": "espada longa", "Greatsword": "espada grande",
    "Shortbow": "arco curto", "Longbow": "arco longo", "Rapier": "rapieira", "Quarterstaff": "bordão",
    "Crossbow, light": "besta leve", "Crossbow, heavy": "besta pesada", "Handaxe": "machadinha",
    "Battleaxe": "machado de batalha", "Javelin": "azagaia", "Leather Armor": "armadura de couro",
    "Chain Mail": "cota de malha", "Scale Mail": "brunea", "Rope, hempen": "corda",
}


class Regras:
    """Junta as páginas do Notion (português) com o SRD (inglês)."""

    def __init__(self, arquivo_srd: Path, arquivo_notion: Path | None = None):
        notion = {"entradas": [], "apelidos": {}}
        if arquivo_notion and Path(arquivo_notion).exists():
            notion = json.loads(Path(arquivo_notion).read_text("utf-8"))
        self.entradas = notion["entradas"] + json.loads(Path(arquivo_srd).read_text("utf-8"))
        pt = {normalizar(k): v for k, v in notion["apelidos"].items()}
        for k, v in PT.items():
            antes = pt.get(normalizar(k))
            pt[normalizar(k)] = f"{v}, {antes}" if antes else v
        for e in self.entradas:
            base = e["nome"].split(" (")[0]  # sem "(1/2)", "(1 type)" etc.
            titulos = [e["nome"], base]
            if e.get("origem") == "notion":
                e["pt"] = ""
                titulos += [t for g in re.findall(r"\(([^)]*)\)", e["nome"]) for t in g.split(",")]
                apelidos = e["chaves"]
            else:
                e["pt"] = pt.get(normalizar(e["nome"])) or pt.get(normalizar(base), "")
                apelidos = e["pt"].split(",")
            e["_titulos"] = [n for n in map(normalizar, titulos) if n]
            e["_apelidos"] = [n for n in map(normalizar, apelidos) if n]
            e["_texto"] = normalizar(e["texto"])

    @staticmethod
    def rotulo(e: dict) -> str:
        pt = f" · {e['pt'].split(',')[0]}" if e["pt"] else ""
        sufixo = f"{pt} [{e['tipo']}]"
        return e["nome"][:100 - len(sufixo)] + sufixo

    @staticmethod
    def _nota(e: dict, q: str, palavras: list[str]) -> int:
        do_notion = e.get("origem") == "notion"
        # em nota igual: condição primeiro, depois a página em português
        extra = 10 if e["tipo"] == "Condição" else 5 if do_notion else 0
        nomes = e["_titulos"] + e["_apelidos"]
        if q in e["_titulos"]:
            return (100 if do_notion else 104) + extra
        if q in e["_apelidos"]:
            if e["tipo"] == "Suplemento":  # cita muitos termos de passagem
                return 90 + extra
            return (95 if do_notion else 98) + extra
        if any(n.startswith(q) for n in nomes):
            return 75 + extra
        if any(f" {q}" in n for n in nomes):
            return 55 + extra
        if all(any(p in n for n in nomes) for p in palavras):
            return 35 + extra
        if len(q) > 3 and f" {q} " in f" {e['_texto']} ":
            return 10 + extra
        return 0

    def buscar(self, consulta: str, limite: int = 25) -> list[int]:
        """Índices das entradas, da mais para a menos parecida."""
        q = normalizar(consulta)
        if not q:
            return []
        palavras = [p for p in q.split() if len(p) > 2] or q.split()
        notas = ((self._nota(e, q, palavras), i) for i, e in enumerate(self.entradas))
        return [i for nota, i in sorted(notas, key=lambda x: (-x[0], x[1])) if nota][:limite]
