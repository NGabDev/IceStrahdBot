"""O que um pedido mudou, junto, até a hora de responder: vai ao banco numa ida só, e vale tudo ou nada.

Só existe na nuvem. No PC cada mudança vai direto para o disco, e atual() é None.
"""
from contextvars import ContextVar

_atual: ContextVar["Lote | None"] = ContextVar("lote", default=None)


def atual() -> "Lote | None":
    return _atual.get()


def descartar() -> None:
    """Deu erro no meio: nada do que este pedido mudou vale."""
    if lote := atual():
        lote.descartar()


class Lote:
    def __init__(self, voltar, gravar=None):
        self.gravar = gravar
        self.arquivos: dict[str, tuple] = {}  # caminho: (onde fica no disco, dados, versão de onde partiu)
        self.linhas: list[dict] = []  # do histórico
        self._voltar = voltar  # recarrega na memória o que está mesmo gravado

    def usar(self) -> "Lote":
        _atual.set(self)
        return self

    def tirar(self) -> tuple[dict[str, tuple], list[dict]]:
        """Esvazia o lote e deixa a memória como está no banco: até gravar, a mudança ainda não aconteceu."""
        tudo, self.arquivos, self.linhas = (self.arquivos, self.linhas), {}, []
        self._voltar(tudo[0])
        return tudo

    def descartar(self) -> None:
        self.tirar()


async def confirmar() -> None:
    """Grava já o que este pedido mudou. Vem antes de falar com quem está de fora: canal do Discord, Ice5e."""
    if (lote := atual()) and lote.gravar:
        await lote.gravar(lote)
