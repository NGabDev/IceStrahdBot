"""IceStrahdBot: fichas, dados, regras e inventário para os jogadores. Ligue com: python bot.py"""
import asyncio
import difflib
import logging
import os
import random
import re
import socket
import sys
import webbrowser
from types import SimpleNamespace
from collections import Counter
from urllib.parse import quote
from datetime import datetime, timezone
from pathlib import Path

import discord
from discord import app_commands
from dotenv import load_dotenv

from icebot import link, lote, painel as painel_web, telas, traducao
from icebot.analise import NAO_CONFERIDO, analisar, ca
from icebot.combate import MAX_IGUAIS, Combate
from icebot import condicoes as regras_de_condicao
from icebot.condicoes import CONDICOES, Situacao
from icebot.dados import ErroDeDado, Fita, rolar, rolar_d20
from icebot.fichas import ATRIBUTOS, MAX_BYTES, PERICIAS, Arquivo, Conflito, ErroDeFicha, Ficha, com_sinal, inteiro, normalizar
from icebot.historico import BRASILIA, TIPOS, Historico
from icebot.monstros import Monstros, partes
from icebot.sala import Sala
from icebot.sessoes import Sessoes
from icebot.regras import Regras, limpo

RAIZ = Path(__file__).resolve().parent
ROXO = 0x8A12FF
log = logging.getLogger("icestrahdbot")

arquivo = Arquivo(RAIZ / "fichas", RAIZ / "dados" / "vinculos.json")
historico = Historico(RAIZ / "dados" / "historico.jsonl")
links = link.Links(RAIZ / "dados" / "links.json")  # link de dados de cada ficha, só neste PC
combate = Combate(RAIZ / "dados" / "combate.json")
monstros = Monstros(RAIZ / "dados" / "monstros.json", RAIZ / "dados" / "monstros_da_mesa.json")
sessoes = Sessoes(RAIZ / "dados" / "sessoes.json")  # o caderno do Mestre: só o painel mexe
sala = Sala(RAIZ / "dados" / "sala.json")  # o código da janelinha do Owlbear
regras = Regras(*(RAIZ / "dados" / f"regras_{n}.json" for n in ("notion", "banco", "srd")))

ESCOLHA_ATRIBUTO = [app_commands.Choice(name=v, value=k) for k, v in ATRIBUTOS.items()]
VANTAGEM = [app_commands.Choice(name="Vantagem", value=1), app_commands.Choice(name="Desvantagem", value=-1)]
TESTES = {f"p:{k}": nome for k, (nome, _) in PERICIAS.items()} | {f"a:{k}": f"{v} (atributo)" for k, v in ATRIBUTOS.items()}


class Arvore(app_commands.CommandTree):
    async def interaction_check(self, it: discord.Interaction) -> bool:
        # as fichas são desta mesa: fora do servidor dela o bot não responde
        return it.guild_id == self.client.guild_id_da_mesa

    async def on_error(self, it: discord.Interaction, erro: app_commands.AppCommandError) -> None:
        await explicar_erro(it, erro)


async def explicar_erro(it: discord.Interaction, erro: Exception) -> None:
    original = getattr(erro, "original", erro)
    comando = it.command.qualified_name if getattr(it, "command", None) else "painel"
    if isinstance(original, (ErroDeFicha, ErroDeDado)):
        texto = str(original)
    elif isinstance(erro, app_commands.MissingPermissions):
        texto = "Só o Mestre pode usar esse comando."
    elif isinstance(erro, app_commands.CheckFailure):
        texto = "Só funciono no servidor da mesa."
    else:
        log.error("Erro em /%s", comando, exc_info=original)
        texto = "Algo deu errado aqui. Avise o Mestre."
    enviar = it.followup.send if it.response.is_done() else it.response.send_message
    try:
        await enviar(texto, ephemeral=True)
    except telas.FALHOU:  # o Discord já desistiu desta interação (passou de 3 segundos ou caiu a rede)
        log.warning("Não consegui responder /%s", comando)


async def clique(it: discord.Interaction, reler=None) -> None:
    """Todo botão, menu e janela, no PC e na nuvem. Nada depende da memória: o painel de ontem continua valendo.

    reler: na nuvem, busca de novo o que outra cópia do bot acabou de gravar, para tentar mais duas vezes.
    """
    nome, fita = it.data["custom_id"], Fita().usar()
    try:
        if it.guild_id != it.client.guild_id_da_mesa:
            raise app_commands.CheckFailure
        if telas.repetido(it):
            return await it.response.defer()
        for faltam in range(2 if reler else 0, -1, -1):
            fita.de_novo()  # os dados que já caíram são os que valem
            try:
                if nome.startswith(telas.PREFIXO):
                    return await telas.clique(sys.modules[__name__], it, faltam)
                return await _clique_do_combate(it)
            except Conflito:
                lote.descartar()
                if not faltam or it.response.is_done():  # se algo já apareceu, repetir faria em dobro
                    raise
                await reler()
    except Exception as erro:
        await explicar_erro(it, erro)


async def _clique_do_combate(it: discord.Interaction) -> None:
    dados = it.data
    if not it.permissions.manage_guild:
        await it.response.send_message("Só o Mestre pode usar esse painel.", ephemeral=True)
    elif it.type is discord.InteractionType.modal_submit and dados["custom_id"] == "monstros":
        await JanelaMonstros()._scheduled_task(it, dados["components"], app_commands.Namespace._get_resolved_items(it, dados.get("resolved", {})))
    else:
        quadro = PainelCombate()
        item = next((i for i in quadro.children if getattr(i, "custom_id", None) == dados["custom_id"]), None)
        if item and it.type is discord.InteractionType.component:
            await quadro._scheduled_task(item, it)
        else:
            await it.response.send_message("Este painel ficou velho. Abra outro com `/combate`.", ephemeral=True)


class Bot(discord.Client):
    def __init__(self, guild_id: int):
        super().__init__(intents=discord.Intents(guilds=True), allowed_mentions=discord.AllowedMentions.none())
        self.guild_id_da_mesa = guild_id
        self.painel = None
        self.tree = Arvore(self)
        registrar(self.tree)

    async def setup_hook(self) -> None:
        servidor = discord.Object(self.guild_id_da_mesa)
        self.tree.copy_global_to(guild=servidor)
        await self.tree.sync(guild=servidor)
        self.painel = await painel_web.ligar(sys.modules[__name__], self)
        if self.painel and "--abrir-painel" in sys.argv:
            webbrowser.open(f"http://127.0.0.1:{painel_web.PORTA}")

    async def close(self) -> None:
        if self.painel:
            await self.painel.cleanup()
        await super().close()

    async def on_interaction(self, it: discord.Interaction) -> None:
        if it.type in (discord.InteractionType.component, discord.InteractionType.modal_submit):
            await clique(it)

    async def on_ready(self) -> None:
        log.info("Ligado como %s, com %d fichas.", self.user, len(arquivo.fichas))


def anotar_troca(f: Ficha, como: str, it: discord.Interaction) -> None:
    """Troca de ficha e a análise dela entram no histórico."""
    anotar(it, "ficha", f"Ficha atualizada: {f.nome}", f"{como}. Versão do Ice5e: {hora(f.exportada)}.", f)
    anotar(it, "analise", f"Conferência automática: {f.nome}", painel_analise(f).description, f)


def anotar(it, tipo: str, titulo: str, texto: str, ficha: Ficha | None = None, secreto: bool = False) -> None:
    usuario = it.user.id
    if isinstance(it, painel_web.Pedido):
        ficha = ficha or it.ficha
        secreto = secreto or tipo == "rolagem" and not it.canal  # só o Mestre viu
    ficha = ficha or arquivo.do_jogador(usuario)
    historico.registrar(tipo, titulo, texto, usuario=usuario, nome=getattr(it.user, "display_name", ""),
                        ficha=normalizar(ficha.nome) if ficha else "", secreto=secreto)


async def responder(it: discord.Interaction, tipo: str, e: discord.Embed, privado: bool, ficha: Ficha | None = None):
    """Manda o quadro e deixa registrado no histórico."""
    await it.response.send_message(embed=e, ephemeral=privado)
    anotar(it, tipo, e.title, e.description or "", ficha, secreto=privado and tipo == "rolagem")


def hora(iso: str) -> str:
    """Hora UTC do Ice5e no horário de Brasília, em qualquer servidor."""
    try:
        quando = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return (quando if quando.tzinfo else quando.replace(tzinfo=timezone.utc)).astimezone(BRASILIA).strftime("%d/%m/%Y às %H:%M")
    except ValueError:
        return "sem data"


def minha_ficha(it: discord.Interaction) -> Ficha:
    ficha = it.ficha if isinstance(it, painel_web.Pedido) else arquivo.do_jogador(it.user.id)
    if not ficha:
        raise ErroDeFicha("Você ainda não tem ficha ligada a você. Peça ao Mestre para usar `/mestre vincular`.")
    return ficha


def painel(titulo: str, texto: str = "") -> discord.Embed:
    if len(texto) > 4000:
        texto = texto[:3990] + "\n…"
    return discord.Embed(title=titulo[:250], description=texto, color=ROXO)


def somar_vantagem(escolhida: int, *desvantagens, vantagens=()) -> int:
    """Vantagem e desvantagem juntas se anulam, não importa quantas sejam."""
    return (escolhida > 0 or bool(vantagens)) - (escolhida < 0 or any(desvantagens))


def nota_de(desvantagens: list[str], escolhida: int, vantagens=()) -> str:
    if not desvantagens and not vantagens:
        return ""
    motivos = [f"{nome} por " + " e por ".join(lista) for nome, lista in (("vantagem", vantagens), ("desvantagem", desvantagens)) if lista]
    if len(motivos) == 2:
        return " e ".join(motivos) + ": as duas se anulam"
    if desvantagens:
        return motivos[0] + ("; com a vantagem, as duas se anulam" if escolhida > 0 else "")
    return motivos[0] + ("; com a desvantagem, as duas se anulam" if escolhida < 0 else "")


