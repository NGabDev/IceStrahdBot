"""IceStrahdBot: fichas, dados, regras e inventário para os jogadores. Ligue com: python bot.py"""
import logging
import os
import re
import sys
from pathlib import Path

import discord
from discord import app_commands
from dotenv import load_dotenv

from icebot import traducao
from icebot.analise import NAO_CONFERIDO, analisar
from icebot.dados import ErroDeDado, rolar, rolar_d20
from icebot.fichas import ATRIBUTOS, MAX_BYTES, PERICIAS, Arquivo, ErroDeFicha, Ficha, com_sinal, normalizar
from icebot.regras import Regras

RAIZ = Path(__file__).resolve().parent
ROXO = 0x8A12FF
log = logging.getLogger("icestrahdbot")

arquivo = Arquivo(RAIZ / "fichas", RAIZ / "dados" / "vinculos.json")
regras = Regras(RAIZ / "dados" / "regras.json", RAIZ / "dados" / "regras_notion.json",
                RAIZ / "dados" / "regras_banco.json")

VANTAGEM = [app_commands.Choice(name="Vantagem", value=1), app_commands.Choice(name="Desvantagem", value=-1)]
TESTES = {f"p:{k}": nome for k, (nome, _) in PERICIAS.items()} | {f"a:{k}": f"{v} (atributo)" for k, v in ATRIBUTOS.items()}


class Arvore(app_commands.CommandTree):
    async def interaction_check(self, it: discord.Interaction) -> bool:
        # as fichas são desta mesa: fora do servidor dela o bot não responde
        return it.guild_id == self.client.guild_id_da_mesa

    async def on_error(self, it: discord.Interaction, erro: app_commands.AppCommandError) -> None:
        original = getattr(erro, "original", erro)
        if isinstance(original, (ErroDeFicha, ErroDeDado)):
            texto = str(original)
        elif isinstance(erro, app_commands.MissingPermissions):
            texto = "Só o Mestre pode usar esse comando."
        elif isinstance(erro, app_commands.CheckFailure):
            texto = "Só funciono no servidor da mesa."
        else:
            log.error("Erro em /%s", it.command.qualified_name if it.command else "?", exc_info=original)
            texto = "Algo deu errado aqui. Avise o Mestre."
        enviar = it.followup.send if it.response.is_done() else it.response.send_message
        await enviar(texto, ephemeral=True)


class Bot(discord.Client):
    def __init__(self, guild_id: int):
        super().__init__(intents=discord.Intents(guilds=True), allowed_mentions=discord.AllowedMentions.none())
        self.guild_id_da_mesa = guild_id
        self.tree = Arvore(self)
        registrar(self.tree)

    async def setup_hook(self) -> None:
        servidor = discord.Object(self.guild_id_da_mesa)
        self.tree.copy_global_to(guild=servidor)
        await self.tree.sync(guild=servidor)

    async def on_ready(self) -> None:
        log.info("Ligado como %s, com %d fichas.", self.user, len(arquivo.fichas))


def minha_ficha(it: discord.Interaction) -> Ficha:
    ficha = arquivo.do_jogador(it.user.id)
    if not ficha:
        raise ErroDeFicha("Você ainda não tem ficha ligada a você. Peça ao Mestre para usar `/mestre vincular`.")
    return ficha


def painel(titulo: str, texto: str = "") -> discord.Embed:
    if len(texto) > 4000:
        texto = texto[:3990] + "\n…"
    return discord.Embed(title=titulo[:250], description=texto, color=ROXO)


def somar_vantagem(escolhida: int, *desvantagens: bool) -> int:
    """Vantagem e desvantagem juntas se anulam."""
    return (escolhida > 0) - (escolhida < 0 or any(desvantagens))


async def rolar_teste(it, ficha: Ficha, titulo: str, bonus: int, vantagem: int, secreto: bool, nota: str = ""):
    r = rolar_d20(bonus, vantagem, ficha.sortudo)
    texto = f"# {r.total}\n{r.detalhe}"
    if nota:
        texto += f"\n-# {nota}"
    await it.response.send_message(embed=painel(f"🎲 {ficha.nome}: {titulo}", texto), ephemeral=secreto)


