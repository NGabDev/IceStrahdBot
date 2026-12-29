"""O que cada condição marcada na ficha muda nas rolagens de quem a tem (Livro do Jogador, Apêndice A, PDF 291 a 293)."""
from dataclasses import dataclass, field

CONDICOES = {
    "blinded": "cego", "charmed": "enfeitiçado", "deafened": "surdo", "frightened": "amedrontado", "grappled": "agarrado",
    "incapacitated": "incapacitado", "invisible": "invisível", "paralyzed": "paralisado", "petrified": "petrificado",
    "poisoned": "envenenado", "prone": "caído", "restrained": "impedido", "stunned": "atordoado", "unconscious": "inconsciente",
}
_ATAQUE_PIOR = {"blinded", "poisoned", "prone", "restrained"}
_NAO_AGE = {"incapacitated", "paralyzed", "petrified", "stunned", "unconscious"}
_FALHA_CORPO = _NAO_AGE - {"incapacitated"}  # falha sozinho em Força e Destreza


@dataclass
class Situacao:
    vantagens: list[str] = field(default_factory=list)
    desvantagens: list[str] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)


def ler(bruto) -> list[str]:
    """Aceita "Poisoned", {"name": "Poisoned"} ou {"poisoned": true}. O que não conhece, ignora."""
    achadas = set()
    if isinstance(bruto, dict):
        bruto = [k for k, v in bruto.items() if v]
    for c in bruto if isinstance(bruto, list) else []:
        valores = [c.get(k) for k in ("name", "condition", "id", "key")] if isinstance(c, dict) else [c]
        achadas |= {v.strip().lower() for v in valores if isinstance(v, str)} & CONDICOES.keys()
    return sorted(achadas)


def situacao(ficha, acao: str, atributo: str = "") -> Situacao:
    """acao: "teste" (de atributo, perícia, iniciativa), "ataque" ou "salvaguarda"."""
    tem, s = set(ficha.condicoes), Situacao()
    if "unconscious" in tem:
        tem.add("prone")  # quem fica inconsciente cai
    if ficha.exaustao >= (1 if acao == "teste" else 3):
        s.desvantagens.append("exaustão")
    ruins = {"teste": {"poisoned"}, "ataque": _ATAQUE_PIOR}.get(acao, {"restrained"} if atributo == "dexterity" else set())
    s.desvantagens += [CONDICOES[c] for c in sorted(tem & ruins)]
    if acao == "ataque" and "invisible" in tem:
        s.vantagens.append(CONDICOES["invisible"])
    if acao != "salvaguarda":
        if "frightened" in tem:
            s.avisos.append("amedrontado: se você vê a fonte do medo, role com desvantagem")
        if acao == "ataque" and tem & _NAO_AGE:
            s.avisos.append(f"{CONDICOES[min(tem & _NAO_AGE)]}: você não pode agir")
    if acao == "teste" and "blinded" in tem:
        s.avisos.append("cego: falha automaticamente em teste que dependa da visão")
    if atributo in ("strength", "dexterity") and acao == "salvaguarda" and tem & _FALHA_CORPO:
        s.avisos.append(f"{CONDICOES[min(tem & _FALHA_CORPO)]}: falha automaticamente nesta salvaguarda")
    return s


_CONTRA_MELHOR = {"blinded", "paralyzed", "petrified", "restrained", "stunned", "unconscious"}


def no_alvo(condicoes, perto: bool) -> Situacao:
    """O mesmo que contra(), já separado para a conta. perto: golpe que só alcança 5 pés (1,5 m)."""
    s = Situacao([f"alvo {CONDICOES[c]}" for c in sorted(_CONTRA_MELHOR & set(condicoes))], ["alvo invisível"] if "invisible" in condicoes else [])
    if "prone" in condicoes and perto:
        s.vantagens.append("alvo caído")
    elif "prone" in condicoes:
        s.avisos.append("está caído, e a vantagem depende da distância: não apliquei")
    return s


def contra(condicoes) -> str:
    """O que as condições do alvo mudam para quem o ataca. (PDF 291 a 293)"""
    tem, partes = set(condicoes), []
    if bons := sorted(CONDICOES[c] for c in tem & _CONTRA_MELHOR):
        partes.append(f"{', '.join(bons)}: ataque com vantagem")
    if "prone" in tem:
        partes.append(f"{CONDICOES['prone']}: vantagem a até 5 pés (1,5 m); de mais longe, desvantagem")
    if "invisible" in tem:
        partes.append(f"{CONDICOES['invisible']}: ataque com desvantagem")
    return "; ".join(partes)
