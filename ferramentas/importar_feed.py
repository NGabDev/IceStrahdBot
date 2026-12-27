"""Põe no histórico as rolagens feitas no feed do Ice5e. Rodar de novo não repete nada.

Uso: python ferramentas/importar_feed.py ARQUIVO [ANO]
Cada linha: MM-DD HH:MM:SS|começo do nome do personagem|título|conta (ex.: d20 [6] +5 = 11)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import bot  # noqa: E402
from icebot import traducao  # noqa: E402
from icebot.fichas import ATRIBUTOS, normalizar  # noqa: E402

TROCAS = {k.upper(): v for k, v in ATRIBUTOS.items()} | {
    "CRÍTICO!": "20 natural", "Falha Crítica": "1 natural", "Magic Resistance": "Resistência à Magia",
    "Danger Sense": "Sentido de Perigo", "Eldritch Blast": "Raio Místico", "Produce Flame": "Criar Chamas",
    "Healing Word": "Palavra Curativa", "Cure Wounds": "Curar Ferimentos", "False Life": "Vitalidade Vazia",
    "Claws": "Garras"}


def traduzir(titulo: str) -> str:
    for en, pt in TROCAS.items():
        titulo = titulo.replace(en, pt)
    antes, de, item = titulo.partition(" de ")
    return antes + de + traducao.item(item) if de else titulo


def importar(linhas: list[str], ano: str) -> int:
    ja = {(e["quando"], e["ficha"], e["titulo"]) for e in bot.historico.ler(10**6, tipo="rolagem")}
    dono = {chave: usuario for usuario, chave in bot.arquivo.vinculos.items()}
    novas = 0
    for linha in reversed(linhas):  # o feed vem do mais novo para o mais velho
        if not linha.strip():
            continue
        quando, quem, titulo, conta = linha.strip().split("|")
        f = next(f for k, f in bot.arquivo.fichas.items() if k.startswith(normalizar(quem)))
        chave, quando = normalizar(f.nome), f"{ano}-{quando.replace(' ', 'T')}"
        titulo = f"🎲 {f.nome}: {traduzir(titulo)}"
        if (quando, chave, titulo) not in ja:
            bot.historico.registrar("rolagem", titulo, conta, usuario=dono.get(chave), ficha=chave, origem="ice5e",
                                    quando=quando)
            novas += 1
    return novas


if __name__ == "__main__":
    print(importar(Path(sys.argv[1]).read_text("utf-8").splitlines(), sys.argv[2] if len(sys.argv) > 2 else "2026"),
          "rolagens novas no histórico")