def notas_da(s: Situacao, vantagem: int) -> str:
    return "\n-# ".join(filter(None, [nota_de(s.desvantagens, vantagem, s.vantagens), *(f"⚠️ {a[0].upper()}{a[1:]}." for a in s.avisos)]))


def nome_da_magia(ingles: str) -> str:
    """O nome em português que a base de regras usa."""
    return next((e["nome"].split(" (")[0] for e in regras.entradas
                 if e["tipo"] == "Magia" and f"({ingles})" in e["nome"]), ingles)


async def rolar_teste(it, ficha: Ficha, titulo: str, bonus: int, vantagem: int, secreto: bool, nota: str = "",
                      extra: str = "") -> int:
    soma = rolar(extra) if extra.strip() else None  # antes do d20: se o texto estiver errado, nada é rolado
    r = rolar_d20(bonus, vantagem, ficha.sortudo)
    total = r.total + (soma.total if soma else 0)
    texto = f"# {total}\n{r.detalhe}" + (f" · extra: {soma.detalhe}" if soma else "")
    if nota:
        texto += f"\n-# {nota}"
    await responder(it, "rolagem", painel(f"🎲 {ficha.nome}: {titulo}", texto), secreto)
    return total


def numeros_de_ataque(f: Ficha) -> dict[str, tuple[int, str]]:
    """Acerto e dano de cada ataque, para mostrar no botão."""
    todos = {a["name"]: (n[0], f"{n[1]} {traducao.dano(a.get('damageType'))}".strip()) for a in f.armas for n in [f.ataque(a)]}
    todos |= {m: (f.conjuracao[0], f"{dano} {traducao.dano(tipo)}".strip()) for m, (dano, tipo) in f.magias_de_ataque.items()}
    return todos | ({"Ataque mágico": (f.conjuracao[0], "")} if f.conjuracao else {})


def nomes_de_ataque(ficha: Ficha) -> dict[str, str]:
    nomes = {a["name"]: traducao.item(a["name"]) for a in ficha.armas}
    nomes |= {m: f"{nome_da_magia(m)} (magia)" for m in ficha.magias_de_ataque}
    if ficha.conjuracao:
        nomes["Ataque mágico"] = "Ataque mágico"
    return nomes


def arma_digitada(ficha: Ficha, texto: str) -> str:
    """Quem não espera a lista digita um pedaço, ou erra uma letra. Se servir para mais de uma, pergunta."""
    q, nomes = normalizar(texto), nomes_de_ataque(ficha)
    if not q or any(q in (normalizar(n), normalizar(pt.removesuffix(" (magia)"))) for n, pt in nomes.items()):
        return texto
    achados = [n for n, pt in nomes.items() if f" {q}" in f" {normalizar(pt)}" or f" {q}" in f" {normalizar(n)}"]
    if not achados:
        achados = [n for n, pt in nomes.items()
                   if difflib.get_close_matches(q, [normalizar(n), normalizar(pt.removesuffix(" (magia)"))], 1, 0.75)]
    if len(achados) > 1:
        raise ErroDeFicha("Qual delas? " + ", ".join(f"**{nomes[n]}**" for n in achados[:10]) + ".")
    return achados[0] if achados else texto


async def completar_arma(it: discord.Interaction, atual: str):
    ficha = arquivo.do_jogador(it.user.id)
    if not ficha:
        return []
    nomes = nomes_de_ataque(ficha)
    return [app_commands.Choice(name=pt[:100], value=n[:100]) for n, pt in nomes.items()
            if normalizar(atual) in normalizar(f"{pt} {n}")][:25]


async def completar_ferramenta(it: discord.Interaction, atual: str):
    ficha = arquivo.do_jogador(it.user.id)
    nomes = {t: traducao.item(t) for t in (ficha.ferramentas if ficha else ())}
    return [app_commands.Choice(name=n[:100], value=t[:100]) for t, n in nomes.items() if normalizar(atual) in normalizar(f"{n} {t}")][:25]


async def completar_regra(it: discord.Interaction, atual: str):
    achados = regras.buscar(atual, 10) if atual.strip() else [i for a in ASSUNTOS_COMUNS for i in regras.buscar(a, 1)]
    return [app_commands.Choice(name=regras.rotulo(regras.entradas[i]), value=f"#{i}") for i in achados]


async def completar_personagem(it: discord.Interaction, atual: str):
    if not it.permissions.manage_guild:
        return []
    return [app_commands.Choice(name=f.nome, value=f.nome) for f in arquivo.fichas.values()
            if normalizar(atual) in normalizar(f.nome)][:25]


# --- dados ---------------------------------------------------------------
@app_commands.command(name="rolar", description="Rola dados, como 2d6+3 ou 4d6k3")
@app_commands.describe(dados="Ex.: 1d20+5, 8d6, 4d6k3 (fica com os 3 maiores)", secreto="Só você e o Mestre veem")
async def cmd_rolar(it: discord.Interaction, dados: str, secreto: bool = False):
    r = rolar(dados)
    await responder(it, "rolagem", painel(f"🎲 {dados[:100]}", f"# {r.total}\n{r.detalhe}"), secreto)


@app_commands.command(name="teste", description="Teste de perícia, atributo ou ferramenta com o bônus da sua ficha")
@app_commands.describe(qual="Perícia, atributo ou Ferramenta", ferramenta="Só se escolheu Ferramenta: qual delas", extra="Dado ou número a somar, ex.: 1d4 ou 2",
                       atributo="Só para ferramentas: o atributo que o Mestre pedir", secreto="Só você e o Mestre veem")
# opções fixas aparecem na hora: o Discord não precisa perguntar ao bot. Cabem 25: as 18 perícias, os 6 atributos e "Ferramenta"
@app_commands.choices(vantagem=VANTAGEM, atributo=ESCOLHA_ATRIBUTO, qual=[
    *(app_commands.Choice(name=n, value=k) for k, n in TESTES.items()), app_commands.Choice(name="Ferramenta", value="ferramenta")])
@app_commands.autocomplete(ferramenta=completar_ferramenta)
async def cmd_teste(it: discord.Interaction, qual: str, vantagem: int = 0, secreto: bool = False, extra: str = "",
                    atributo: str = "", ferramenta: str = ""):
    ficha = minha_ficha(it)
    pedida = ferramenta
    if ferramenta:
        qual = ferramenta
    ferramenta = next((t for t in ficha.ferramentas
                       if normalizar(qual) in (normalizar(f"f:{t}"), normalizar(t), normalizar(traducao.item(t)))), None)
    if ferramenta:
        # abrir fechadura e desarmar armadilha pedem Destreza; nas outras, quem diz é o Mestre
        atributo = atributo or ("dexterity" if ferramenta == "Thieves' Tools" else "")
        if not atributo:
            raise ErroDeFicha("Escolha também o **atributo** que o Mestre pediu para essa ferramenta.")
        s = situacao(ficha, "teste")
        await rolar_teste(it, ficha, f"{traducao.item(ferramenta)} ({ATRIBUTOS[atributo]})",
                          ficha.mod(atributo) + ficha.ferramentas[ferramenta], somar_vantagem(vantagem, *s.desvantagens),
                          secreto, notas_da(s, vantagem), extra)
        return
    if pedida or qual == "ferramenta":
        suas = ", ".join(traducao.item(t) for t in ficha.ferramentas)
        raise ErroDeFicha(f"Preencha o campo **ferramenta** com uma das suas: {suas}." if suas else "A sua ficha não tem ferramenta com proficiência.")
    if qual not in TESTES:  # digitou sem escolher da lista
        qual = next((k for k, n in TESTES.items() if normalizar(n.split(" (")[0]) == normalizar(qual)), "")
    if not qual:
        raise ErroDeFicha("Escolha a perícia ou o atributo na lista.")
    tipo, chave = qual.split(":")
    s = situacao(ficha, "teste")
    if chave == "stealth" and ficha.desvantagem_furtividade:
        s.desvantagens.insert(0, "armadura")
    bonus = ficha.pericia(chave) if tipo == "p" else ficha.teste_atributo(chave)
    await rolar_teste(it, ficha, TESTES[qual], bonus, somar_vantagem(vantagem, *s.desvantagens),
                      secreto, notas_da(s, vantagem), extra)


@app_commands.command(name="salvaguarda", description="Teste de resistência com o bônus da sua ficha")
@app_commands.describe(extra="Dado ou número a somar, ex.: 1d4", secreto="Só você e o Mestre veem")
@app_commands.choices(atributo=ESCOLHA_ATRIBUTO, vantagem=VANTAGEM)
async def cmd_salvaguarda(it: discord.Interaction, atributo: str, vantagem: int = 0, secreto: bool = False,
                          extra: str = ""):
    ficha = minha_ficha(it)
    s = situacao(ficha, "salvaguarda", atributo)
    await rolar_teste(it, ficha, f"Salvaguarda de {ATRIBUTOS[atributo]}", ficha.salvaguarda(atributo),
                      somar_vantagem(vantagem, *s.desvantagens), secreto, notas_da(s, vantagem), extra)


