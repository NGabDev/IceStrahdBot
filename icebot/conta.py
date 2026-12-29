"""De onde vem cada bônus da ficha, em partes: [(valor, nome)]. A soma é sempre o total; o que sobra vira "outros da ficha"."""
from .fichas import ATRIBUTOS, PERICIAS, com_sinal, inteiro

Partes = list[tuple[int, str]]


def _fechar(total: int, *partes: tuple[int, str]) -> Partes:
    vale = [(v, n) for v, n in partes if v]
    sobra = total - sum(v for v, _ in vale)
    return vale + [(sobra, "outros da ficha")] * bool(sobra)


def atributo(f, a: str) -> Partes:
    return _fechar(f.teste_atributo(a), (f.mod(a), f"de {ATRIBUTOS[a]}"), (f.teste_atributo(a) - f.mod(a), "de metade da proficiência"))


def pericia(f, k: str) -> Partes:
    p, a = f.c["skills"].get(k) or {}, PERICIAS[k][1]
    prof = (2 * f.proficiencia, "de proficiência em dobro") if p.get("expertise") else (f.proficiencia, "de proficiência") if p.get("proficiency") else (
        f.teste_atributo(a) - f.mod(a), "de metade da proficiência")
    return _fechar(f.pericia(k), (f.mod(a), f"de {ATRIBUTOS[a]}"), prof, (inteiro(p.get("bonus")), "anotado na ficha"))


def salvaguarda(f, a: str) -> Partes:
    return _fechar(f.salvaguarda(a), (f.mod(a), f"de {ATRIBUTOS[a]}"), (f.salvaguarda(a) - f.mod(a), "de proficiência"))


def arma(f, a: dict) -> Partes:
    forca, destreza = f.mod("strength"), f.mod("dexterity")
    qual = "dexterity" if a.get("isRanged") or a.get("isFinesse") and destreza >= forca else "strength"
    return _fechar(f.ataque(a)[0], (f.mod(qual), f"de {ATRIBUTOS[qual]}"), (f.proficiencia * bool(a.get("isProficient")), "de proficiência"),
                   (inteiro(a.get("magicBonus")), "da arma mágica"), (2 * bool(a.get("isRanged") and f.tem_estilo("Archery")), "do estilo Arquearia"))


def magia(f) -> Partes:
    qual = (f.c.get("magic") or {}).get("spellcastingAbility")
    return _fechar(f.conjuracao[0], (f.mod(qual), f"de {ATRIBUTOS[qual]}"), (f.proficiencia, "de proficiência")) if f.conjuracao else []


def dizer(partes: Partes, de: str = "") -> str:
    """Uma linha pequena, só para quem rolou."""
    if not partes:
        return ""
    ditas = [f"{com_sinal(v)} {n}" for v, n in partes]
    return f"\n-# O {com_sinal(sum(v for v, _ in partes))}{de} é {' e '.join([', '.join(ditas[:-1])] * (len(ditas) > 1) + ditas[-1:])}."
