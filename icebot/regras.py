"""Busca nas regras de 2014, tudo em português: Notion, banco conferido e tradução do SRD 5.1."""
import difflib
import json
import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

from .fichas import normalizar
from .sinonimos import CAMPANHA, FRASES_CAMPANHA, JEITOS, MAGIAS_PT, VAZIAS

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
    "Danger Sense": "sentido de perigo", "Favored Enemy": "inimigo favorito",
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
    "Goodberry": "bom fruto", "Entangle": "emaranhar, constrição", "Faerie Fire": "fogo das fadas",
    "Find Familiar": "convocar familiar", "Burning Hands": "mãos flamejantes", "Thunderwave": "onda trovejante",
    "Counterspell": "contramágica", "Dispel Magic": "dissipar magia", "Revivify": "revivificar",
    "Dagger": "adaga", "Shortsword": "espada curta", "Longsword": "espada longa", "Greatsword": "espada grande",
    "Shortbow": "arco curto", "Longbow": "arco longo", "Rapier": "rapieira", "Quarterstaff": "bordão",
    "Crossbow, light": "besta leve", "Crossbow, heavy": "besta pesada", "Handaxe": "machadinha",
    "Battleaxe": "machado de batalha", "Javelin": "azagaia", "Leather Armor": "armadura de couro",
    "Chain Mail": "cota de malha", "Scale Mail": "brunea", "Rope, hempen": "corda",
}

# A primeira página dos assuntos que o /regra mostra antes de alguém digitar. Já vem achada: logo depois de acordar, buscar os dez
# levava 0,27 s com o jogador esperando. É pelo nome, e não pelo número, para nunca abrir a página errada se a base mudar.
PRIMEIRAS = {
    "ações em combate": "Ações em combate e ação improvisada (Actions in Combat)",
    "ataque de oportunidade": "Ataque de oportunidade (Opportunity Attack)",
    "vantagem e desvantagem": "Vantagem e desvantagem (Advantage and Disadvantage)",
    "agarrar": "Agarrar e disputas em combate (Grappling, Contests in Combat)",
    "esconder": "Esconder (Hide)",
    "teste de morte": "Testes de resistência contra a morte (Death Saving Throws)",
    "descanso curto": "Descanso curto (Short Rest)",
    "descanso longo": "Descanso longo (Long Rest)",
    "concentração": "Concentração (Concentration)",
    "cobertura": "Cobertura (Cover)",
}


@lru_cache(maxsize=20_000)  # a base tem umas 9 mil palavras diferentes, repetidas mais de 150 mil vezes
def raiz(p: str) -> str:
    """Forma simples para igualar plural e gênero: poções/poção, envenenados/envenenado."""
    if len(p) < 4:
        return p
    for fim, troca in (("oes", "ao"), ("aes", "ao"), ("ais", "al"), ("eis", "el"), ("res", "r"), ("ns", "m"), ("s", "")):
        if p.endswith(fim) and not p.endswith("ss"):
            p = p[:-len(fim)] + troca
            break
    return p[:-1] if len(p) > 3 and p[-1] in "aoe" and not p.endswith("ao") else p


# acertos de exibição nas páginas do Notion; o original fica como está
ACERTOS = [
    (re.compile(r"\(\*\*VERIFICAR\*\* [^)]*\)"), "(confirme com o Mestre)"),
    (re.compile(r",? \*\*liberad[oa]s\*\* pelo Mestre em [\d/]+\.| \*\*Liberados\*\* pelo Mestre em [\d/]+\."), " Liberado na mesa."),
    (re.compile(r"Decisão da mesa, [\d/]+\."), "Decisão da mesa."),
    (re.compile(r"cap\. 8PDF 187"), "PDF 187"),
    (re.compile(r", como mostra a tabela de armas do cap\. 5\."), "."),
    (re.compile(r"Se cinco criaturas Grandes cercam"), "Se quatro criaturas Grandes cercam"),
    (re.compile(r"\bVRGR\b"), "suplemento"),
    (re.compile(r"^- \*\*([^*\n]+)\* \(", re.M), r"- **\1 ("),
]


def _ler(arquivo, vazio):
    return json.loads(Path(arquivo).read_text("utf-8")) if arquivo and Path(arquivo).exists() else vazio