@app_commands.command(name="morte", description="Teste de resistência contra a morte, quando você está com 0 PV")
@app_commands.describe(extra="Dado ou número a somar, ex.: 1d4 da Bênção", secreto="Só você e o Mestre veem")
@app_commands.choices(vantagem=VANTAGEM)
async def cmd_morte(it: discord.Interaction, vantagem: int = 0, secreto: bool = False, extra: str = ""):
    ficha = minha_ficha(it)
    exausto = como_esta(ficha).exaustao >= 3
    soma = rolar(extra) if extra.strip() else None
    r = rolar_d20(0, somar_vantagem(vantagem, exausto), ficha.sortudo)
    total = r.total + (soma.total if soma else 0)
    if r.critico:
        fim = "✨ **20 natural:** você volta com 1 PV e acorda."
    elif r.falha_critica:
        fim = "💀 **1 natural:** marque 2 falhas."
    elif total >= 10:
        fim = "🕯️ **Sucesso:** marque 1 sucesso."
    else:
        fim = "🩸 **Falha:** marque 1 falha."
    fim += marcar_morte(ficha, r, total)
    nota = nota_de(["exaustão"] * exausto, vantagem)
    await responder(it, "rolagem", painel(f"⚰️ {ficha.nome}: teste contra a morte", (
        f"# {total}\n{r.detalhe}" + (f" · extra: {soma.detalhe}" if soma else "") + f"\n{fim}\n"
        "-# Com 3 sucessos você fica estável; com 3 falhas, morre." + (f"\n-# {nota}" if nota else ""))), secreto)


def marcar_morte(ficha: Ficha, r, total: int) -> str:
    """Com 0 PV, o bot marca o teste contra a morte sozinho, no combate ou fora dele. Devolve a contagem, para mostrar."""
    chave = normalizar(ficha.nome)
    if combate.aberto and chave not in combate.jogadores or painel_web.pv_de(sys.modules[__name__], ficha)[0] > 0:
        return ""
    combate.lembrar(f"teste contra a morte de {ficha.nome}", f"j:{chave}")
    combate.ferido(chave, ficha.versao)  # diz de qual ficha é a marca: fora do combate, ficha nova manda
    if r.critico:
        combate.mudar_pv(chave, 1)
        return ""
    bons, ruins = combate.morte_de(chave, ficha.versao)
    if total >= 10 and not r.falha_critica:
        bons = min(3, bons + 1)
    else:
        ruins = min(3, ruins + 1 + r.falha_critica)
    combate.marcar_morte(chave, [bons, ruins])
    conta = f"\n**Marcado:** {bons} de 3 sucessos, {ruins} de 3 falhas."
    return conta + (" **Morreu.**" if ruins == 3 else " **Está estável.**" if bons == 3 else "")


def iniciativa_de(ficha: Ficha, vantagem: int = 0):
    s = situacao(ficha, "teste")
    return rolar_d20(ficha.iniciativa, somar_vantagem(vantagem, *s.desvantagens), ficha.sortudo), notas_da(s, vantagem)


def rolar_iniciativa(ficha: Ficha, vantagem: int = 0):
    r, nota = iniciativa_de(ficha, vantagem)
    return r, r.detalhe + (" · " + nota.replace("\n-# ", " · ") if nota else "")


def como_esta(ficha: Ficha) -> SimpleNamespace:
    """condicoes e exaustao: as da ficha junto com as que o Mestre pôs."""
    postas = combate.condicoes_de(normalizar(ficha.nome), ficha.versao)
    return SimpleNamespace(condicoes=sorted({*ficha.condicoes, *(c for c in postas if c != "exhaustion")}),
                           exaustao=max(ficha.exaustao, postas.get("exhaustion", 0)))


def situacao(ficha: Ficha, acao: str, atributo: str = "") -> Situacao:
    return regras_de_condicao.situacao(como_esta(ficha), acao, atributo)


def painel_da_ordem(ordem: list[tuple[int, bool, str, str]], decididos=()) -> discord.Embed:
    """ordem: (total, é jogador, nome, detalhe). A mesa inteira vê: nada de bônus nem de onde veio o monstro."""
    ordem = sorted(ordem, key=lambda o: -o[0])
    linhas = [f"{i}º **{nome}: {total}**" + (f" · {detalhe}" if detalhe else "") for i, (total, _, nome, detalhe) in enumerate(ordem, 1)]
    for total, n in Counter(o[0] for o in ordem).items():
        if n > 1 and total not in decididos:
            iguais = [o for o in ordem if o[0] == total]
            nomes = ", ".join(o[2] for o in iguais[:-1]) + " e " + iguais[-1][2]
            linhas.append(f"⚖️ Empate em {total}: {nomes}. " + ("Vocês decidem entre si." if all(o[1] for o in iguais) else "Aqui, o Mestre decide."))
    return painel("⚔️ Ordem de iniciativa", "\n".join(linhas))


def ler_inimigos(texto: str, disfarce: bool = False) -> list[tuple[str, int, str]]:
    """"3 lobos, Capanga +2, Vulto = vampiro" vira [(nome mostrado, bônus, ficha usada)]. Um dado por grupo de iguais."""
    achados = []
    for parte in filter(None, map(str.strip, texto.split(","))):
        nome, igual, monstro = (p.strip() for p in parte.partition("="))
        if len(nome) > 64:  # 60 letras e o bônus
            raise ErroDeFicha("O nome de um inimigo pode ter até 60 letras.")
        if (n := re.match(r"(\d+)\s*x?\s+\S", nome)) and int(n[1]) > MAX_IGUAIS:
            raise ErroDeFicha(f"Um grupo pode ter até {MAX_IGUAIS} iguais. Para mais, faça dois grupos: `{MAX_IGUAIS} lobos, 10 lobos`.")
        if igual and not disfarce:
            raise ErroDeFicha("Para esconder o que o monstro é, use `/combate` ou `/monstro adicionar`: o Discord pode mostrar a todos o que você digita aqui.")
        if fixo := re.fullmatch(r"(.*\S)\s*([+-])\s*(\d{1,2})", monstro if igual else nome):
            nome, bonus, de = nome if igual else fixo[1], int(fixo[2] + fixo[3]), "sem ficha"
        else:
            procurado = re.sub(r"^\d+\s*x?\s+", "", monstro if igual else nome)
            m = next(iter(monstros.buscar(procurado, 1)), None) if procurado and len(procurado) <= 60 else None
            if not m or not nome:
                raise ErroDeFicha(f"Não achei **{parte[:60]}** nos monstros. Escreva o bônus de iniciativa, como `Capanga +2`" + (", ou a ficha a usar, como `Vulto = lobo`." if disfarce else "."))
            bonus, de = int(re.search(r"DES \d+ \(([+-]\d+)\)", m["texto"])[1]), m["nome"]
        achados.append((nome[:60], bonus, de))
    if not 1 <= len(achados) <= 15:
        raise ErroDeFicha("Escreva de 1 a 15 inimigos, separados por vírgula. Inimigos iguais usam um dado só: `3 lobos`.")
    return achados


async def iniciativa_da_mesa(it: discord.Interaction, vantagem: int, inimigos: str, ausentes: str) -> None:
    fora = {normalizar(achar(n).nome) for n in ausentes.split(",") if n.strip()}
    fichas = [f for k, f in arquivo.fichas.items() if k in arquivo.vinculos.values() and k not in fora]
    if not fichas:
        raise ErroDeFicha("Ninguém para rolar: ligue os jogadores com `/mestre vincular` ou confira os ausentes.")
    lista = ler_inimigos(inimigos) if inimigos.strip() else []
    ordem = [(r.total, True, f.nome, detalhe) for f in fichas for r, detalhe in [rolar_iniciativa(f, vantagem)]]
    ordem += [(rolar_d20(bonus).total, False, nome, "") for nome, bonus, _ in lista]
    await responder(it, "rolagem", painel_da_ordem(ordem), False)
    if lista:  # só o Mestre vê de onde veio o bônus
        await it.followup.send("Usei: " + "; ".join(f"**{n}** {com_sinal(b)} ({de})" for n, b, de in lista) + ".", ephemeral=True)


async def iniciativa_de_um(it: discord.Interaction, ficha: Ficha, vantagem: int) -> None:
    r, nota = iniciativa_de(ficha, vantagem)
    chave = normalizar(ficha.nome)
    valeu = it.permissions.manage_guild and combate.aberto and chave in no_combate()
    if valeu:  # antes de mostrar: se não der para gravar, a mesa não vê um número que não vale
        combate.rolados[chave] = [r.total, r.detalhe + (" · " + nota.replace("\n-# ", " · ") if nota else "")]
        combate.gravar()
    await responder(it, "rolagem", painel(f"🎲 {ficha.nome}: Iniciativa", f"# {r.total}\n{r.detalhe}" + (f"\n-# {nota}" if nota else "")), False, ficha)
    if valeu:
        await it.followup.send(f"Esse número passou a valer para {ficha.nome} no combate montado.", ephemeral=True)


async def completar_quem(it: discord.Interaction, atual: str):
    if not it.permissions.manage_guild:
        return []
    opcoes = [("Combate (o que você montou)", "combate")] * combate.aberto + [("Todos os jogadores", "todos")]
    opcoes += [(f.nome, f.nome) for f in fichas_da_mesa().values()]
    return [app_commands.Choice(name=n[:100], value=v[:100]) for n, v in opcoes if normalizar(atual) in normalizar(n)][:25]


@app_commands.command(name="iniciativa", description="Rola a sua iniciativa. O Mestre escolhe: o combate, todos ou um personagem")
@app_commands.describe(quem="Só o Mestre: Combate, Todos ou um personagem. Vazio = todos",
                       inimigos="Só o Mestre. Ex.: 3 lobos, Capanga +2. Para montar com calma, use /combate",
                       ausentes="Só o Mestre. Quem faltou, separado por vírgula")
