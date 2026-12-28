"""Lê a ficha escrita de um monstro: ataques, defesas e condições. Tudo sai do texto, então o que o Mestre edita também vale."""
import re

from .condicoes import CONDICOES

TIPOS = ("corte", "perfuração", "concussão", "ácido", "elétrico", "energia", "fogo", "frio", "necrótico", "psíquico", "radiante", "trovão", "veneno")
ORIGENS = {"comum": "Arma comum", "prata": "Arma de prata", "adamante": "Arma de adamante", "magica": "Arma mágica", "magia": "Magia", "outro": "Queda ou outro"}
NOMES = CONDICOES | {"exhaustion": "exaustão"}

# Livro do Jogador, Apêndice A
EFEITOS = {
    "blinded": "Não enxerga e falha em todo teste que dependa da visão. Ataca com desvantagem, e quem o ataca tem vantagem. (PDF 291)",
    "charmed": "Não pode atacar quem o enfeitiçou, nem usar nele habilidade ou magia que faça mal. Quem o enfeitiçou tem vantagem em testes sociais com ele. (PDF 291)",
    "deafened": "Não ouve e falha em todo teste que dependa da audição. (PDF 291)",
    "frightened": "Enquanto vê a fonte do medo, tem desvantagem em ataques e testes de atributo. Não pode se aproximar dela por vontade própria. (PDF 291)",
    "grappled": "Deslocamento 0. Acaba se quem agarra ficar incapacitado ou se um efeito tirar o alvo do alcance dele. (PDF 291)",
    "incapacitated": "Não pode usar ações nem reações. (PDF 291)",
    "invisible": "Ninguém o vê sem magia ou sentido especial, mas barulho e rastros entregam onde está. Ataca com vantagem, e quem o ataca tem desvantagem. (PDF 292)",
    "paralyzed": "Não age, não se move e não fala. Falha em salvaguardas de Força e Destreza. Quem o ataca tem vantagem, e todo acerto a até 5 pés (1,5 m) é crítico. (PDF 292)",
    "petrified": "Virou pedra: não age, não se move, não fala nem percebe nada. Falha em salvaguardas de Força e Destreza, e quem o ataca tem vantagem. "
                 "Resiste a todo dano e é imune a veneno e doença. (PDF 292)",
    "poisoned": "Tem desvantagem em ataques e testes de atributo. (PDF 293)",
    "prone": "Só se move rastejando, até se levantar. Ataca com desvantagem. Quem o ataca a até 5 pés (1,5 m) tem vantagem; de mais longe, desvantagem. (PDF 293)",
    "restrained": "Deslocamento 0. Ataca com desvantagem, e quem o ataca tem vantagem. Tem desvantagem em salvaguardas de Destreza. (PDF 293)",
    "stunned": "Não age, não se move e mal consegue falar. Falha em salvaguardas de Força e Destreza, e quem o ataca tem vantagem. (PDF 293)",
    "unconscious": "Não age, não se move nem percebe nada. Solta o que segura e cai. Falha em salvaguardas de Força e Destreza. "
                   "Quem o ataca tem vantagem, e todo acerto a até 5 pés (1,5 m) é crítico. (PDF 293)",
    "exhaustion": "Os níveis se somam. 1: desvantagem em testes de atributo. 2: metade do deslocamento. 3: desvantagem em ataques e salvaguardas. "
                  "4: metade do PV máximo. 5: deslocamento 0. 6: morte. (PDF 292)",
}

_TIPO = "|".join(TIPOS)
_DANO = re.compile(rf"(?:\d+ \((\d+d\d+(?:\s*[+-]\s*\d+)?)\)|(\d+d\d+(?:\s*[+-]\s*\d+)?|\d+)) (?:de )?(?:dano )?(?:de )?({_TIPO})\b")
_GOLPE = re.compile(r"^(?:[-•] )?\*\*(.+?):?\*\*:?\s*(.*?)([+-]\d+) para acertar(.*)$")


_CONTA = {"dois": 2, "duas": 2, "três": 3, "quatro": 4, "cinco": 5, "seis": 6}
_N = "|".join(_CONTA)
_COISA = r"(?:(?:de|com) )?(?:(?:os|as|o|a) )?(?!(?:um|uma|dois|duas|três|quatro|cinco|seis)\b)([^.,;:()]+?)(?= ou | e | duas vezes| três vezes|[.,;:()]| \(|$)"


def multiplos(texto: str) -> str:
    """O que a ficha diz em Ataques Múltiplos (Multiattack)."""
    m = re.search(r"^(?:[-•] )?\*\*Ataques Múltiplos[^*]*\*\*:?\s*(.+)$", texto, re.M)
    return m[1].strip() if m else ""


def _mesmo(coisa: str, nome: str) -> bool:
    """"garras" é o ataque Garra, e "espada longa" é a Espada Longa Espectral."""
    a, b = ([p.rstrip("s") for p in re.sub(r"\(.*?\)", "", t).lower().replace("ões", "ão").split()] for t in (coisa, nome))
    n = min(len(a), len(b))
    return n > 0 and a[:n] == b[:n]


