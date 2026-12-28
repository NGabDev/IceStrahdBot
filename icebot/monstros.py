"""Monstros do SRD 5.1 e os que a mesa guardou. Fica fora da busca de regras de propósito: só o Mestre consulta."""
import difflib
import json
import re
from pathlib import Path

from icebot.fichas import normalizar


class Monstros:
    def __init__(self, caminho: Path, da_mesa: Path | None = None):
        self._srd: list[dict] = json.loads(caminho.read_text("utf-8"))
        self._da_mesa = None
        self._montar([], {})
        self.usar(da_mesa)

    def usar(self, da_mesa: Path | None) -> None:
        """Junta os monstros que a mesa guardou: {"monstros": [...], "apelidos": {"Nome": ["outro nome"]}}. Nome igual ao do SRD: vale o da mesa."""
        texto = da_mesa.read_text("utf-8") if da_mesa and da_mesa.exists() else None
        if texto == self._da_mesa:
            return
        self._da_mesa = texto
        try:
            dados = json.loads(texto or "{}")
            meus, apelidos = dados.get("monstros", []), dados.get("apelidos", {})
            for m in meus:
                if not all(isinstance(m[k], str) for k in ("nome", "en", "nd", "tipo", "texto")) or not re.search(r"DES \d+ \([+-]\d+\)", m["texto"]):
                    raise ValueError("ficha incompleta")
            self._montar(meus, {normalizar(nome): list(outros) for nome, outros in apelidos.items()})
        except (ValueError, KeyError, TypeError, AttributeError) as erro:
            print("monstros da mesa ignorados:", type(erro).__name__, flush=True)
            self._montar([], {})

    def _montar(self, meus: list[dict], apelidos: dict[str, list[str]]) -> None:
        trocados = {normalizar(m["nome"]) for m in meus}
        self.todos = [m for m in self._srd if normalizar(m["nome"]) not in trocados] + meus
        self._chaves = [tuple(map(normalizar, (m["nome"], m["en"], *m.get("apelidos", ()), *apelidos.get(normalizar(m["nome"]), ())))) for m in self.todos]
        # "vampiro" quer dizer o Vampiro, não a Cria de Vampiro; das formas dele, primeiro a que luta
        self._bases = [tuple(normalizar(m[k].split(",")[0]) if "," in m[k] else "" for k in ("nome", "en")) for m in self.todos]
        self._principal = [m["nome"].endswith(("forma de vampiro", "forma híbrida")) for m in self.todos]
        self._tipos = [normalizar(m["tipo"]) for m in self.todos]

    def buscar(self, texto: str, limite: int = 5) -> list[dict]:
        """Por nome (português, inglês ou apelido), com erro de digitação, e por 'nd 1/4' e tipo."""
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