@app_commands.choices(vantagem=VANTAGEM)
@app_commands.autocomplete(quem=completar_quem)
async def cmd_iniciativa(it: discord.Interaction, vantagem: int = 0, quem: str = "", inimigos: str = "", ausentes: str = ""):
    if not it.permissions.manage_guild:
        if quem or inimigos or ausentes:
            raise ErroDeFicha("Os campos quem, inimigos e ausentes são só para o Mestre.")
        return await iniciativa_de_um(it, minha_ficha(it), vantagem)
    alvo = normalizar(quem)
    if alvo in ("", "todos", "todos os jogadores"):
        await iniciativa_da_mesa(it, vantagem, inimigos, ausentes)
        if combate.aberto:
            await it.followup.send("Essa foi uma rolagem **avulsa**. O combate que você montou continua igual, com os números de antes.\n"
                                   "• Para rolar o combate montado: `/iniciativa` com `quem`: **Combate**.\n"
                                   "• Para começar outro do zero: `/combate` e o botão **Encerrar**.", ephemeral=True)
        return
    if inimigos or ausentes:
        raise ErroDeFicha("Os campos inimigos e ausentes só valem com `quem`: **Todos**. No combate, use `/combate` e `/monstro adicionar`.")
    if alvo.split()[0] == "combate":
        return await iniciativa_do_combate(it, vantagem)
    await iniciativa_de_um(it, achar(quem), vantagem)


@app_commands.command(name="ataque", description="Ataca com uma arma ou magia da sua ficha: acerto e dano")
@app_commands.describe(arma="Arma ou magia de ataque da ficha", duas_maos="Usar arma versátil com as duas mãos",
                       outra_mao="Ataque bônus com a segunda arma leve", vezes="Quantos ataques iguais rolar de uma vez", dano_extra="A somar no dano, ex.: 1d6, 2 ou -1",
                       acerto_extra="A somar no acerto, ex.: 1d4", secreto="Só você e o Mestre veem")
@app_commands.choices(vantagem=VANTAGEM)
@app_commands.autocomplete(arma=completar_arma)
async def cmd_ataque(it: discord.Interaction, arma: str, vantagem: int = 0, duas_maos: bool = False,
                     dano_extra: str = "", secreto: bool = False, outra_mao: bool = False, acerto_extra: str = "",
                     vezes: app_commands.Range[int, 1, 5] = 1):
    await atacar_com(it, arma, vantagem, duas_maos, dano_extra, secreto, outra_mao, acerto_extra, vezes)


async def atacar_com(it, arma: str, vantagem: int = 0, duas_maos: bool = False, dano_extra: str = "", secreto: bool = False,
                     outra_mao: bool = False, acerto_extra: str = "", vezes: int = 1, magia: dict | None = None, item: dict | None = None) -> None:
    """item: a arma da ficha, quando o nome não basta (duas iguais, ou com nome de magia). magia: o que painel.lancada devolve, para a magia que gasta espaço sair com os dados e os raios do nível usado."""
    lancada = magia
    ficha = minha_ficha(it)
    s = situacao(ficha, "ataque")
    pesada = False
    dano, tipo, avisos = None, "", []
    dano_extra, acerto_extra = dano_extra.strip(), acerto_extra.strip()
    arma = item["name"] if item else arma_digitada(ficha, arma)
    magia = None if item else next((m for m in ficha.magias_de_ataque
                  if normalizar(arma) in (normalizar(m), normalizar(nome_da_magia(m)))), None)
    if magia:
        bonus = ficha.conjuracao[0]
        dano, tipo = ficha.magias_de_ataque[magia]
        arma, tipo = nome_da_magia(magia), traducao.dano(tipo)
        if lancada and lancada["dano"]:
            dano = lancada["dano"]
    elif not item and normalizar(arma) == "ataque magico" and ficha.conjuracao:
        bonus = ficha.conjuracao[0]
    else:
        dados_arma = item or ficha.arma(arma) or next(
            (a for a in ficha.armas if normalizar(traducao.item(a["name"])) == normalizar(arma)), None)
        if not dados_arma:
            raise ErroDeFicha("Essa arma não está na sua ficha. As suas: " + ", ".join(nomes_de_ataque(ficha).values()) + ".")
        bonus, dano = ficha.ataque(dados_arma, duas_maos, outra_mao)
        propriedades = normalizar(dados_arma.get("properties"))
        if ficha.escudo_equipado and ("two handed" in propriedades or duas_maos and "versatile" in propriedades):
            avisos.append("o escudo está equipado, e este ataque usa as duas mãos")
        pesada = ficha.pequeno and "heavy" in propriedades.split()
        if ficha.quantidade(dados_arma) == 0:
            avisos.append("a quantidade desta arma na ficha é 0")
        arma, tipo = traducao.item(dados_arma["name"]), traducao.dano(dados_arma.get("damageType"))
    cada = "ataque"
    if lancada:
        arma, vezes, cada = lancada["titulo"], max(vezes, lancada["vezes"]), lancada["cada"] or cada
    if dano_extra:
        dano = dano + ("" if dano_extra[:1] in "+-" else "+") + dano_extra if dano else dano_extra
        rolar(dano, rng=random.Random())  # se o texto estiver errado, avisa antes de rolar o ataque
    if acerto_extra:
        rolar(acerto_extra, rng=random.Random())
    if pesada:
        s.desvantagens.append("arma pesada para quem é Pequeno")
    nota = nota_de(s.desvantagens, vantagem, s.vantagens)
    avisos = [nota] * bool(nota) + s.avisos + avisos
    linhas = []
    for n in range(1, vezes + 1):
        mais = rolar(acerto_extra) if acerto_extra else None
        r = rolar_d20(bonus, somar_vantagem(vantagem, *s.desvantagens, vantagens=s.vantagens), ficha.sortudo)
        linhas += [f"**{n}º {cada}**"] * (vezes > 1)
        linhas += [f"**Ataque: {r.total + (mais.total if mais else 0)}**" + (" 💥 CRÍTICO" if r.critico else " 💀 1 natural, erra" if r.falha_critica else ""),
                   f"-# {r.detalhe}" + (f" · extra: {mais.detalhe}" if mais else "")]
        if dano and not r.falha_critica:
            d = rolar(dano, critico=r.critico)
            de_tipo = f" de {tipo}" + (", com o extra somado" if dano_extra else "") if tipo else ""
            linhas += [f"**Dano: {max(0, d.total)}**{de_tipo}", f"-# {d.detalhe}"]
    if vezes > 1 and dano_extra:
        linhas.append("-# O dano extra entrou em cada ataque. Ataque Furtivo, por exemplo, só vale uma vez por turno.")
    feixes = 1 + sum(ficha.nivel >= n for n in (5, 11, 17)) if magia == "Eldritch Blast" else 1
    if feixes > vezes:
        linhas.append(f"-# São {feixes} feixes no seu nível, e este é um deles. Ataque de novo para cada um dos outros.")
    if vezes == 1 and not magia and dano and not outra_mao and ficha.tem_traco("Extra Attack", "class"):
        linhas.append("-# Você tem Ataque Extra: na ação Atacar, ataque de novo para o próximo golpe.")
    linhas += [f"-# ⚠️ {a[0].upper()}{a[1:]}." for a in avisos]
    await responder(it, "rolagem", painel(f"⚔️ {ficha.nome}: {arma}", "\n".join(linhas)), secreto)


# --- ficha ----------------------------------------------------------------
def resumo(f: Ficha) -> str:
    classes = " / ".join(f"{traducao.classe(k.get('name'))} {k.get('level')}" for k in f.classes)
    return f"{traducao.especie(f.c['details'].get('species'))} · {classes or '?'}"


def painel_ficha(f: Ficha) -> discord.Embed:
    e = painel(f"📜 {f.nome}", resumo(f))
    pv = f.combate.get("hitPoints") or {}
    maximo = f.pv_maximo // 2 if f.exaustao >= 4 else f.pv_maximo
    estado = [f"+{pv['temporary']} PV temporários"] if pv.get("temporary") else []
    if f.exaustao:
        estado.append(f"exaustão {f.exaustao}" + (" (PV máximo pela metade)" if f.exaustao >= 4 else ""))
    if f.condicoes:
        estado.append(", ".join(CONDICOES[c] for c in f.condicoes))
    espacos = ", ".join(f"{n}º: {restam} de {total}" for n, (restam, total) in f.espacos.items())
    e.add_field(name="Combate", inline=False, value=(
        f"PV {pv.get('current')}/{maximo} · CA {ca(f)} · "
        f"Iniciativa {com_sinal(f.iniciativa)} · Proficiência {com_sinal(f.proficiencia)}"
        + (f"\n{' · '.join(estado)}" if estado else "")
        + (f"\nMagia: ataque {com_sinal(f.conjuracao[0])}, CD {f.conjuracao[1]}" if f.conjuracao else "")
        + (f"\nEspaços de magia: {espacos}" if espacos else "")))
    e.add_field(name="Atributos (salvaguarda)", value="\n".join(
        f"{n}: {f.c['attributes'][k]['score']} ({com_sinal(f.mod(k))}) · {com_sinal(f.salvaguarda(k))}"
        for k, n in ATRIBUTOS.items()))
    e.add_field(name="Perícias", value="\n".join(
        f"{'**' if (f.c['skills'].get(k) or {}).get('proficiency') else ''}{n} {com_sinal(f.pericia(k))}"
        f"{'**' if (f.c['skills'].get(k) or {}).get('proficiency') else ''}" for k, (n, _) in PERICIAS.items()))
    armas = []
    for a in f.armas:
        acerto, dano = f.ataque(a)
        armas.append(f"{traducao.item(a['name'])}: {com_sinal(acerto)}, {dano} {traducao.dano(a.get('damageType'))}".rstrip())
    for m, (dano, tipo) in f.magias_de_ataque.items():
        armas.append(f"{nome_da_magia(m)}: {com_sinal(f.conjuracao[0])}, {dano} {traducao.dano(tipo)}")
    e.add_field(name="Armas e magias de ataque" if f.magias_de_ataque else "Armas",
                value=("\n".join(armas) or "Nenhuma")[:1024], inline=False)
    if f.ferramentas:
        e.add_field(name="Ferramentas (some o atributo)", inline=False,
                    value=", ".join(f"{traducao.item(t)} {com_sinal(b)}" for t, b in f.ferramentas.items())[:1024])
    e.set_footer(text=f"Baixada do Ice5e em {hora(f.exportada)}")
    return e