def _vezes(frase: str, nome: str, alcance: str) -> int:
    """Quantas vezes seguidas este ataque pode sair. Na dúvida é 1: a tela mostra a frase, e o Mestre decide."""
    achadas = [1]
    for m in re.finditer(rf"\b({_N})(?: ataques?)?(?: corpo a corpo| à distância)?,? (?=(?:de|com) ){_COISA}((?: ou {_COISA})*)", frase, re.I):
        if any(_mesmo(c, nome) for c in [m[2], *re.findall(rf" ou {_COISA}", m[3])]):
            achadas.append(_CONTA[m[1].lower()])
    for m in re.finditer(rf"\busa {_COISA}(?: \([^)]*\))? ({_N}) vezes", frase, re.I):
        if _mesmo(m[1], nome):
            achadas.append(_CONTA[m[2].lower()])
    so_um = any(_mesmo(c, nome) for c in re.findall(rf"\bum deles pode ser {_COISA}", frase))
    for m in re.finditer(rf"\b({_N})(?: (ataques))?( corpo a corpo| à distância)?(?: com arma)?(?=[.;]| ou |$)", frase, re.I):
        if (m[2] or m[3]) and (m[3] or "").strip() in alcance and not so_um:
            achadas.append(_CONTA[m[1].lower()])
    return max(achadas)


def golpes(texto: str) -> list[dict]:
    """Os ataques da ficha: {nome, acerto, danos: [[dados, tipo]], outros: [{danos, quando}], efeito, vezes}."""
    achados, frase_multipla = [], multiplos(texto)
    for linha in texto.replace("−", "-").split("\n"):
        m = _GOLPE.match(linha.strip())
        if not m or "Atributo:" in m[2]:  # conjuração traz bônus de ataque, mas não é um golpe
            continue
        frase, _, efeito = m[4].partition("Acerto:")[2].strip().partition(". ")
        # "7 de corte ou 8 de corte com duas mãos, mais 3 de fogo": o que vem depois da vírgula vale nos dois casos
        comum = re.search(r", mais (\d.*)$", frase) if re.search(r" ou \d", frase) else None
        de_todos = [[re.sub(r"\s", "", d[1] or d[2]), d[3]] for d in _DANO.finditer(comum[1])] if comum else []
        if de_todos:
            frase = frase[:comum.start()]
        opcoes = []
        for parte in re.split(r",? ou (?=\d)", frase):
            danos = [[re.sub(r"\s", "", d[1] or d[2]), d[3]] for d in _DANO.finditer(parte)]
            if danos:
                resto = _DANO.sub("", parte).replace(" mais ", " ").strip(" .,")
                opcoes.append({"danos": danos + de_todos, "quando": resto})
        if opcoes and opcoes[0]["quando"]:  # "à escolha de quem ataca", por exemplo
            efeito = f"{frase}. {efeito}".strip()
        if not opcoes:
            efeito = f"{frase}. {efeito}" if efeito else frase
        achados.append({"nome": m[1].rstrip(":"), "acerto": int(m[3]), "danos": opcoes[0]["danos"] if opcoes else [], "outros": opcoes[1:], "efeito": efeito.strip(),
                        "vezes": _vezes(frase_multipla, m[1].rstrip(":"), m[2])})
    return achados


def campo(texto: str, titulo: str) -> str:
    m = re.search(rf"^\*\*{titulo}:\*\*[ \t]*(.+)$", texto, re.M | re.I)
    return m[1].strip() if m else ""


def defesas(texto: str) -> dict[str, list[tuple]]:
    """Cada defesa é (tipos, quando vale, texto original)."""
    saida = {}
    for chave, titulo in (("imune", "Imune a"), ("resistente", "Resistente a"), ("vulneravel", "Vulnerável a")):
        saida[chave] = []
        for parte in filter(None, map(str.strip, campo(texto, titulo).split(";"))):
            tipos = {t for t in TIPOS if re.search(rf"\b{t}\b", parte, re.I)}
            if "dano de magias" in parte:
                tipos, quando = set(TIPOS), "magia"
            elif "empunhadas por" in parte:
                quando = "?"
            elif "não mágic" in parte:
                quando = "comum"
            else:
                quando = ""
            saida[chave].append((tipos, quando, parte))
    return saida


def _vale(defesa: tuple, tipo: str, origem: str) -> bool:
    tipos, quando, parte = defesa
    if tipo not in tipos or quando == "?":
        return False
    if quando == "comum":  # prata e adamante sem magia continuam sendo armas não mágicas
        return origem in ("comum", "prata", "adamante") and f"não sejam de {origem}" not in parte
    return not quando or origem == quando


def sofrer(texto: str, quanto: int, tipo: str, origem: str, condicoes=()) -> tuple[int, str]:
    """Quanto entra de verdade e por quê (PDF 198): resistência, metade; depois vulnerabilidade, dobro. Repetidas não se somam."""
    if tipo and tipo not in TIPOS or origem not in ORIGENS:
        raise ValueError("tipo ou origem desconhecida")
    d, notas = defesas(texto), []
    vale = {k: next((x for x in lista if _vale(x, tipo, origem)), None) for k, lista in d.items()}
    if vale["imune"]:
        return 0, f"imune a {vale['imune'][2]}"
    if "petrified" in condicoes or vale["resistente"]:
        quanto //= 2
        notas.append("metade: " + ("petrificado resiste a tudo" if "petrified" in condicoes else f"resistente a {vale['resistente'][2]}"))
    if vale["vulneravel"]:
        quanto *= 2
        notas.append(f"dobro: vulnerável a {vale['vulneravel'][2]}")
    for nome, lista in (("imune", d["imune"]), ("resistente", d["resistente"]), ("vulnerável", d["vulneravel"])):
        notas += [f"confira, não apliquei: {nome} a {p}" for t, quando, p in lista if quando == "?" and tipo in t]
    return quanto, "; ".join(notas)


def imune_a(texto: str, condicoes=()) -> set[str]:
    linha = campo(texto, "Imune às condições").lower()
    return {k for k, nome in NOMES.items() if re.search(rf"\b{nome}\b", linha)} | ({"poisoned"} if "petrified" in condicoes else set())
