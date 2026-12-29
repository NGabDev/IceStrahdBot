"""O que a janelinha do Owlbear mostra e o código que liga a sala dela ao bot. Os jogadores leem tudo o que sai daqui."""
from pathlib import Path

from .fichas import Arquivo, ler_textos


class Sala:
    """O código que vale agora. Só abre a ordem do combate: pode ficar guardado na sala do Owlbear, à vista dos jogadores."""

    def __init__(self, arq: Path):
        self.arq = Path(arq)
        self.codigo = ler_textos(self.arq).get("codigo", "")  # arquivo estragado: é só pedir outro código

    def guardar(self, codigo: str) -> None:
        Arquivo._gravar(self.arq, {"codigo": codigo})
        self.codigo = codigo


def publica(combate, ordem: list[dict], mudou_ha: int) -> dict:
    """Só o que o Discord já diz à mesa: nomes, de quem é a vez, quem vem depois e a rodada.

    Montada campo a campo, de propósito: nada do combate entra aqui sozinho. ordem é a de bot.ordem_do_combate().
    """
    if not (combate.aberto and combate.rolado and ordem):  # antes da iniciativa, nem dá para saber que há uma luta montada
        return {"aberto": False}
    vez = next((i for i, o in enumerate(ordem) if o["quem"] == combate.vez), None)
    resto = [] if vez is None else [*range(vez + 1, len(ordem)), *range(vez)]
    depois = next((i for i in resto if not ordem[i]["caiu"]), None)
    return {"aberto": True, "rodada": combate.rodada, "vez": vez, "depois": depois, "ordem": [o["nome"] for o in ordem], "mudou_ha": mudou_ha}