def painel_analise(f: Ficha) -> discord.Embed:
    corrigir, confirmar = analisar(f)
    blocos = []
    if corrigir:
        blocos.append("**❗ Corrigir**\n" + "\n".join(f"{i}. {t}" for i, t in enumerate(corrigir, 1)))
    if confirmar:
        blocos.append("**⚠️ Confirmar**\n" + "\n".join(f"{i}. {t}" for i, t in enumerate(confirmar, 1)))
    if not blocos:
        blocos.append("✅ Não achei nada a corrigir no que consigo conferir.")
    blocos.append(f"-# Não confiro: {NAO_CONFERIDO}. Se algo estiver certo do jeito que está, explique ao Mestre.")
    return painel(f"🔎 Conferência: {f.nome}", "\n\n".join(blocos))


@app_commands.command(name="ficha", description="A sua tela: atacar, testar, magias, itens e regras, só tocando")
async def cmd_ficha(it: discord.Interaction):
    view = telas.Tela(sys.modules[__name__], it, telas.Estado()).montar("ini")
    await it.response.send_message(view=view, ephemeral=True, allowed_mentions=telas.NINGUEM)


# Não vai mais para o Discord. Continua aqui porque a Mesa usa estas funções, e porque o registro antigo
# pode mandar /ficha ver, analisar, atualizar ou link até o novo ser feito (ficha_antiga).
grupo_ficha = app_commands.Group(name="ficha", description="A sua ficha (só você vê)")


async def ficha_antiga(it: discord.Interaction, opcao: dict) -> None:
    comando = grupo_ficha.get_command(opcao["name"])
    try:
        if it.guild_id != it.client.guild_id_da_mesa:
            raise app_commands.CheckFailure
        if not comando:
            return await cmd_ficha.callback(it)
        await comando.callback(it, **{o["name"]: o["value"] for o in opcao.get("options", [])})
    except Exception as erro:
        await explicar_erro(it, erro)


@grupo_ficha.command(name="ver", description="Mostra a sua ficha com os bônus calculados")
async def ficha_ver(it: discord.Interaction):
    await responder(it, "consulta", painel_ficha(minha_ficha(it)), True)


@grupo_ficha.command(name="analisar", description="Confere a sua ficha e aponta o que corrigir")
async def ficha_analisar(it: discord.Interaction):
    await responder(it, "analise", painel_analise(minha_ficha(it)), True)


async def ler_anexo(anexo: discord.Attachment) -> Ficha:
    if anexo.size > MAX_BYTES:
        raise ErroDeFicha("Arquivo grande demais para ser uma ficha.")
    f = Ficha.de_bytes(await anexo.read())
    ensaiar(f)
    return f


def novidades(antes: Ficha, nova: Ficha) -> str:
    """O que mudou de uma versão para a outra, em poucas linhas."""
    if antes.c == nova.c:
        return "Nada mudou desde a última vez."

    def pv(f):
        return f"{inteiro((f.combate.get('hitPoints') or {}).get('current'))}/{f.pv_maximo}"

    def moedas(f):
        return ", ".join(f"{n} {m}" for m, n in f.moedas.items()) or "nenhuma"

    def itens(f):
        return Counter({traducao.item(i["name"]): inteiro(i.get("quantity"), 1) for i in f.itens})
    linhas = [f"• {nome}: {a} → {b}" for nome, a, b in (("Nível", antes.nivel, nova.nivel), ("PV", pv(antes), pv(nova)),
                                                        ("Moedas", moedas(antes), moedas(nova))) if a != b]
    for sinal, lista in (("Entrou", itens(nova) - itens(antes)), ("Saiu", itens(antes) - itens(nova))):
        if lista:
            linhas.append(f"• {sinal}: " + ", ".join(f"{n}x {i}" if n > 1 else i for i, n in lista.items()))
    return ("\n".join(linhas) or "Mudaram outros detalhes da ficha.")[:1500]


async def buscar_pelo_link(it: discord.Interaction, chave: str, url: str) -> tuple[str, discord.Embed]:
    """Baixa, confere e troca a ficha. Qualquer erro deixa a ficha atual valendo."""
    nova = await link.baixar(url)
    antes = arquivo.fichas[chave]
    if normalizar(nova.nome) != chave:
        raise ErroDeFicha(f"Esse link é da ficha de **{nova.nome[:80]}**, e aqui o personagem é **{antes.nome}**. "
                          "Se o nome mudou no Ice5e, avise o Mestre.")
    ensaiar(nova)
    if not nova.exportada:
        raise ErroDeFicha("O Ice5e mandou a ficha sem data. Continuo com a anterior.")
    if nova.exportada < antes.exportada:  # duas buscas juntas podem chegar fora de ordem
        return "Já tenho uma versão mais nova que essa.", painel_analise(antes)
    if nova.c != antes.c:
        arquivo.salvar(nova)
        anotar_troca(nova, "Buscada pelo link de dados", it)
    else:
        nova.versao = antes.versao  # os espaços de magia já gastos continuam gastos
        arquivo.fichas[chave] = nova  # igual, mas com a data de agora; não enche o disco de versões repetidas
    return novidades(antes, nova), painel_analise(nova)


async def cadastrar_link(it: discord.Interaction, f: Ficha, endereco: str) -> None:
    url = link.limpar(endereco)
    await it.response.defer(ephemeral=True)
    chave = normalizar(f.nome)
    texto, analise = await buscar_pelo_link(it, chave, url)
    links.guardar(chave, url)
    anotar(it, "ficha", f"Link de dados: {f.nome}", "Link cadastrado.", f)
    await it.followup.send(f"🔗 Link de **{f.nome}** guardado. Mudou algo no Ice5e? Use `/ficha` > **Ficha** > **Atualizar**, e eu busco na hora.\n{texto}",
                           embed=analise, ephemeral=True)


@grupo_ficha.command(name="link", description="Cadastra o link de dados do Ice5e, para eu buscar a sua ficha sozinho")
@app_commands.describe(endereco="No Ice5e: Compartilhar > Avançado > Link de dados. Só você vê")
async def ficha_link(it: discord.Interaction, endereco: str):
    await cadastrar_link(it, minha_ficha(it), endereco)


@grupo_ficha.command(name="atualizar", description="Mudou a ficha no Ice5e? Busco a versão nova")
async def ficha_atualizar(it: discord.Interaction):
    f = minha_ficha(it)
    chave = normalizar(f.nome)
    url = links.de(chave)
    if not url:
        await it.response.send_message(
            f"Ainda não tenho o link de dados de **{f.nome}**. É uma vez só:\n"
            "1. No Ice5e, abra a sua ficha > **Compartilhar** > **Avançado** e ligue o **Link de dados** (Data link).\n"
            "2. Copie o endereço e cole em `/ficha` > **Ficha** > **Link do Ice5e**. Não poste no canal: quem tem o link lê a sua ficha.\n"
            f"-# A versão que tenho é de {hora(f.exportada)}.", ephemeral=True)
        return
    await it.response.defer(ephemeral=True)
    try:
        texto, analise = await buscar_pelo_link(it, chave, url)
    except link.ErroDeLink as e:
        anotar(it, "ficha", f"Link não funcionou: {f.nome}", str(e), f)
        await it.followup.send(f"⚠️ {e}\nContinuo com a ficha de {hora(f.exportada)}.", ephemeral=True)
        return
    await it.followup.send(f"✅ **{f.nome}**, direto do Ice5e:\n{texto}", embed=analise, ephemeral=True)


def peso(lb: float) -> str:
    return f"{lb:g} lb ({lb * 0.45:.1f} kg)".replace(".", ",")


@app_commands.command(name="inventario", description="Seus itens, moedas e peso (só você vê)")
@app_commands.describe(filtro="Mostra só itens com esse texto no nome")
async def cmd_inventario(it: discord.Interaction, filtro: str = ""):
    await responder(it, "consulta", painel_inventario(minha_ficha(it), filtro), True)


def painel_inventario(f: Ficha, filtro: str = "") -> discord.Embed:
    linhas = []
    for i in f.itens:
        nome = traducao.item(i["name"])
        if normalizar(filtro) not in normalizar(f"{nome} {i['name']}"):
            continue
        marcas = " · equipado" * bool(i.get("equipped")) + " · sintonizado" * bool(i.get("attuned"))
        linhas.append(f"• {nome} ×{i.get('quantity', 1)}{marcas}")
        if filtro and i.get("description"):
            linhas.append(f"> {traducao.descricao(i['description'])[:500]}")
        if filtro and i.get("notes"):
            linhas.append(f"> {str(i['notes'])[:500]}")
    tesouro = str((f.c.get("personality") or {}).get("treasure") or "").splitlines()
    tesouro = [t.strip()[:300] for t in tesouro if t.strip() and normalizar(filtro) in normalizar(t)]
    if tesouro:
        linhas += ["", "**Tesouro anotado na ficha** (texto, não entra no peso)", *tesouro]
    moedas = ", ".join(f"{v} {k}" for k, v in f.moedas.items()) or "nenhuma"
    topo = f"**Moedas:** {moedas}\n**Peso dos itens:** {peso(f.peso)} de {peso(f.capacidade)}\n\n"
    return painel(f"💰 {f.nome}", topo + ("\n".join(linhas) or "Nenhum item."))


