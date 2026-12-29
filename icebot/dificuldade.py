"""O quanto um combate é perigoso, pela conta de XP das regras de 2014. Só avisa: quem decide é o Mestre.

Fonte: D&D Basic Rules (2014), capítulo Building Combat Encounters, grátis na página oficial:
- https://www.dndbeyond.com/sources/dnd/basic-rules-2014/building-combat-encounters
- https://media.wizards.com/2018/dnd/downloads/DnD_BasicRules_2018.pdf (versão 1.0, páginas 165 e 166)
- https://media.wizards.com/2016/downloads/DND/DMBasicRulesV05.pdf (versão 0.5, páginas 56 e 57)
As três dizem os mesmos números. As regras de 2024 fazem outra conta: não misturar.
"""
import re

NIVEIS = ("fácil", "médio", "difícil", "mortal")
MAIS_LEVE = "mais leve que fácil"  # a regra não dá nome ao que fica abaixo de fácil
QUER_DIZER = {MAIS_LEVE: "quase sem risco", "fácil": "gasta pouco, e a vitória é quase certa", "médio": "um ou dois sustos, sem mortes esperadas",
              "difícil": "alguém pode cair, e há chance de morte", "mortal": "alguém pode morrer, e o grupo pode perder"}
# XP por personagem de cada nível: fácil, médio, difícil, mortal
LIMIARES = {
    1: (25, 50, 75, 100), 2: (50, 100, 150, 200), 3: (75, 150, 225, 400), 4: (125, 250, 375, 500), 5: (250, 500, 750, 1100),
    6: (300, 600, 900, 1400), 7: (350, 750, 1100, 1700), 8: (450, 900, 1400, 2100), 9: (550, 1100, 1600, 2400), 10: (600, 1200, 1900, 2800),
    11: (800, 1600, 2400, 3600), 12: (1000, 2000, 3000, 4500), 13: (1100, 2200, 3400, 5100), 14: (1250, 2500, 3800, 5700), 15: (1400, 2800, 4300, 6400),
    16: (1600, 3200, 4800, 7200), 17: (2000, 3900, 5900, 8800), 18: (2100, 4200, 6300, 9500), 19: (2400, 4900, 7300, 10900), 20: (2800, 5700, 8500, 12700),
}
DEGRAUS = (0.5, 1, 1.5, 2, 2.5, 3, 4, 5)  # as pontas só valem para grupo grande contra um monstro (0,5) e grupo pequeno contra quinze (5)


def multiplicador(monstros: int, personagens: int) -> float:
    degrau = 1 + sum(monstros >= n for n in (2, 3, 7, 11, 15))
    return DEGRAUS[degrau - (personagens >= 6) + (personagens < 3)]


def xp_de(texto: str) -> int | None:
    """O XP escrito na ficha, ao lado do ND. None: a ficha não diz."""
    m = re.search(r"\*\*ND:\*\*[^\n]*?(\d[\d.,]*) *XP\b", texto)
    return int(re.sub(r"\D", "", m[1])) if m else None


def _n(v: float) -> str:
    return f"{v:,.1f}".removesuffix(".0").translate(str.maketrans(",.", ".,"))


def avaliar(niveis: list[int], monstros: list[tuple[str, int, int | None]]) -> dict | None:
    """niveis dos personagens; monstros é [(nome, quantos de pé, XP de cada um)]. None: falta alguém de um dos lados."""
    monstros = [m for m in monstros if m[1]]
    if not niveis or not monstros:
        return None
    contam, faltam = [m for m in monstros if m[2] is not None], [nome for nome, _, xp in monstros if xp is None]
    quantos, soma = sum(n for _, n, _ in contam), sum(n * xp for _, n, xp in contam)
    vezes = multiplicador(quantos, len(niveis))
    vale, limiares = soma * vezes, [sum(LIMIARES[min(n, 20)][i] for n in niveis) for i in range(4)]
    nivel = next((nome for nome, x in reversed(list(zip(NIVEIS, limiares))) if vale >= x), MAIS_LEVE)
    dito = QUER_DIZER[nivel]
    if faltam:  # quem falta só pode piorar a luta
        nivel, dito = ("sem conta", "") if nivel == MAIS_LEVE else (f"pelo menos {nivel}", dito)
    conta = [f"**{nome}:** " + (f"{n} × {_n(xp)} XP" if n > 1 else f"{_n(xp)} XP") for nome, n, xp in contam]
    conta += [f"**{nome}:** sem XP na ficha, ficou fora da conta" for nome in faltam]
    if contam:
        tamanho = "seis ou mais" if len(niveis) >= 6 else "um ou dois" if len(niveis) < 3 else "três a cinco"
        conta.append(f"**Soma:** {_n(soma)} XP. São {quantos} contra {len(niveis)} ({tamanho} personagens): × {_n(vezes)}. A luta vale **{_n(vale)} XP**.")
    conta.append("**Para este grupo:** " + ", ".join(f"{nome} a partir de {_n(x)}" for nome, x in zip(NIVEIS, limiares)) + ".")
    if len({xp for *_, xp in contam}) > 1:
        conta.append("Contei todos. Se alguns forem muito mais fracos que o resto, a regra deixa tirá-los do número de monstros.")
    conta.append("A conta não sabe de surpresa, terreno ou grupo já ferido, que mudam o perigo. Regras Básicas de 2014, capítulo 13.")
    return {"nivel": nivel, "dito": dito, "vale": vale, "limiares": limiares, "faltam": faltam, "conta": conta}
