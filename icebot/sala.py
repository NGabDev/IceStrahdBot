"""O que a janelinha do Owlbear mostra. Os jogadores leem tudo o que sai daqui."""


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