async def completar_arma(it: discord.Interaction, atual: str):
    ficha = arquivo.do_jogador(it.user.id)
    if not ficha:
        return []
    nomes = [a["name"] for a in ficha.armas] + (["Ataque mágico"] if ficha.conjuracao else [])
    return [app_commands.Choice(name=traducao.item(n)[:100], value=n[:100]) for n in dict.fromkeys(nomes)
            if normalizar(atual) in normalizar(f"{traducao.item(n)} {n}")][:25]


async def completar_teste(it: discord.Interaction, atual: str):
    return [app_commands.Choice(name=n, value=k) for k, n in TESTES.items() if normalizar(atual) in normalizar(n)][:25]


async def completar_regra(it: discord.Interaction, atual: str):
    return [app_commands.Choice(name=regras.rotulo(regras.entradas[i]), value=f"#{i}") for i in regras.buscar(atual)]


async def completar_personagem(it: discord.Interaction, atual: str):
    if not it.permissions.manage_guild:
        return []
    return [app_commands.Choice(name=f.nome, value=f.nome) for f in arquivo.fichas.values()
            if normalizar(atual) in normalizar(f.nome)][:25]


# --- dados ---------------------------------------------------------------
@app_commands.command(name="rolar", description="Rola dados, como 2d6+3 ou 4d6k3")
@app_commands.describe(dados="Ex.: 1d20+5, 8d6, 4d6k3 (fica com os 3 maiores)", secreto="Só você vê")
async def cmd_rolar(it: discord.Interaction, dados: str, secreto: bool = False):
    r = rolar(dados)
    await it.response.send_message(embed=painel(f"🎲 {dados[:100]}", f"# {r.total}\n{r.detalhe}"), ephemeral=secreto)


@app_commands.command(name="teste", description="Teste de perícia ou atributo com o bônus da sua ficha")
@app_commands.describe(qual="Perícia ou atributo", secreto="Só você vê")
@app_commands.choices(vantagem=VANTAGEM)
@app_commands.autocomplete(qual=completar_teste)
async def cmd_teste(it: discord.Interaction, qual: str, vantagem: int = 0, secreto: bool = False):
    ficha = minha_ficha(it)
    if qual not in TESTES:  # digitou sem escolher da lista
        qual = next((k for k, n in TESTES.items() if normalizar(n.split(" (")[0]) == normalizar(qual)), "")
    if not qual:
        raise ErroDeFicha("Escolha a perícia ou o atributo na lista.")
    tipo, chave = qual.split(":")
    armadura = chave == "stealth" and ficha.desvantagem_furtividade
    notas = ["desvantagem pela armadura"] * armadura + ["desvantagem por exaustão"] * (ficha.exaustao >= 1)
    bonus = ficha.pericia(chave) if tipo == "p" else ficha.teste_atributo(chave)
    await rolar_teste(it, ficha, TESTES[qual], bonus, somar_vantagem(vantagem, armadura, ficha.exaustao >= 1),
                      secreto, ", ".join(notas))


@app_commands.command(name="salvaguarda", description="Teste de resistência com o bônus da sua ficha")
@app_commands.describe(secreto="Só você vê")
@app_commands.choices(atributo=[app_commands.Choice(name=v, value=k) for k, v in ATRIBUTOS.items()], vantagem=VANTAGEM)
async def cmd_salvaguarda(it: discord.Interaction, atributo: str, vantagem: int = 0, secreto: bool = False):
    ficha = minha_ficha(it)
    exausto = ficha.exaustao >= 3
    await rolar_teste(it, ficha, f"Salvaguarda de {ATRIBUTOS[atributo]}", ficha.salvaguarda(atributo),
                      somar_vantagem(vantagem, exausto), secreto, "desvantagem por exaustão" if exausto else "")


