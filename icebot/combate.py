"""O combate que o Mestre montou: quem está nele, os monstros e o que cada um já rolou. Fica salvo, para aguentar uma queda do bot."""
import json
from pathlib import Path

from .fichas import Arquivo, ErroDeFicha, normalizar

MAX_MONSTROS = 20


def _inteiro(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


class Combate:
    def __init__(self, arq: Path):
        self.arq = Path(arq)
        self.encerrar(gravar=False)
        try:
            d = json.loads(self.arq.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if not isinstance(d, dict):
            return
        lista = lambda k: d[k] if isinstance(d.get(k), list) else []  # noqa: E731
        self.aberto, self.rolado = d.get("aberto") is True, d.get("rolado") is True
        self.jogadores = [j for j in lista("jogadores") if isinstance(j, str)]
        self.monstros = [m for m in lista("monstros") if isinstance(m, dict) and isinstance(m.get("nome"), str)
                         and isinstance(m.get("de"), str) and _inteiro(m.get("bonus")) and (m.get("total") is None or _inteiro(m["total"]))]
        rolados = d.get("rolados") if isinstance(d.get("rolados"), dict) else {}
        self.rolados = {k: v for k, v in rolados.items() if isinstance(v, list) and len(v) == 2 and _inteiro(v[0]) and isinstance(v[1], str)}

    def encerrar(self, gravar: bool = True) -> None:
        self.aberto = False
        self.rolado = False  # a mesa já viu uma ordem deste combate
        self.jogadores: list[str] = []
        self.monstros: list[dict] = []  # nome, bonus, de (de onde veio o bônus: só o Mestre vê), total
        self.rolados: dict[str, list] = {}  # personagem: [total, detalhe]
        if gravar:
            self.gravar()

    def gravar(self) -> None:
        Arquivo._gravar(self.arq, {k: getattr(self, k) for k in ("aberto", "rolado", "jogadores", "monstros", "rolados")})

    def abrir(self, todos: list[str]) -> None:
        if not self.aberto:
            self.encerrar(gravar=False)
            self.aberto, self.jogadores = True, list(todos)
            self.gravar()

    def escolher(self, chaves: list[str]) -> None:
        self.jogadores = list(chaves)  # o que já foi rolado fica guardado: um clique errado não perde o número
        self.gravar()

    def adicionar(self, novos: list[tuple[str, int, str]]) -> list[str]:
        if len(self.monstros) + len(novos) > MAX_MONSTROS:
            raise ErroDeFicha(f"Cabem até {MAX_MONSTROS} monstros ou grupos. Monstros iguais podem ir juntos: `3 lobos`.")
        nomes = []
        for nome, bonus, de in novos:
            usados, n, livre = {normalizar(m["nome"]) for m in self.monstros}, 1, nome
            while normalizar(livre) in usados:
                n += 1
                livre = f"{nome} {n}"
            self.monstros.append({"nome": livre, "bonus": bonus, "de": de, "total": None})
            nomes.append(livre)
        self.gravar()
        return nomes

    def remover(self, texto: str) -> str:
        alvo = normalizar(texto)
        iguais = [m for m in self.monstros if normalizar(m["nome"]) == alvo]
        achados = iguais or [m for m in self.monstros if alvo and alvo in normalizar(m["nome"])]
        if len(achados) != 1:
            nomes = ", ".join(m["nome"] for m in achados or self.monstros) or "nenhum monstro"
            raise ErroDeFicha(("Mais de um monstro combina com isso" if achados else "Esse monstro não está no combate") + f". Tenho: {nomes}.")
        self.monstros.remove(achados[0])
        self.gravar()
        return achados[0]["nome"]