def limpo(texto: str) -> str:
    """O texto como se mostra: sem os nomes de coluna das tabelas de onde ele veio. A página do livro já está no pé."""
    texto = re.sub(r"(?<=:\*\* )PDF: [\d–, -]+; ", "", texto.replace("Em uma linha: ", ""))
    return re.sub(r"; PDF: [\d–, -]+(?=;|\.?$)", "", texto, flags=re.M)


class Regras:
    """Junta as páginas do Notion, do banco e da tradução do SRD, nessa ordem de preferência."""

    def __init__(self, arquivo_notion: Path, arquivo_banco: Path, arquivo_srd: Path):
        notion = _ler(arquivo_notion, {"entradas": [], "apelidos": {}})
        srd = _ler(arquivo_srd, {"entradas": [], "cobertas": {}})
        self.entradas = notion["entradas"] + _ler(arquivo_banco, []) + srd["entradas"]
        pt = {normalizar(k): v for k, v in notion["apelidos"].items()}
        for k, v in PT.items():
            antes = pt.get(normalizar(k))
            pt[normalizar(k)] = f"{v}, {antes}" if antes else v
        for k, v in MAGIAS_PT.items():
            pt[normalizar(k)] = ", ".join(filter(None, (v, pt.get(normalizar(k)))))
        jeitos = {normalizar(k): [normalizar(x) for x in v.split(",")] for k, v in JEITOS.items()}
        for e in self.entradas:
            for velho, novo in ACERTOS if e["origem"] == "notion" else ():
                e["texto"], e["nome"] = velho.sub(novo, e["texto"]), velho.sub(novo, e["nome"])
            base = e["nome"].split(" (")[0]
            if e["origem"] == "srd":  # o inglês vem inteiro: "Crossbow, light" não pode virar "light"
                ingles = [e["nome"][len(base) + 2:-1]]
            else:
                ingles = [t for g in re.findall(r"\(([^)]*)\)", e["nome"]) for t in g.split(",")]
            titulos = [e["nome"], base, *ingles, base.removeprefix("Propriedade ").removeprefix("Escola de ")]
            apelidos = list(e["chaves"]) + srd["cobertas"].get(e["nome"], [])
            if e["origem"] != "notion":  # herda os nomes em português já usados na mesa
                apelidos += [a for t in ingles for a in pt.get(normalizar(t), "").split(",")]
            e["_titulos"] = [n for n in map(normalizar, titulos) if n]
            e["_apelidos"] = [n for n in map(normalizar, apelidos) if n]
            e["_texto"] = normalizar(e["texto"])
            e["_jeitos"] = [j for t in e["_titulos"] for j in jeitos.get(t, [])]
        frase = lambda t: " ".join(map(raiz, t.split()))  # noqa: E731
        vistas = Counter()
        for e in self.entradas:
            grupos = (e["_titulos"], e["_jeitos"], e["_apelidos"])
            e["_exato"] = grupos
            e["_raiz"] = tuple([frase(t) for t in g] for g in grupos)
            for campo in ("_exato", "_raiz"):  # todos os nomes num texto só, para descartar a página de uma vez
                e[f"{campo}_junto"] = "\n".join(t for g in e[campo] for t in g)
            titulo, jeito, apelido = ({p for t in g for p in t.split()} for g in e["_raiz"])
            e["_palavras"] = (titulo | jeito, apelido, {raiz(p) for p in e["_texto"].split()})
            vistas.update(titulo | jeito | apelido)
        self._peso = {p: 1 + math.log(len(self.entradas) / n) for p, n in vistas.items()}
        self._vocabulario = [p for p in vistas if len(p) > 3]
        numeros = {e["nome"]: i for i, e in reversed(list(enumerate(self.entradas)))}
        self._primeiras = {normalizar(a): numeros[nome] for a, nome in PRIMEIRAS.items() if nome in numeros}
        # a mesma busca se repete a cada letra digitada e entre jogadores
        self._guardadas = lru_cache(maxsize=2000)(self._buscar)

    @staticmethod
    def rotulo(e: dict) -> str:
        sufixo = f" [{e['tipo']}]"
        return e["nome"][:100 - len(sufixo)] + sufixo

    @staticmethod
    def _nota(e: dict, q: str, campo: str) -> int:
        if q not in e[f"{campo}_junto"]:  # toda nota abaixo exige a consulta dentro de algum nome
            return 0
        preferida = e["origem"] != "srd"
        # em nota igual: condição primeiro, depois a página conferida
        extra = 10 if e["tipo"] == "Condição" else 5 if preferida and e["tipo"] != "Errata" else 0
        titulos, jeitos, apelidos = e[campo]
        if q in titulos:
            return (110 if preferida else 104) + extra
        if q in jeitos:
            return 114
        if q in apelidos:
            if e["tipo"] in ("Suplemento", "Errata") and not (campo == "_exato" and any(t.startswith(q + " ") for t in titulos)):  # cita de passagem
                return 70 + extra
            if any(f" {q} " in f" {t} " for t in titulos):
                extra += 3
            return (95 if preferida else 94) + extra + (e["origem"] == "banco")
        nomes = titulos + jeitos + apelidos
        if any(t.startswith(q + " ") for t in titulos):
            return 85 + extra
        if any(n.startswith(q) for n in nomes):
            return 75 + extra
        if any(f" {q}" in n for n in nomes):
            return 55 + extra
        return 0

    def _parcial(self, e: dict, palavras: list[str]) -> float:
        """Quanto do assunto da pergunta aparece na página, dando mais peso às palavras raras."""
        titulo, nomes, texto = e["_palavras"]
        soma = total = 0.0
        for p in palavras:
            peso = self._peso.get(p, 1.0)
            total += peso
            soma += peso * (1 if p in titulo else 0.8 if p in nomes else 0.2 if p in texto else 0)
        return soma / total if total else 0

    def _corrigir(self, p: str) -> str:
        """Troca uma palavra desconhecida pela mais parecida do vocabulário (erro de digitação)."""
        if p in self._peso or len(p) < 4 or p.isdecimal():
            return p
        # palavra curta com letras trocadas ("simte", "qeuda"): mesmas letras em outra ordem
        if trocada := next((v for v in self._vocabulario if len(v) == len(p) and v[0] == p[0] and sorted(v) == sorted(p)), None):
            return trocada
        return next(iter(difflib.get_close_matches(p, self._vocabulario, 1, 0.78 if len(p) > 5 else 0.74)), p)

    def buscar(self, consulta: str, limite: int = 25) -> list[int]:
        """Índices das entradas, da mais para a menos parecida. Aceita frase, plural e erro leve de digitação."""
        q = normalizar(consulta[:200])
        if limite == 1 and q in self._primeiras:
            return [self._primeiras[q]]
        return list(self._guardadas(q)[:limite])

    def _buscar(self, q: str) -> list[int]:
        if not q or CAMPANHA & set(q.split()) or any(f in q for f in FRASES_CAMPANHA):
            return []
        cheias = [p for p in q.split() if p not in VAZIAS]
        assunto = [self._corrigir(raiz(p)) for p in cheias]
        tentativas = [(q, "_exato", 0), (" ".join(map(raiz, q.split())), "_raiz", 2)]
        if cheias:
            tentativas += [(" ".join(cheias), "_exato", 3), (" ".join(assunto), "_raiz", 5)]
        notas = []
        for i, e in enumerate(self.entradas):
            nota = max(self._nota(e, t, campo) - perda if t and self._nota(e, t, campo) else 0 for t, campo, perda in tentativas)
            if nota < 75 and assunto and (parte := self._parcial(e, assunto)) >= 0.3:
                nota = max(nota, 20 + 50 * parte + (3 if e["origem"] != "srd" else 0) - (15 if e["tipo"] == "Errata" else 0))
            if nota < 75:  # a pergunta cita a página pelo nome: "detectar magia atravessa parede"
                citados = [t for g in e["_raiz"][:2] for t in g if len(t) > 3 and f" {t} " in f" {tentativas[1][0]} "]
                if citados:
                    nota += 15 if any(" " in t for t in citados) else 5
            if not nota and len(q) > 3 and f" {q} " in f" {e['_texto']} ":
                nota = 10
            # característica de classe fora da mesa cede lugar às páginas conferidas e à visão geral da classe
            if nota > 15 and e["origem"] == "srd" and e["tipo"] not in ("Magia", "Equipamento", "Regra"):
                nota -= 8 if nota >= 75 else 15
            if nota:
                notas.append((nota, i))
        return [i for _, i in sorted(notas, key=lambda x: (-x[0], x[1]))][:25]