@app_commands.command(name="iniciativa", description="Rola a sua iniciativa")
@app_commands.choices(vantagem=VANTAGEM)
async def cmd_iniciativa(it: discord.Interaction, vantagem: int = 0):
    ficha = minha_ficha(it)
    exausto = ficha.exaustao >= 1
    await rolar_teste(it, ficha, "Iniciativa", ficha.iniciativa, somar_vantagem(vantagem, exausto), False,
                      "desvantagem por exaustão" if exausto else "")


@app_commands.command(name="ataque", description="Ataca com uma arma da sua ficha: acerto e dano")
@app_commands.describe(arma="Arma da ficha", duas_maos="Usar arma versátil com as duas mãos",
                       dano_extra="Dados a somar no dano, ex.: 1d6", secreto="Só você vê")
@app_commands.choices(vantagem=VANTAGEM)
@app_commands.autocomplete(arma=completar_arma)
async def cmd_ataque(it: discord.Interaction, arma: str, vantagem: int = 0, duas_maos: bool = False,
                     dano_extra: str = "", secreto: bool = False):
    ficha = minha_ficha(it)
    exausto = ficha.exaustao >= 3
    vantagem = somar_vantagem(vantagem, exausto)
    dano, tipo = None, ""
    if normalizar(arma) == "ataque magico" and ficha.conjuracao:
        bonus = ficha.conjuracao[0]
    else:
        dados_arma = ficha.arma(arma) or next(
            (a for a in ficha.armas if normalizar(traducao.item(a["name"])) == normalizar(arma)), None)
        if not dados_arma:
            raise ErroDeFicha("Essa arma não está na sua ficha. Escolha uma da lista.")
        bonus, dano = ficha.ataque(dados_arma, duas_maos)
        arma, tipo = traducao.item(dados_arma["name"]), traducao.dano(dados_arma.get("damageType"))
    if dano_extra:
        dano = f"{dano}+{dano_extra.lstrip('+ ')}" if dano else dano_extra
    r = rolar_d20(bonus, vantagem, ficha.sortudo)
    linhas = [f"**Acerto: {r.total}**" + (" 💥 CRÍTICO" if r.critico else " 💀 1 natural, erra" if r.falha_critica else ""),
              f"-# {r.detalhe}" + (" (desvantagem por exaustão)" if exausto else "")]
    if dano and not r.falha_critica:
        d = rolar(dano, critico=r.critico)
        linhas += [f"**Dano: {max(0, d.total)}**{f' de {tipo}' if tipo else ''}", f"-# {d.detalhe}"]
    await it.response.send_message(embed=painel(f"⚔️ {ficha.nome}: {arma}", "\n".join(linhas)), ephemeral=secreto)


# --- ficha ----------------------------------------------------------------
def resumo(f: Ficha) -> str:
    classes = " / ".join(f"{traducao.classe(k.get('name'))} {k.get('level')}" for k in f.classes)
    return f"{traducao.especie(f.c['details'].get('species'))} · {classes or '?'}"


def painel_ficha(f: Ficha) -> discord.Embed:
    e = painel(f"📜 {f.nome}", resumo(f))
    pv = f.combate.get("hitPoints") or {}
    e.add_field(name="Combate", inline=False, value=(
        f"PV {pv.get('current')}/{pv.get('maximum')} · CA {f.combate.get('armorClass')} · "
        f"Iniciativa {com_sinal(f.iniciativa)} · Proficiência {com_sinal(f.proficiencia)}"
        + (f"\nMagia: ataque {com_sinal(f.conjuracao[0])}, CD {f.conjuracao[1]}" if f.conjuracao else "")))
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
    e.add_field(name="Armas", value=("\n".join(armas) or "Nenhuma")[:1024], inline=False)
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


grupo_ficha = app_commands.Group(name="ficha", description="A sua ficha (só você vê)")


@grupo_ficha.command(name="ver", description="Mostra a sua ficha com os bônus calculados")
async def ficha_ver(it: discord.Interaction):
    await it.response.send_message(embed=painel_ficha(minha_ficha(it)), ephemeral=True)


@grupo_ficha.command(name="analisar", description="Confere a sua ficha e aponta o que corrigir")
async def ficha_analisar(it: discord.Interaction):
    await it.response.send_message(embed=painel_analise(minha_ficha(it)), ephemeral=True)


