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


_CONTA = {"um": 1, "dois": 2, "duas": 2, "três": 3, "quatro": 4, "cinco": 5, "seis": 6, "sete": 7}
_N = "|".join(_CONTA)


def multiplos(texto: str) -> str:
    """O que a ficha diz em Ataques Múltiplos (Multiattack)."""
    m = re.search(r"^(?:[-•] )?\*\*Ataques Múltiplos[^*]*\*\*:?\s*(.+)$", texto, re.M)
    return m[1].strip() if m else ""


def quantos_ataques(texto: str) -> int:
    """Quantos ataques cabem no turno. Quando a frase não dá um número certo é 1, e o Mestre decide pela frase."""
    frase = multiplos(texto).lower()
    if m := re.search(rf"\b({_N}) ataques\b([^.]*)", frase):
        a_mais = re.search(rf" e (?:faz )?({_N})(?: ataques?)? de ", m[2]) if re.match(r" (?:de|com) ", m[2]) else None  # "três de garra e um de mordida"
        return _CONTA[m[1]] + (_CONTA[a_mais[1]] if a_mais else 0)
    m = re.search(rf"\b({_N}) vezes\b", frase)
    return _CONTA[m[1]] if m else 1


def golpes(texto: str) -> list[dict]:
    """Os ataques da ficha: {nome, acerto, danos: [[dados, tipo]], outros: [{danos, quando}], efeito, texto (a frase inteira), perto (só alcança 5 pés)}."""
    achados = []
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
        achados.append({"nome": m[1].rstrip(":"), "acerto": int(m[3]), "danos": opcoes[0]["danos"] if opcoes else [], "outros": opcoes[1:], "efeito": efeito.strip(), "texto": f"{m[2]}{m[3]} para acertar{m[4]}",
                        "perto": "corpo a corpo" in m[2] and "à distância" not in m[2] and "alcance 5 pés" in m[4]})
    return achados


def media(dados: str, critico: bool = False) -> int:
    """O dano médio da ficha, sem rolar: "2d4+2" é 7. No crítico, a média do dobro de dados. Regras Básicas de 2014: o Mestre escolhe rolar ou usar a média."""
    m = re.fullmatch(r"(?:(\d+)d(\d+))?([+-]?\d+)?", dados)
    return max(0, int(m[1] or 0) * (1 + critico) * (int(m[2] or 0) + 1) // 2 + int(m[3] or 0))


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


# --- teste de resistência: o que o monstro soma, e as ações dele que pedem um
_SIGLAS = {"strength": "FOR", "dexterity": "DES", "constitution": "CON", "intelligence": "INT", "wisdom": "SAB", "charisma": "CAR"}
_ATRIBUTO = {"força": "strength", "destreza": "dexterity", "constituição": "constitution", "inteligência": "intelligence", "sabedoria": "wisdom", "carisma": "charisma"}
_TESTE = re.compile(rf"teste de resistência de ({'|'.join(_ATRIBUTO)}) CD (\d+)", re.I)
_ACAO = re.compile(r"^(?:[-•] )?\*\*(.+?)(?: \(([^)]*)\))?:?\*\*:?\s")
_FICA = {"amedrontad": "frightened", "atordoad": "stunned", "ceg": "blinded", "enfeitiçad": "charmed", "envenenad": "poisoned", "impedid": "restrained",
         "inconsciente": "unconscious", "paralisad": "paralyzed", "petrificad": "petrified", "surd": "deafened"}


def bonus_de(texto: str, atributo: str, tipo: str) -> int | None:
    """tipo: "salvaguarda" ou "teste". None: a ficha não traz os atributos."""
    sigla = _SIGLAS[atributo]
    m = tipo == "salvaguarda" and re.search(rf"\b{sigla} ([+-]\d+)", campo(texto, "Testes de resistência"))
    m = m or re.search(rf"\b{sigla} \d+ \(([+-]\d+)\)", texto)
    return int(m[1]) if m else None


def condicao_em(efeito: str) -> str:
    """A condição que o efeito põe em quem falha: "fica amedrontada por 1 minuto" é "frightened"."""
    if "falhar por" in efeito:
        return ""  # muda conforme o resultado: quem escolhe é o Mestre
    if m := re.search(rf"\bfica (?:magicamente )?({'|'.join(_FICA)})", efeito, re.I):
        return _FICA[m[1].lower()]
    return "prone" if re.search(r"\bcai$|\bcai(?=[,;]| e )", efeito.strip(" .")) else ""


def acoes_com_teste(texto: str) -> list[dict]:
    """Sopro, olhar, presença: o que não rola ataque e faz o alvo testar. {"nome", "quando", "atributo", "cd", "danos", "metade", "efeito", "condicao", "texto"}"""
    achadas = []
    for linha in texto.split("\n"):
        titulo = _ACAO.match(linha)
        if not titulo or "para acertar" in linha:
            continue
        testes = list(_TESTE.finditer(linha))
        for i, m in enumerate(testes):
            antes = linha[testes[i - 1].end() if i else titulo.end():m.start()]
            resto = linha[m.end():testes[i + 1].start() if i + 1 < len(testes) else None]
            sopro = re.findall(r"(Sopro [^:*.;,]{2,30}):", antes)
            danos, metade, efeito = [], False, ""
            if a := re.match(r"[^.;:]*: sofre (.+?) se falhar(, ou metade se passar)?", resto):
                danos, metade = [[d or n, t] for d, n, t in _DANO.findall(a[1])], bool(a[2])
            elif a := re.search(r"\bse falhar por .+", resto, re.I):
                efeito = a[0]
            elif a := re.search(r"\bse falhar, (.+?)(; se passar, sofre metade.*?)?(?:\.(?=\s|\*|$)|$)", resto, re.I):
                efeito, metade = a[1].strip(), bool(a[2])
                if d := re.match(rf"sofre ({_DANO.pattern})(?: e\b)?", efeito):
                    danos, efeito = [[d[2] or d[3], d[4]]], efeito[d.end():].strip(" ,")
            if not danos and not efeito:
                continue  # não há o que aplicar: fica só no texto da ficha
            achadas.append({"nome": sopro[-1] if sopro else titulo[1], "quando": titulo[2] or "", "atributo": _ATRIBUTO[m[1].lower()], "cd": int(m[2]),
                            "danos": danos, "metade": metade, "efeito": efeito, "condicao": condicao_em(efeito), "texto": linha[titulo.end():].strip()})
    return achadas