def ensaiar(f: Ficha) -> None:
    """Usa a ficha em tudo antes de aceitar: se o Ice5e mudar o formato, a mesa continua com a ficha anterior."""
    try:
        for e in (painel_ficha(f), painel_analise(f), painel_inventario(f), painel_inventario(f, "a")):
            if len(e) > 6000 or any(len(c.value) > 1024 for c in e.fields):
                raise ValueError("quadro grande demais")
        for a in f.armas:
            f.ataque(a, True, True), f.quantidade(a), normalizar(a.get("properties")), traducao.item(a["name"])[:100]
        for k in ATRIBUTOS:
            f.salvaguarda(k), f.teste_atributo(k)
        f.iniciativa, f.sortudo, f.desvantagem_furtividade, f.escudo_equipado, f.magias_de_ataque
    except Exception as erro:
        log.warning("Ficha recusada no ensaio: %s", f.nome, exc_info=erro)
        raise ErroDeFicha(f"A ficha de {f.nome} veio num formato que não sei ler. Continuo com a anterior.") from None
    niveis = [inteiro(k["level"]) for k in f.classes if k.get("level") is not None]
    if any(not 1 <= n <= 20 for n in niveis) or f.nivel > 20:  # bônus e dados sairiam sem sentido
        raise ErroDeFicha(f"A ficha de {f.nome} diz um nível que não existe: ele vai de 1 a 20. Corrija no Ice5e. Continuo com a anterior.")


# --- regras ---------------------------------------------------------------
# aparecem antes de digitar qualquer coisa
ASSUNTOS_COMUNS = ("ações em combate", "ataque de oportunidade", "vantagem e desvantagem", "agarrar", "esconder",
                   "teste de morte", "descanso curto", "descanso longo", "concentração", "cobertura")


@app_commands.command(name="regra", description="Consulta uma regra, condição, magia ou equipamento (D&D 5e, 2014)")
@app_commands.describe(busca="Ex.: agarrar, caído, bola de fogo, quem pode usar besta", publico="Mostrar para todos")
@app_commands.autocomplete(busca=completar_regra)
async def cmd_regra(it: discord.Interaction, busca: str, publico: bool = False):
    await responder_regra(it, busca, publico)


# sem este, quem digita no plural fica esperando: o Discord não avisa que o comando não existe
@app_commands.command(name="regras", description="O mesmo que /regra")
@app_commands.describe(busca="Ex.: agarrar, caído, bola de fogo, quem pode usar besta", publico="Mostrar para todos")
@app_commands.autocomplete(busca=completar_regra)
async def cmd_regras(it: discord.Interaction, busca: str, publico: bool = False):
    await responder_regra(it, busca, publico)


def painel_regra(busca: str) -> discord.Embed | None:
    if re.fullmatch(r"#\d{1,5}", busca, re.ASCII) and int(busca[1:]) < len(regras.entradas):
        achados = [int(busca[1:])]
    else:
        achados = regras.buscar(busca, 6)
    if not achados:
        return None
    e = regras.entradas[achados[0]]
    p = painel(f"📖 {regras.rotulo(e)}", limpo(e["texto"]))
    if len(achados) > 1:
        p.add_field(name="Veja também", value="\n".join(regras.rotulo(regras.entradas[i]) for i in achados[1:]))
    livro = f"Livro do Jogador: PDF {', '.join(map(str, e['pdf']))} · " if e["pdf"] else ""
    origem = {"notion": "Resumo do Mestre", "banco": "Resumo em português" + ("" if e["pdf"] else f" · {e.get('fonte', '')}")
              }.get(e["origem"], "Traduzido do SRD 5.1 (2014), Wizards of the Coast, CC-BY-4.0")
    p.set_footer(text=livro + origem)
    return p


async def responder_regra(it: discord.Interaction, busca: str, publico: bool) -> None:
    p = painel_regra(busca)
    if not p:
        await it.response.send_message(
            "Não encontrei. Tente com outras palavras. A minha base não tem o livro inteiro, "
            "então isso não quer dizer que a regra não existe: na dúvida, pergunte ao Mestre.", ephemeral=True)
        anotar(it, "consulta", "📖 Não encontrei", busca[:200])
        return
    await it.response.send_message(embed=p, ephemeral=not publico)
    anotar(it, "consulta", p.title, "")


# --- mestre ---------------------------------------------------------------
class GrupoMestre(app_commands.Group):
    async def interaction_check(self, it: discord.Interaction) -> bool:
        if not it.permissions.manage_guild:
            raise app_commands.MissingPermissions(["manage_guild"])
        return True


grupo_mestre = GrupoMestre(name="mestre", description="Só para o Mestre",
                           default_permissions=discord.Permissions(manage_guild=True))


# --- combate ---------------------------------------------------------------
def fichas_da_mesa() -> dict[str, Ficha]:
    ligadas = set(arquivo.vinculos.values())
    return {k: f for k, f in arquivo.fichas.items() if k in ligadas}


def versoes() -> dict[str, str]:
    return {k: f.versao for k, f in arquivo.fichas.items()}


def abrir_combate(todos: list[str] | None = None) -> None:
    combate.abrir(list(fichas_da_mesa()) if todos is None else todos, versoes())


def no_combate() -> dict[str, Ficha]:
    return {k: f for k, f in fichas_da_mesa().items() if k in combate.jogadores}


def rolar_combate(vantagem: int = 0) -> discord.Embed:
    """Rola só quem ainda não rolou e devolve a ordem de todos."""
    dentro = no_combate()
    if not dentro and not combate.monstros:
        raise ErroDeFicha("Ninguém no combate ainda. Escolha no `/combate`.")
    for k, f in dentro.items():
        if k not in combate.rolados:
            r, detalhe = rolar_iniciativa(f, vantagem)
            combate.rolados[k] = [r.total, detalhe]
    for m in combate.monstros:
        if m["total"] is None:
            m["total"] = rolar_d20(m["bonus"]).total
    combate.rolado = True
    combate.gravar()
    return painel_da_ordem([(o["total"], (joga := o["quem"][0] == "j"), o["nome"], combate.rolados[o["quem"][2:]][1] if joga else "")
                            for o in ordem_do_combate()], {o["total"] for o in ordem_do_combate() if o["quem"] in combate.frente})


def empates_abertos() -> list[list[str]]:
    """Os empates que o Mestre ainda não decidiu."""
    iguais = {}
    for o in ordem_do_combate():
        iguais.setdefault(o["total"], []).append(o)
    return [[o["nome"] for o in g] for g in iguais.values() if len(g) > 1 and not any(o["quem"] in combate.frente for o in g)]


def ordem_do_combate() -> list[dict]:
    """Quem já rolou, na ordem de jogar. No empate, vale quem o Mestre pôs na frente."""
    ordem = [{"quem": f"j:{k}", "nome": f.nome, "total": combate.rolados[k][0], "caiu": False}  # com 0 PV, quem joga ainda testa contra a morte
             for k, f in no_combate().items() if k in combate.rolados]
    ordem += [{"quem": f"m:{m['nome']}", "nome": m["nome"], "total": m["total"], "caiu": bool(m.get("pv")) and not any(m["pv"])}
              for m in combate.monstros if m["total"] is not None]
    frente = {q: i for i, q in enumerate(combate.frente)}
    return sorted(ordem, key=lambda o: (-o["total"], frente.get(o["quem"], len(frente))))


def painel_da_vez() -> discord.Embed:
    """Vai para a mesa: só nomes, sem número nenhum."""
    ordem = ordem_do_combate()
    onde = next(i for i, o in enumerate(ordem) if o["quem"] == combate.vez)
    depois = next((o["nome"] for o in ordem[onde + 1:] + ordem[:onde] if not o["caiu"]), "")
    return painel(f"▶️ Vez de {ordem[onde]['nome']}", f"Rodada {combate.rodada}" + (f" · depois: {depois}" if depois else ""))


async def iniciativa_do_combate(it: discord.Interaction, vantagem: int) -> None:
    if not combate.aberto:
        raise ErroDeFicha("Não há combate montado. Comece pelo `/combate`.")
    ja = combate.rolado
    await responder(it, "rolagem", rolar_combate(vantagem), False)
    if ja:
        await it.followup.send("Quem já tinha rolado ficou com o mesmo número; só rolou quem faltava.\n"
                               "• Para passar os turnos: `/combate` e o botão **Próximo**.\n"
                               "• Para rolar tudo de novo: `/combate`, **Encerrar**, e monte outro.", ephemeral=True)


def escolher_jogadores(chaves: list[str]) -> None:
    abrir_combate([])
    antes = ordem_do_combate()
    sairam = [f.nome for k, f in no_combate().items() if k not in chaves]
    combate.escolher(chaves, " e ".join(sairam) if len(sairam) < 3 else f"{len(sairam)} jogadores")
    combate.acertar_a_vez(antes, ordem_do_combate())


def painel_combate() -> discord.Embed:
    agora = next((o["nome"] for o in ordem_do_combate() if o["quem"] == combate.vez), "")
    linhas = [f"▶️ **Vez de {agora}** · rodada {combate.rodada}", ""] * bool(agora) + ["**Jogadores**"]
    linhas += [f"• {f.nome}" + (f": {combate.rolados[k][0]}" if k in combate.rolados else " (falta rolar)" if combate.rolado else "")
               for k, f in no_combate().items()] or ["Ninguém."]
    linhas += ["", "**Monstros**"]
    linhas += [f"• {m['nome']} {com_sinal(m['bonus'])} ({m['de']})" + (f": {m['total']}" if m["total"] is not None else "")
               for m in combate.monstros] or ["Nenhum."]
    p = painel("⚔️ Combate", "\n".join(linhas))
    p.set_footer(text="Só você vê este painel. Tudo pronto? Use o botão ou /iniciativa quem: Combate.")
    return p


async def mostrar_mudanca(it: discord.Interaction, aviso: str, publicar: bool) -> None:
    """Atualiza o painel, se a mudança veio dele, e manda a ordem nova para a mesa."""
    ordem = rolar_combate() if publicar else None
    do_painel = getattr(it, "message", None) is not None
    if do_painel:
        await it.response.edit_message(embed=painel_combate(), view=PainelCombate())
        if ordem:
            await it.followup.send(embed=ordem)
    elif ordem:
        await it.response.send_message(embed=ordem)
        await it.followup.send(aviso, ephemeral=True)
    else:
        await it.response.send_message(aviso, ephemeral=True)
    if ordem:
        anotar(it, "rolagem", ordem.title, ordem.description)