async def ler_anexo(anexo: discord.Attachment) -> Ficha:
    if anexo.size > MAX_BYTES:
        raise ErroDeFicha("Arquivo grande demais para ser uma ficha.")
    return Ficha.de_bytes(await anexo.read())


@grupo_ficha.command(name="atualizar", description="Troca a sua ficha por uma versão nova (JSON do Ice5e)")
@app_commands.describe(arquivo_json="Ice5e > Exportar > Exportar JSON do ICE")
async def ficha_atualizar(it: discord.Interaction, arquivo_json: discord.Attachment):
    atual = minha_ficha(it)
    await it.response.defer(ephemeral=True)
    nova = await ler_anexo(arquivo_json)
    if normalizar(nova.nome) != normalizar(atual.nome):
        raise ErroDeFicha(f"Essa ficha é de {nova.nome}, e a sua é {atual.nome}. Se mudou o nome, fale com o Mestre.")
    arquivo.salvar(nova)
    await it.followup.send("Ficha atualizada.", embed=painel_analise(nova), ephemeral=True)


def peso(lb: float) -> str:
    return f"{lb:g} lb ({lb * 0.45:.1f} kg)".replace(".", ",")


@app_commands.command(name="inventario", description="Seus itens, moedas e peso (só você vê)")
@app_commands.describe(filtro="Mostra só itens com esse texto no nome")
async def cmd_inventario(it: discord.Interaction, filtro: str = ""):
    f = minha_ficha(it)
    linhas = []
    for i in f.itens:
        nome = traducao.item(i["name"])
        if normalizar(filtro) not in normalizar(f"{nome} {i['name']}"):
            continue
        marcas = " · equipado" * bool(i.get("equipped")) + " · sintonizado" * bool(i.get("attuned"))
        linhas.append(f"• {nome} ×{i.get('quantity', 1)}{marcas}")
        if filtro and i.get("description"):
            linhas.append(f"> {traducao.descricao(i['description'])[:500]}")
    moedas = ", ".join(f"{v} {k}" for k, v in f.moedas.items()) or "nenhuma"
    topo = f"**Moedas:** {moedas}\n**Peso dos itens:** {peso(f.peso)}\n\n"
    await it.response.send_message(embed=painel(f"💰 {f.nome}", topo + ("\n".join(linhas) or "Nenhum item.")), ephemeral=True)


# --- regras ---------------------------------------------------------------
@app_commands.command(name="regra", description="Consulta uma regra, condição, magia ou equipamento (D&D 5e, 2014)")
@app_commands.describe(busca="Ex.: agarrar, caído, bola de fogo, quem pode usar besta", publico="Mostrar para todos")
@app_commands.autocomplete(busca=completar_regra)
async def cmd_regra(it: discord.Interaction, busca: str, publico: bool = False):
    if re.fullmatch(r"#\d{1,5}", busca, re.ASCII) and int(busca[1:]) < len(regras.entradas):
        achados = [int(busca[1:])]
    else:
        achados = regras.buscar(busca, 6)
    if not achados:
        await it.response.send_message(
            "Não encontrei. Tente o nome em inglês. A minha base não tem o livro inteiro, "
            "então isso não quer dizer que a regra não existe: na dúvida, pergunte ao Mestre.", ephemeral=True)
        return
    e = regras.entradas[achados[0]]
    p = painel(f"📖 {regras.rotulo(e)}", e["texto"])
    if len(achados) > 1:
        p.add_field(name="Veja também", value="\n".join(regras.rotulo(regras.entradas[i]) for i in achados[1:]))
    livro = f"Livro do Jogador: PDF {', '.join(map(str, e['pdf']))} · " if e["pdf"] else ""
    origem = {"notion": "Resumo do Mestre", "banco": "Resumo em português" + ("" if e["pdf"] else f" · {e.get('fonte', '')}")
              }.get(e.get("origem"), "SRD 5.1 (2014), Wizards of the Coast, CC-BY-4.0")
    p.set_footer(text=livro + origem)
    await it.response.send_message(embed=p, ephemeral=not publico)


