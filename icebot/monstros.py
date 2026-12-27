"""Monstros do SRD 5.1. Fica fora da busca de regras de propósito: só o Mestre consulta."""
import difflib
import json
import re
from pathlib import Path

from icebot.fichas import normalizar


class Monstros:
    def __init__(self, caminho: Path):
        self.todos: list[dict] = json.loads(caminho.read_text("utf-8"))
        self._chaves = [(normalizar(m["nome"]), normalizar(m["en"])) for m in self.todos]
        # "vampiro" quer dizer o Vampiro, não a Cria de Vampiro; das formas dele, primeiro a que luta
        self._bases = [tuple(normalizar(m[k].split(",")[0]) if "," in m[k] else "" for k in ("nome", "en")) for m in self.todos]
        self._principal = [m["nome"].endswith(("forma de vampiro", "forma híbrida")) for m in self.todos]
        self._tipos = [normalizar(m["tipo"]) for m in self.todos]

    def buscar(self, texto: str, limite: int = 5) -> list[dict]:
        """Por nome (português ou inglês), com erro de digitação, e por 'nd 1/4' e tipo."""
        texto = texto.strip()
        nd = re.search(r"\bnd\s*(\d+(?:/\d+)?)", texto, re.I)
        alvo = normalizar(texto.replace(nd[0], " ") if nd else texto)
        notas = []
        for i, (m, chaves) in enumerate(zip(self.todos, self._chaves)):
            if nd and m["nd"] != nd[1]:
                continue
            nota = max(self._nota(alvo, c) for c in chaves)
            if alvo and alvo in self._bases[i]:
                nota = 0.96 if self._principal[i] else 0.95
            if self._tipos[i] == alvo:
                nota = max(nota, 0.7)
            if not alvo or nota >= 0.7:
                notas.append((-nota, len(chaves[0]), i))
        if not notas and len(alvo) > 3:  # só procura erro de digitação quando nada bateu: é a parte lenta
            for i, chaves in enumerate(self._chaves):
                if not nd or self.todos[i]["nd"] == nd[1]:
                    nota = max(difflib.SequenceMatcher(None, alvo, c).ratio() for c in chaves)
                    if nota >= 0.8:
                        notas.append((-nota, len(chaves[0]), i))
        return [self.todos[i] for *_, i in sorted(notas)[:limite]]

    @staticmethod
    def _nota(alvo: str, chave: str) -> float:
        if alvo == chave:
            return 1
        if f" {chave}".find(f" {alvo}") >= 0:
            return 0.9
        if set(alvo.split()) <= set(chave.split()):
            return 0.85
        return 0


def partes(texto: str, limite: int = 3900) -> list[str]:
    """Divide em pedaços que cabem no Discord, sem cortar uma linha ao meio (só se ela sozinha passar do limite)."""
    saida = [""]
    for linha in texto.split("\n"):
        while len(linha) > limite:
            corte = linha.rfind(" ", 0, limite)
            saida.append(linha[:corte])
            linha = linha[corte + 1:]
        if len(saida[-1]) + len(linha) + 1 > limite:
            saida.append("")
        saida[-1] += linha + "\n"
    return [s.strip("\n") for s in saida if s.strip()]