async def tirar_monstro(it: discord.Interaction, qual: str) -> None:
    antes = ordem_do_combate()
    nome = combate.remover(qual)
    combate.acertar_a_vez(antes, ordem_do_combate())
    await mostrar_mudanca(it, f"**{nome}** saiu do combate.", combate.rolado and bool(no_combate() or combate.monstros))


async def entrar_monstros(it: discord.Interaction, quais: str) -> None:
    novos = ler_inimigos(quais, disfarce=True)
    abrir_combate()
    nomes = combate.adicionar(novos)
    usei = "; ".join(f"**{m['nome']}** {com_sinal(m['bonus'])} ({m['de']})" for m in combate.monstros if m["nome"] in nomes)
    await mostrar_mudanca(it, f"Entraram: {usei}."[:1900], combate.rolado)


class JanelaMonstros(discord.ui.Modal, title="Adicionar monstros"):
    quais = discord.ui.TextInput(custom_id="quais", label="Monstros, separados por vírgula", style=discord.TextStyle.paragraph, max_length=1000,
                                 placeholder="3 lobos, Capanga +2, Vulto = vampiro (todos veem só o nome antes do =)")

    def __init__(self):
        super().__init__(custom_id="monstros")  # nome fixo: quem recebe a resposta pode ser outra cópia do bot
        self.stop()

    async def on_submit(self, it: discord.Interaction) -> None:
        await entrar_monstros(it, self.quais.value)

    async def on_error(self, it: discord.Interaction, erro: Exception) -> None:
        if isinstance(erro, Conflito):
            raise erro  # clique() tenta de novo ou explica
        await explicar_erro(it, erro)