# --- mestre ---------------------------------------------------------------
class GrupoMestre(app_commands.Group):
    async def interaction_check(self, it: discord.Interaction) -> bool:
        if not it.permissions.manage_guild:
            raise app_commands.MissingPermissions(["manage_guild"])
        return True


grupo_mestre = GrupoMestre(name="mestre", description="Só para o Mestre",
                           default_permissions=discord.Permissions(manage_guild=True))


@grupo_mestre.command(name="vincular", description="Liga um jogador ao personagem dele")
@app_commands.autocomplete(personagem=completar_personagem)
async def mestre_vincular(it: discord.Interaction, jogador: discord.Member, personagem: str):
    f = arquivo.vincular(jogador.id, personagem)
    await it.response.send_message(f"{jogador.mention} agora joga com **{f.nome}**.", ephemeral=True)


@grupo_mestre.command(name="enviar", description="Guarda ou atualiza a ficha de qualquer personagem")
async def mestre_enviar(it: discord.Interaction, arquivo_json: discord.Attachment):
    await it.response.defer(ephemeral=True)
    f = await ler_anexo(arquivo_json)
    existia = arquivo.salvar(f)
    await it.followup.send(f"Ficha de **{f.nome}** {'atualizada' if existia else 'guardada'}.",
                           embed=painel_analise(f), ephemeral=True)


@grupo_mestre.command(name="fichas", description="Lista os personagens e quem joga com cada um")
async def mestre_fichas(it: discord.Interaction):
    dono = {k: u for u, k in arquivo.vinculos.items()}
    linhas = [f"• **{f.nome}** ({resumo(f)}): " + (f"<@{dono[k]}>" if k in dono else "sem jogador")
              for k, f in arquivo.fichas.items()]
    await it.response.send_message(embed=painel("Fichas da mesa", "\n".join(linhas) or "Nenhuma ficha."), ephemeral=True)


@grupo_mestre.command(name="analisar", description="Confere a ficha de um personagem")
@app_commands.autocomplete(personagem=completar_personagem)
async def mestre_analisar(it: discord.Interaction, personagem: str):
    f = arquivo.buscar(personagem)
    if not f:
        raise ErroDeFicha("Não tenho ficha com esse nome.")
    await it.response.send_message(embed=painel_analise(f), ephemeral=True)


@app_commands.command(name="ajuda", description="O que eu sei fazer")
async def cmd_ajuda(it: discord.Interaction):
    await it.response.send_message(embed=painel("🧛 IceStrahdBot", (
        "**Dados:** `/rolar`, `/teste`, `/salvaguarda`, `/ataque`, `/iniciativa`\n"
        "**Ficha:** `/ficha ver`, `/ficha analisar`, `/ficha atualizar`\n"
        "**Itens:** `/inventario`\n**Regras:** `/regra`\n\n"
        "Sobre a campanha, não conto nada. O que espera nas brumas, só o Mestre sabe. 🦇")), ephemeral=True)


def registrar(tree: app_commands.CommandTree) -> None:
    for c in (cmd_rolar, cmd_teste, cmd_salvaguarda, cmd_iniciativa, cmd_ataque, grupo_ficha, cmd_inventario,
              cmd_regra, grupo_mestre, cmd_ajuda):
        tree.add_command(c)


def main() -> None:
    load_dotenv(RAIZ / ".env", encoding="utf-8-sig")
    token, guild = os.getenv("DISCORD_TOKEN", "").strip(), os.getenv("GUILD_ID", "").strip()
    if not token or not guild.isdecimal():
        sys.exit("Preencha DISCORD_TOKEN e GUILD_ID (só números) no arquivo .env, salve e rode de novo.")
    for problema in arquivo.problemas:
        print("Ficha ignorada:", problema)
    try:
        Bot(int(guild)).run(token, root_logger=True)
    except discord.LoginFailure:
        sys.exit("O Discord recusou o token. Gere outro em Bot > Reset Token e cole no .env.")
    except discord.Forbidden:
        sys.exit("O bot não está no servidor do GUILD_ID. Confira o ID e o convite (bot + applications.commands).")


if __name__ == "__main__":
    main()
