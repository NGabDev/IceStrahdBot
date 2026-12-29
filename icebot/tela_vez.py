"""O aviso "é a sua vez", que vai para a mesa, e os botões dele.

Terminei leva a marca da vez em que foi desenhado: dois toques, ou um aviso de ontem, não pulam ninguém.
"""
import discord
from discord import ui

from . import lote, telas
from .fichas import Conflito, ErroDeFicha, normalizar

PREFIXO = "t:"
PASSOU = "Essa vez já passou. Nada mudou."


def marca(c) -> str:
    """O que está valendo no combate agora."""
    return f"{int(c.rolado)}{c.rodada}-{telas.codigo(c.vez or '')}"


def _botoes(c, de_jogador: bool) -> ui.View:
    v = ui.View(timeout=None)
    v.add_item(ui.Button(label="Meu turno" if de_jogador else "Me preparar", emoji="🧭", custom_id="t:meu::", style=telas.AZUL if de_jogador else telas.CINZA))
    if de_jogador:
        v.add_item(ui.Button(label="Terminei", emoji="✅", custom_id=f"t:fim:{marca(c)}:", style=telas.CINZA))
    v.stop()  # quem responde é clique()
    return v


def aviso(b) -> dict:
    """O que mandar para a mesa. Só quem joga agora é chamado pelo nome do Discord, e recebe a notificação."""
    c = b.combate
    chave = c.vez[2:] if c.vez and c.vez.startswith("j:") else ""
    donos = [int(u) for u, k in b.arquivo.vinculos.items() if chave and k == chave and str(u).isdecimal()][:3]
    a = {"embed": b.painel_da_vez(), "view": _botoes(c, bool(chave)), "allowed_mentions": telas.NINGUEM}
    if donos:
        a |= {"content": " ".join(f"<@{u}>" for u in donos) + ", é a sua vez!",
              "allowed_mentions": discord.AllowedMentions(everyone=False, roles=False, replied_user=False, users=[discord.Object(u) for u in donos])}
    return a


async def dizer(it, avisos: list[dict]) -> bool:
    """Manda para a mesa. Se a resposta comum falhar, vai direto ao canal."""
    fila = list(avisos)
    canal = lambda **k: it.client.get_partial_messageable(it.channel_id).send(**k)  # noqa: E731
    for mandar in (it.followup.send, canal):
        try:
            while fila:
                await mandar(**fila[0])
                fila.pop(0)
            return True
        except telas.FALHOU as erro:
            telas.log.warning("Não chegou ao canal: %s", type(erro).__name__)
    return False


def _pode(b, it) -> bool:
    f = b.arquivo.do_jogador(it.user.id)
    return it.permissions.manage_guild or bool(f) and b.combate.vez == f"j:{normalizar(f.nome)}"


def _terminar(b, it, certa: str) -> None:
    c = b.combate
    if not c.aberto or not c.rolado or not c.vez or certa != marca(c):
        raise ErroDeFicha(PASSOU)
    if not _pode(b, it):
        nome = next((o["nome"] for o in b.ordem_do_combate() if o["quem"] == c.vez), "quem está jogando")
        raise PermissionError(f"Agora é a vez de {discord.utils.escape_markdown(nome)}. Só essa pessoa ou o Mestre termina.")
    c.passar(b.ordem_do_combate(), 1)


async def clique(b, it, faltam: int = 0) -> None:
    _, acao, certa, alvo = (it.data["custom_id"].split(":", 3) + ["", "", ""])[:4]
    if acao == "meu":
        return await _abrir(b, it)
    if acao not in ("fim", "fic"):
        return await it.response.send_message("Este botão é antigo. Use `/ficha`.", ephemeral=True)
    do_cartao, erro = acao == "fic", ""
    try:
        _terminar(b, it, certa)
    except PermissionError as nao:
        return await it.response.send_message(str(nao), ephemeral=True)
    except ErroDeFicha as nao:
        if isinstance(nao, Conflito) and faltam and not it.response.is_done():
            raise  # quem chamou relê e tenta de novo
        lote.descartar()
        erro = str(nao)
    try:
        if do_cartao:
            t = telas.Tela(b, it, telas.Estado(quem=alvo))
            t.aviso = f"⚠️ {erro}" if erro else "✅ Você terminou a sua vez."
            await it.response.edit_message(view=t.montar("ini"), allowed_mentions=telas.NINGUEM)
        elif erro and erro != PASSOU:  # ninguém passou a vez: o aviso continua valendo
            return await it.response.send_message(erro, ephemeral=True)
        else:
            await it.response.edit_message(view=None)
    except telas.FALHOU as queda:
        telas.log.warning("O aviso antigo não mudou: %s", type(queda).__name__)
    if not erro:
        if await dizer(it, [aviso(b)]):
            return
        depois = next((o["nome"] for o in b.ordem_do_combate() if o["quem"] == b.combate.vez), "")
        falha = f"⚠️ A sua vez terminou, mas não consegui avisar a mesa. Diga em voz alta: agora é {discord.utils.escape_markdown(depois)}."
        try:
            if do_cartao:
                t.aviso = falha
                return await it.edit_original_response(view=t.montar("ini"), allowed_mentions=telas.NINGUEM)
            await it.followup.send(falha, ephemeral=True)
        except telas.FALHOU as queda:
            telas.log.warning("Nem o aviso particular chegou: %s", type(queda).__name__)
    elif not do_cartao:
        await it.followup.send(erro, ephemeral=True)


async def _abrir(b, it) -> None:
    """O cartão de quem tocou. O Mestre vê o de quem está jogando."""
    c, quem = b.combate, ""
    if it.permissions.manage_guild and c.aberto and c.vez and c.vez.startswith("j:"):
        quem = telas.codigo(c.vez[2:])
    t = telas.Tela(b, it, telas.Estado(quem=quem))
    await it.response.send_message(view=t.montar("vez"), ephemeral=True, allowed_mentions=telas.NINGUEM)
