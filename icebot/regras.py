"""Busca nas regras (SRD 5.1, 2014). Os textos são em inglês; a busca aceita português."""
import json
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
    def __init__(self, arquivo: Path):
        self.entradas = json.loads(Path(arquivo).read_text("utf-8"))
        pt = {normalizar(k): v for k, v in PT.items()}
        for e in self.entradas:
            base = e["nome"].split(" (")[0]  # sem "(1/2)", "(1 type)" etc.
            e["pt"] = pt.get(normalizar(e["nome"])) or pt.get(normalizar(base), "")
            e["_nomes"] = [normalizar(n) for n in [e["nome"], base, *e["pt"].split(",")] if n.strip()]
            e["_texto"] = normalizar(e["texto"])

    @staticmethod
    def rotulo(e: dict) -> str:
        pt = f" · {e['pt'].split(',')[0]}" if e["pt"] else ""
        return f"{e['nome']}{pt} [{e['tipo']}]"[:100]

    def buscar(self, consulta: str, limite: int = 25) -> list[int]:
        """Índices das entradas, da mais para a menos parecida."""
        q = normalizar(consulta)
        if not q:
            return []
        palavras = [p for p in q.split() if len(p) > 2] or q.split()
        achados = []
        for i, e in enumerate(self.entradas):
            nomes = e["_nomes"]
            if q in nomes:
                nota = 100
            elif any(n.startswith(q) for n in nomes):
                nota = 80
            elif any(f" {q}" in n for n in nomes):
                nota = 60
            elif all(any(p in n for n in nomes) for p in palavras):
                nota = 40
            elif len(q) > 3 and f" {q} " in f" {e['_texto']} ":
                nota = 10
            else:
                continue
            achados.append((-nota, i))
        return [i for _, i in sorted(achados)[:limite]]