class PainelCombate(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        if mesa := list(fichas_da_mesa().items())[:25]:
            menu = discord.ui.Select(custom_id="jogadores", placeholder="Quais jogadores entram?", min_values=0, max_values=len(mesa), options=[
                discord.SelectOption(label=f.nome[:100], value=k[:100], default=k in combate.jogadores) for k, f in mesa])
            menu.callback = lambda it: self.escolher(it, menu.values)
            self.add_item(menu)
        if combate.monstros:
            tirar = discord.ui.Select(custom_id="tirar", placeholder="Tirar um monstro", options=[
                discord.SelectOption(label=m["nome"][:100], value=m["nome"][:100]) for m in combate.monstros])
            tirar.callback = lambda it: tirar_monstro(it, tirar.values[0])
            self.add_item(tirar)
        for chave, texto, cor, acao in (("adicionar", "Adicionar monstros", discord.ButtonStyle.primary, self.adicionar),
                                        ("rolar", "Rolar iniciativa", discord.ButtonStyle.success, self.rolar),
                                        *[("vez", "Próximo", discord.ButtonStyle.success, self.proximo)] * combate.rolado,
                                        ("encerrar", "Encerrar", discord.ButtonStyle.danger, self.encerrar)):
            botao = discord.ui.Button(label=texto, style=cor, custom_id=chave)
            botao.callback = acao
            self.add_item(botao)
        self.stop()  # parado, a biblioteca não guarda nem responde em dobro: quem responde é clique()

    async def escolher(self, it: discord.Interaction, chaves: list[str]) -> None:
        escolher_jogadores(chaves)
        await it.response.edit_message(embed=painel_combate(), view=PainelCombate())

    async def adicionar(self, it: discord.Interaction) -> None:
        await it.response.send_modal(JanelaMonstros())

    async def rolar(self, it: discord.Interaction) -> None:
        abrir_combate()
        await mostrar_mudanca(it, "Pronto.", True)

    async def proximo(self, it: discord.Interaction) -> None:
        combate.passar(ordem_do_combate(), 1)
        await it.response.edit_message(embed=painel_combate(), view=PainelCombate())
        await it.followup.send(embed=painel_da_vez())

    async def encerrar(self, it: discord.Interaction) -> None:
        combate.encerrar(versoes())
        await it.response.edit_message(embed=painel("⚔️ Combate encerrado", "Os PV e as condições dos jogadores ficaram guardados.\nPara montar outro, use `/combate`."), view=None)

    async def on_error(self, it: discord.Interaction, erro: Exception, item) -> None:
        if isinstance(erro, Conflito):
            raise erro
        await explicar_erro(it, erro)


@app_commands.command(name="combate", description="Só para o Mestre: monta o combate, com jogadores e monstros")
@app_commands.default_permissions(manage_guild=True)
@app_commands.checks.has_permissions(manage_guild=True)
async def cmd_combate(it: discord.Interaction):
    abrir_combate()
    await it.response.send_message(embed=painel_combate(), view=PainelCombate(), ephemeral=True)


grupo_monstro = GrupoMestre(name="monstro", description="Só para o Mestre: monstros no combate",
                            default_permissions=discord.Permissions(manage_guild=True))


async def completar_no_combate(it: discord.Interaction, atual: str):
    if not it.permissions.manage_guild:
        return []
    return [app_commands.Choice(name=m["nome"][:100], value=m["nome"][:100]) for m in combate.monstros if normalizar(atual) in normalizar(m["nome"])]


@grupo_monstro.command(name="adicionar", description="Coloca monstros no combate. Se já rolou, só os novos rolam")
async def monstro_adicionar(it: discord.Interaction):
    await it.response.send_modal(JanelaMonstros())


@grupo_monstro.command(name="remover", description="Tira um monstro do combate")
@app_commands.describe(qual="Nome do monstro no combate")
@app_commands.autocomplete(qual=completar_no_combate)
async def monstro_remover(it: discord.Interaction, qual: str):
    await tirar_monstro(it, qual)


def achar(personagem: str) -> Ficha:
    """Ficha pelo nome inteiro, ou por um pedaço dele que só um personagem tenha."""
    if f := arquivo.buscar(personagem):
        return f
    parte = normalizar(personagem)
    achadas = [f for k, f in arquivo.fichas.items() if parte and f" {parte}" in f" {k}"]
    if len(achadas) == 1:
        return achadas[0]
    if achadas:
        raise ErroDeFicha("Mais de um personagem tem esse nome: " + ", ".join(f.nome for f in achadas[:10]) + ".")
    raise ErroDeFicha("Não tenho ficha com esse nome. Escolha um da lista.")


@grupo_mestre.command(name="vincular", description="Liga um jogador ao personagem dele")
@app_commands.autocomplete(personagem=completar_personagem)
async def mestre_vincular(it: discord.Interaction, jogador: discord.Member, personagem: str):
    if getattr(jogador, "bot", False):
        raise ErroDeFicha("Esse é um bot. Escolha a pessoa que joga com o personagem.")
    f = achar(personagem)
    antes = next((u for u, k in arquivo.vinculos.items() if k == normalizar(f.nome)), None)
    outra = arquivo.do_jogador(jogador.id)
    arquivo.vincular(jogador.id, f.nome)
    texto = f"{jogador.mention} agora joga com **{f.nome}**."
    if antes and antes != str(jogador.id):
        texto += (f"\n⚠️ Antes era <@{antes}>, que ficou **sem ficha**. Se foi sem querer, use `/mestre vincular` de novo com "
                  "essa pessoa. Para só olhar uma ficha, use `/mestre ver`.")
    if outra and outra is not f:
        texto += f"\n⚠️ **{outra.nome}** ficou sem jogador."
    await it.response.send_message(texto, ephemeral=True)
    anotar(it, "mestre", f"Vínculo: {f.nome}", f"{getattr(jogador, 'display_name', jogador.id)} joga com {f.nome}.", f)


@grupo_mestre.command(name="link", description="Cadastra o link de dados do Ice5e de um personagem")
@app_commands.describe(endereco="O endereço que começa com https://sheet.ice5e.com/. Só você vê")
@app_commands.autocomplete(personagem=completar_personagem)
async def mestre_link(it: discord.Interaction, personagem: str, endereco: str):
    await cadastrar_link(it, achar(personagem), endereco)


@grupo_mestre.command(name="enviar", description="Reserva para quem não tem link: guarda a ficha exportada do Ice5e (JSON)")
async def mestre_enviar(it: discord.Interaction, arquivo_json: discord.Attachment):
    await it.response.defer(ephemeral=True)
    f = await ler_anexo(arquivo_json)
    antes = arquivo.buscar(f.nome)
    existia = arquivo.salvar(f)
    texto = f"Ficha de **{f.nome}** {'atualizada' if existia else 'guardada'}."
    if antes and f.exportada < antes.exportada:
        texto += (f"\n⚠️ Este arquivo é **mais antigo** ({hora(f.exportada)}) que a ficha que eu tinha ({hora(antes.exportada)}). "
                  "Se foi sem querer, exporte de novo do Ice5e e envie.")
    await it.followup.send(texto,
                           embed=painel_analise(f), ephemeral=True)
    anotar_troca(f, "Arquivo enviado pelo Mestre", it)


@grupo_mestre.command(name="fichas", description="Lista os personagens e quem joga com cada um")
async def mestre_fichas(it: discord.Interaction):
    dono = {k: u for u, k in arquivo.vinculos.items()}
    linhas = [f"• **{f.nome}** ({resumo(f)}): " + (f"<@{dono[k]}>" if k in dono else "sem jogador")
              + (" · 🔗" if links.de(k) else "")
              for k, f in arquivo.fichas.items()]
    await it.response.send_message(embed=painel("Fichas da mesa", "\n".join(linhas) or "Nenhuma ficha."), ephemeral=True)


@grupo_mestre.command(name="ver", description="Mostra a ficha de um personagem, sem mudar quem joga com ele")
@app_commands.autocomplete(personagem=completar_personagem)
async def mestre_ver(it: discord.Interaction, personagem: str):
    f = achar(personagem)
    await responder(it, "consulta", painel_ficha(f), True, f)


@grupo_mestre.command(name="analisar", description="Confere a ficha de um personagem")
@app_commands.autocomplete(personagem=completar_personagem)
async def mestre_analisar(it: discord.Interaction, personagem: str):
    f = achar(personagem)
    await responder(it, "analise", painel_analise(f), True, f)


async def completar_monstro(it: discord.Interaction, atual: str):
    if not it.permissions.manage_guild:
        return []
    return [app_commands.Choice(name=f"{m['nome']} ({m['en']}) · ND {m['nd']}"[:100], value=m["nome"]) for m in monstros.buscar(atual, 25)]


def endereco_do_painel() -> str:
    return f"<http://127.0.0.1:{painel_web.PORTA}>\n-# Só abre no computador em que o bot está ligado."


@grupo_mestre.command(name="painel", description="Abre a Mesa do Mestre no navegador. Só você vê o link")
async def mestre_painel(it: discord.Interaction):
    await it.response.send_message(f"🖥️ **Mesa do Mestre:** {endereco_do_painel()}", ephemeral=True)


def codigo_da_sala(novo: bool = False) -> str:
    raise ErroDeFicha("O Owlbear conversa com o bot da internet. Este, ligado no computador, não tem código de sala.")


def codigo_vale(codigo: str) -> bool:
    return False  # quem faz e confere os códigos é icebot/nuvem.py


def validade(codigo: str) -> str:
    return datetime.fromtimestamp(int(codigo.split(".")[0]), BRASILIA).strftime("%d/%m/%Y")


@grupo_mestre.command(name="owlbear", description="Código que liga a ordem do combate à sala do Owlbear. Só você vê")
@app_commands.describe(trocar="Faz um código novo, e o antigo para de valer")
async def mestre_owlbear(it: discord.Interaction, trocar: bool = False):
    codigo = codigo_da_sala(trocar)
    await it.response.send_message(
        ("O código antigo parou de valer. " if trocar else "") + f"🗺️ **Código da sala do Owlbear**, vale até {validade(codigo)}:\n```\n{codigo}\n```\n"
        "No Owlbear, abra **Ordem do combate** e cole. É uma vez só, e só você faz isso.\n"
        "-# Ele mostra a ordem do combate e mais nada: não abre a Mesa. Para cancelar, use `/mestre owlbear` com **trocar**.", ephemeral=True)
    if trocar:
        anotar(it, "mestre", "Código do Owlbear trocado", "O antigo parou de valer.")


@grupo_mestre.command(name="monstro", description="Ficha de um monstro do SRD 5.1 (2014). Só você vê")
@app_commands.describe(nome="Nome em português ou inglês, ou um filtro: nd 1/4 morto-vivo")
@app_commands.autocomplete(nome=completar_monstro)
async def mestre_monstro(it: discord.Interaction, nome: str):
    achados = monstros.buscar(nome, 6)
    if not achados:
        raise ErroDeFicha("Não achei esse monstro. Aqui só entram os do SRD 5.1, que é uma parte do Livro dos Monstros, e os que a mesa guardou. "
                          "Tente o nome em inglês ou um filtro, como `nd 1/4 morto-vivo`.")
    m, outros = achados[0], achados[1:]
    if normalizar(nome) in (normalizar(m["nome"]), normalizar(m["en"])):
        outros = []
    busca = "https://www.dndbeyond.com/monsters?filter-search=" + quote(re.split(r"[,(/]", m["en"])[0].strip())
    fonte = m.get("fonte") or f"SRD 5.1 (2014), CC-BY-4.0 · [Procurar no D&D Beyond](<{busca}>): lá, escolha a versão de 2014 (Legacy)."
    textos = partes(m["texto"] + f"\n\n-# {fonte}"
                    + (f"\n-# Não era esse? Parecidos: {', '.join(o['nome'] for o in outros)}." if outros else ""))
    titulo = f"👹 {m['nome']} ({m['en']})"
    await responder(it, "consulta", painel(titulo, textos[0]), True)
    for t in textos[1:]:
        await it.followup.send(embed=painel(f"{titulo}, continuação", t), ephemeral=True)


def quadro_historico(titulo: str, entradas: list[dict], com_nome: bool) -> discord.Embed:
    linhas = []
    for e in entradas:
        dia = str(e["quando"])
        cadeado = " 🔒" if e.get("secreto") else ""
        ice = " (Ice5e)" if e.get("origem") == "ice5e" and e["tipo"] == "rolagem" else ""  # importar_feed.py
        texto = str(e["texto"]).split("\n-# Não confiro")[0]  # o aviso fixo da conferência só ocuparia espaço
        texto = re.sub(r"(^|\n)(-# |# |> )", r"\1", texto)
        texto = re.sub(r"\s*\n+\s*", " · ", texto).strip()
        if e["tipo"] == "consulta":
            texto = "" if "encontrei" not in str(e["titulo"]) else texto
        quem = f" · {e['nome']}" if com_nome and e.get("nome") else ""
        linhas.append(f"`{dia[8:10]}/{dia[5:7]} {dia[11:16]}`{cadeado} **{e['titulo']}**{ice}{quem}"
                      + (f"\n{texto[:220]}" if texto else ""))
    usadas = []
    for l in linhas:  # corta em linha inteira, nunca no meio
        if sum(map(len, usadas)) + len(usadas) + len(l) > 3900:
            usadas.append("…")
            break
        usadas.append(l)
    return painel(titulo, "\n".join(usadas) or "Nada registrado ainda.")


ESCOLHA_TIPO = [app_commands.Choice(name=v, value=k) for k, v in TIPOS.items()]


@app_commands.command(name="historico", description="Suas últimas rolagens, análises e trocas de ficha (só você vê)")
@app_commands.describe(tipo="Mostra só um tipo", quantos="Quantos registros (até 30)")
@app_commands.choices(tipo=[c for c in ESCOLHA_TIPO if c.value != "mestre"])
async def cmd_historico(it: discord.Interaction, tipo: str = "", quantos: app_commands.Range[int, 1, 30] = 15):
    entradas = await asyncio.to_thread(historico.ler, quantos, usuario=it.user.id, tipo=tipo)
    await it.response.send_message(embed=quadro_historico("🕯️ Seu histórico", entradas, False), ephemeral=True)


@grupo_mestre.command(name="historico", description="O que foi rolado, analisado e trocado na mesa")
@app_commands.describe(personagem="Mostra só um personagem", tipo="Mostra só um tipo", quantos="Quantos registros (até 30)")
@app_commands.choices(tipo=ESCOLHA_TIPO)
@app_commands.autocomplete(personagem=completar_personagem)
async def mestre_historico(it: discord.Interaction, personagem: str = "", tipo: str = "",
                           quantos: app_commands.Range[int, 1, 30] = 15):
    if personagem and not arquivo.buscar(personagem):
        raise ErroDeFicha("Não tenho ficha com esse nome.")
    entradas = await asyncio.to_thread(historico.ler, quantos, ficha=normalizar(personagem), tipo=tipo)
    await it.response.send_message(embed=quadro_historico("🕯️ Histórico da mesa", entradas, True), ephemeral=True)


@app_commands.command(name="ajuda", description="O que eu sei fazer")
async def cmd_ajuda(it: discord.Interaction):
    await it.response.send_message(embed=painel("🧛 IceStrahdBot", (
        "**Comece por aqui:** `/ficha` abre a sua tela. Dali você ataca, testa, resiste, usa magias, vê itens e consulta regras, só tocando.\n\n"
        "**Atalhos para quem prefere digitar:** `/rolar`, `/teste`, `/salvaguarda`, `/ataque`, `/iniciativa`, `/morte`\n"
        "**Itens:** `/inventario`\n**Regras:** `/regra`\n**O que você já rolou:** `/historico`\n\n"
        "Mudou a ficha no Ice5e? `/ficha` > **Ficha** > **Atualizar**.\n"
        "Sobre a campanha, não conto nada. O que espera nas brumas, só o Mestre sabe. 🦇")), ephemeral=True)


def registrar(tree: app_commands.CommandTree) -> None:
    for c in (cmd_rolar, cmd_teste, cmd_salvaguarda, cmd_iniciativa, cmd_ataque, cmd_morte, cmd_ficha, cmd_inventario,
              cmd_regra, cmd_regras, cmd_historico, grupo_mestre, cmd_combate, grupo_monstro, cmd_ajuda):
        tree.add_command(c)


def travar(porta: int = 47115) -> socket.socket:
    """Duas cópias ligadas responderiam em dobro. A porta fica presa enquanto o bot viver, e se solta sozinha se ele cair."""
    s = socket.socket()
    try:
        s.bind(("127.0.0.1", porta))
    except OSError:
        s.close()
        sys.exit("O bot já está ligado neste computador. Desligue a outra cópia antes.")
    return s


def main() -> None:
    load_dotenv(RAIZ / ".env", encoding="utf-8-sig")
    token, guild = os.getenv("DISCORD_TOKEN", "").strip(), os.getenv("GUILD_ID", "").strip()
    if not token or not guild.isdecimal():
        sys.exit("Preencha DISCORD_TOKEN e GUILD_ID (só números) no arquivo .env, salve e rode de novo.")
    trava = travar()  # noqa: F841 (guardada para não soltar a porta)
    for problema in arquivo.problemas:
        print("Ficha ignorada:", problema)
    for assunto in ASSUNTOS_COMUNS:
        regras.buscar(assunto)  # deixa pronta a lista que o /regra mostra ao abrir
    try:
        Bot(int(guild)).run(token, root_logger=True)
    except discord.LoginFailure:
        sys.exit("O Discord recusou o token. Gere outro em Bot > Reset Token e cole no .env.")
    except discord.Forbidden:
        sys.exit("O bot não está no servidor do GUILD_ID. Confira o ID e o convite (bot + applications.commands).")


if __name__ == "__main__":
    main()
