"""A tela do /combate no Discord: o Mestre monta a luta, rola a iniciativa e passa a vez tocando.

Como na /ficha, nada fica na memória. O combate está gravado, e cada botão leva no nome, `c:<ação>:<marca>:<alvo>`, uma marca do que
estava valendo quando ele foi desenhado. Se já não vale, o toque só mostra a tela de agora: dedo duplo e painel de ontem não pulam ninguém.
"""
import json
import logging

import discord
from discord import ui

from . import lote, tela_vez
from .dados import ErroDeDado
from .fichas import Conflito, ErroDeFicha, normalizar
from .telas import CINZA, FALHOU, NINGUEM, ROXO, VERDE, VERMELHO, _escrito, codigo

log = logging.getLogger("icestrahdbot")
PREFIXO, JANELA = "c:", "monstros"
ANTIGOS = {"vez", "rolar", "adicionar", "encerrar", "jogadores", "tirar"}  # botões do painel de antes de 29/12/2026
MUDOU = "O combate já tinha mudado quando você tocou, e nada foi feito agora. Esta é a tela certa."
EXEMPLO = "3 lobos, Capanga +2, Vulto = vampiro (todos veem só o nome antes do =)"
CABE = 25  # opções de um menu


def janela(nome: str = JANELA) -> ui.Modal:
    j = ui.Modal(title="Entrar com monstros", custom_id=nome)
    j.add_item(ui.TextInput(custom_id="quais", label="Monstros, separados por vírgula", style=discord.TextStyle.paragraph,
                            max_length=1000, placeholder=EXEMPLO))
    j.stop()  # a resposta volta pelo nome, não pela memória
    return j


def janela_de(dados: dict) -> ui.Modal | None:
    """A janela que este botão abre. Não consulta nada, porque uma janela não abre depois do "pensando…"."""
    partes = str(dados.get("custom_id")).split(":", 3)
    return janela(f"c:jm::{'gente' if partes[3] == 'gente' else 'ini'}") if len(partes) == 4 and partes[:2] == ["c", "mod"] else None


def _limpo(nome: str, tamanho: int = 40) -> str:
    """Um nome que cabe na linha e não muda o desenho do texto."""
    return discord.utils.escape_markdown(nome if len(nome) <= tamanho else nome[:tamanho - 1].rstrip() + "…")


class Tela:
    def __init__(self, b, aviso: str = ""):
        self.b, self.c, self.aviso = b, b.combate, aviso

    # --- marcas: o que precisa continuar igual para o toque valer
    def marca(self) -> str:
        return tela_vez.marca(self.c)

    def marca_dos_monstros(self) -> str:
        return codigo("|".join(m["nome"] for m in self.c.monstros))

    def marca_de_quem_joga(self) -> str:
        return codigo("|".join(sorted(self.c.jogadores)))

    def marca_do_desfazer(self) -> str:
        return codigo(json.dumps(self.c.desfazer))

    # --- peças
    @staticmethod
    def botao(texto: str, acao: str, marca: str = "", alvo: str = "", cor=CINZA, emoji: str | None = None) -> ui.Button:
        curto = texto if len(texto) <= 18 else texto[:17].rstrip() + "…"
        return ui.Button(label=curto, style=cor, emoji=emoji, custom_id=f"c:{acao}:{marca}:{alvo}")

    @staticmethod
    def menu(acao: str, marca: str, texto: str, opcoes: list[tuple], minimo: int = 1, maximo: int = 1) -> ui.ActionRow:
        """opcoes: (valor, rótulo, descrição, já escolhida)."""
        return ui.ActionRow(ui.Select(custom_id=f"c:{acao}:{marca}:", placeholder=texto, min_values=minimo, max_values=maximo, options=[
            discord.SelectOption(value=v, label=n[:100], description=d[:100] or None, default=marcada) for v, n, d, marcada in opcoes[:CABE]]))

    def desfazer(self) -> list[ui.Button]:
        if not self.c.desfazer:
            return []
        return [self.botao(f"Desfazer: {self.c.desfazer[-1][0]}", "des", self.marca_do_desfazer(), emoji="↩️")]

    def rolar(self, texto: str, cor=CINZA) -> ui.Button:
        return self.botao(texto, "rol", self.marca(), cor=cor, emoji="🎲")

    def cabeca(self, titulo: str, *linhas: str) -> list:
        texto = "\n".join([f"## {titulo}", *linhas])
        return [ui.TextDisplay(texto[:3000])] + [ui.TextDisplay(self.aviso[:900])] * bool(self.aviso)

    def rodape(self) -> list:
        return [ui.TextDisplay(f"-# ↩️ Desfazer volta: {_limpo(self.c.desfazer[-1][0], 90)}")] if self.c.desfazer else []

    def faltam(self) -> list[str]:
        """Quem está na luta e ainda não rolou."""
        return ([f.nome for k, f in self.b.no_combate().items() if k not in self.c.rolados]
                + [m["nome"] for m in self.c.monstros if m["total"] is None])

    # --- telas
    def montar(self, tela: str = "ini") -> ui.LayoutView:
        if not self.c.aberto:
            pecas = self.fechado()
        elif tela == "fim":
            pecas = self.fim()
        elif tela == "gente" or not self.c.rolado:
            pecas = self.gente()
        else:
            pecas = self.ordem()
        view = ui.LayoutView(timeout=None)
        view.add_item(ui.Container(*pecas, accent_colour=ROXO))
        view.stop()  # parada, a biblioteca não guarda nem responde em dobro: quem responde é clique()
        return view

    def fechado(self) -> list:
        return [*self.cabeca("🏁 Nenhum combate aberto", "Os PV e as condições dos jogadores ficam guardados de uma luta para a outra."), *self.rodape(),
                ui.ActionRow(self.botao("Montar outro", "abr", cor=VERDE, emoji="⚔️"), *self.desfazer())]

    def gente(self) -> list:
        """Quem joga e que monstros entram: antes de rolar e no meio da luta."""
        c, mesa, dentro = self.c, self.b.fichas_da_mesa(), self.b.no_combate()
        falta = " (falta rolar)" if c.rolado else ""
        nomes = [_limpo(f.nome) + (falta if k not in c.rolados else "") for k, f in dentro.items()]
        bichos = [_limpo(m["nome"]) + (f" (é {_limpo(m['de'])})" if self.disfarcado(m) else "") + (falta if m["total"] is None else "") for m in c.monstros]
        pecas = self.cabeca("👥 Quem está na luta" if c.rolado else "⚔️ Montar o combate",
                            f"**Jogadores: {len(dentro)} de {len(mesa)}**", " · ".join(nomes) or "Ninguém.",
                            f"**Monstros{f': {len(bichos)}' if bichos else ''}**", " · ".join(bichos) or "Nenhum ainda.")
        if mesa:
            pecas.append(self.menu("jog", self.marca_de_quem_joga(), "Quem joga hoje?", [(codigo(k), f.nome, "", k in c.jogadores) for k, f in mesa.items()], 0, min(len(mesa), CABE)))
        if grupos := self.b.monstros.grupos[-CABE:]:
            pecas.append(self.menu("gru", self.marca_dos_monstros(), "Entrar com um grupo pronto", [(codigo(g["nome"]), g["nome"] or "Sem nome", g["quais"], False) for g in grupos]))
        if c.monstros:
            pecas.append(self.menu("tir", self.marca_dos_monstros(), "Tirar um monstro", [(codigo(m["nome"]), m["nome"], "", False) for m in c.monstros]))
        botoes = [self.botao("Escrever monstros", "mod", alvo="gente", emoji="➕")]
        if not c.rolado:
            botoes.append(self.rolar("Rolar iniciativa", VERDE))
        elif self.faltam():
            botoes.append(self.rolar("Rolar quem falta", VERDE))
        botoes += self.desfazer() + [self.botao("Voltar", "ir", alvo="ini", emoji="⬅️")] * c.rolado
        return [*pecas, *self.rodape(), ui.ActionRow(*botoes)]

    @staticmethod
    def disfarcado(m: dict) -> bool:
        return m["de"] != "sem ficha" and normalizar(m["de"]) not in normalizar(m["nome"])

    def ordem(self) -> list:
        c, ordem = self.c, self.b.ordem_do_combate()
        zerados = {f"j:{k}" for k, f in self.b.no_combate().items() if f.pv_maximo and not self.b.painel_web.pv_de(self.b, f)[0]}
        linhas = []
        for o in ordem:
            nome, da_vez = _limpo(o["nome"]), o["quem"] == c.vez
            nome = f"~~{nome}~~ caiu" if o["caiu"] else f"**{nome}**" if da_vez else nome
            linhas.append(("▶️ " if da_vez else "") + f"`{o['total']:>2}` {nome}" + (" · 💀 0 PV" if o["quem"] in zerados else ""))
        agora = next((o["nome"] for o in ordem if o["quem"] == c.vez), "")
        faltam = self.faltam()
        if faltam:
            linhas.append(f"-# Falta rolar: {', '.join(_limpo(n) for n in faltam)}"[:300])
        pecas = self.cabeca(f"⚔️ Rodada {c.rodada} · Vez de {_limpo(agora)}" if agora else "⚔️ Iniciativa rolada", *linhas,
                            *["-# Toque em **Começar** para dar a vez ao primeiro."] * (not agora))
        pecas.append(ui.ActionRow(*[self.botao("Próximo" if agora else "Começar", "vez", self.marca(), "1", VERDE, "▶️")],
                                  *[self.botao("Voltar a vez", "vez", self.marca(), "-1", emoji="◀️")] * bool(agora), *self.desfazer()))
        pecas += self.empates(ordem)
        onde = next((i for i, o in enumerate(ordem) if o["quem"] == c.vez), -1)
        if outros := ordem[onde + 1:] + ordem[:max(onde, 0)]:  # quem vem logo depois aparece primeiro
            pecas.append(self.menu("dar", self.marca(), "Dar a vez a…" + " (os 25 próximos)" * (len(outros) > 25), [(codigo(o["quem"]), o["nome"], "Caiu" if o["caiu"] else "", False) for o in outros]))
        pecas.append(ui.ActionRow(self.botao("Monstros", "mod", alvo="ini", emoji="➕"), self.botao("Quem está na luta", "ir", alvo="gente", emoji="👥"),
                                  *[self.rolar("Rolar quem falta")] * bool(faltam), self.botao("Encerrar", "ir", alvo="fim", emoji="🏁")))
        return pecas + self.rodape()

    def empates(self, ordem: list[dict]) -> list:
        """O primeiro empate que falta decidir. Depois da primeira rodada, todos já sabem quem age antes."""
        iguais = {}
        for o in ordem if self.c.rodada < 2 else ():
            iguais.setdefault(o["total"], []).append(o)
        for total, grupo in iguais.items():
            if len(grupo) > 1 and not any(o["quem"] in self.c.frente for o in grupo):
                pergunta = ui.TextDisplay(f"⚖️ **Empate em {total}:** quem age primeiro?")
                if len(grupo) > 5:
                    return [pergunta, self.menu("emp", "", "Quem age primeiro?", [(codigo(o["quem"]), o["nome"], "", False) for o in grupo])]
                return [pergunta, ui.ActionRow(*[self.botao(o["nome"] if any(x.isalnum() for x in o["nome"][:17]) else "Este", "emp", "", codigo(o["quem"])) for o in grupo])]
        return []

    def fim(self) -> list:
        return [*self.cabeca("🏁 Encerrar o combate?", "Os monstros saem. PV e condições dos jogadores ficam guardados.", "Se for engano, o Desfazer traz tudo de volta."),
                ui.ActionRow(self.botao("Encerrar agora", "enc", self.marca(), cor=VERMELHO, emoji="🏁"), self.botao("Voltar", "ir", alvo="ini", emoji="⬅️"))]


# --- ações: devolvem (tela, avisos para a mesa) ------------------------------------
def _conferir(t: Tela, marca: str, certa: str) -> None:
    if marca != certa:
        raise ErroDeFicha(MUDOU)


def _achado(lista, valor: str, o_que: str):
    achado = next((x for x, nome in lista if codigo(nome) == valor), None)
    if achado is None:
        raise ErroDeFicha(o_que)
    return achado


def _um(valores: list[str], alvo: str = "") -> str:
    return valores[0] if valores else alvo


def ir(t: Tela, _, alvo, __):
    return alvo, []


def abrir(t: Tela, *_):
    t.b.abrir_combate()
    return "ini", []


def vez(t: Tela, marca, alvo, _):
    _conferir(t, marca, t.marca())
    if alvo not in ("1", "-1"):
        raise ErroDeFicha(MUDOU)
    t.c.passar(t.b.ordem_do_combate(), int(alvo))
    return "ini", [tela_vez.aviso(t.b)]  # voltar também chama: quem terminou sem querer precisa do botão de novo


def dar(t: Tela, marca, _, valores):
    _conferir(t, marca, t.marca())
    ordem = t.b.ordem_do_combate()
    t.c.dar_a_vez(ordem, _achado([(o["quem"], o["quem"]) for o in ordem], _um(valores), "Essa pessoa não está mais na ordem."))
    return "ini", [tela_vez.aviso(t.b)]


def empate(t: Tela, _, alvo, valores):
    t.c.desempatar(_achado([(o["quem"], o["quem"]) for o in t.b.ordem_do_combate()], _um(valores, alvo), "Essa pessoa não está mais na ordem."))
    return "ini", []


def rolar(t: Tela, marca, *_):
    if t.c.rolado and not t.faltam():
        raise ErroDeFicha("Todos já rolaram. Ninguém rolou de novo.")
    _conferir(t, marca, t.marca())
    return "gente" if t.c.rolado else "ini", [{"embed": t.b.rolar_combate()}]


def desfazer(t: Tela, marca, *_):
    _conferir(t, marca, t.marca_do_desfazer())
    antes = t.c.vez if t.c.aberto else None
    t.aviso = f"↩️ Desfeito: {_limpo(t.c.voltar_atras(), 200)}."
    return "ini", _se_mudou_a_vez(t, antes) if t.c.aberto and t.c.rolado else []


def encerrar(t: Tela, marca, *_):
    if marca != t.marca():
        t.aviso = "⚠️ O combate andou desde que esta pergunta abriu. É para encerrar mesmo?"
        return "fim", []
    t.c.encerrar(t.b.versoes())
    t.aviso = "🏁 Combate encerrado."
    return "ini", []


def _se_mudou_a_vez(t: Tela, antes: str | None) -> list[dict]:
    """Saiu da luta quem estava jogando: a mesa precisa saber quem é agora."""
    return [tela_vez.aviso(t.b)] if t.c.vez and t.c.vez != antes else []


def jogadores(t: Tela, marca, _, valores):
    _conferir(t, marca, t.marca_de_quem_joga())
    mesa = list(t.b.fichas_da_mesa())
    escondidos = [k for k in mesa[CABE:] if k in t.c.jogadores]  # o menu não mostra, então não pode tirar
    antes = t.c.vez
    t.b.escolher_jogadores([k for k in mesa[:CABE] if codigo(k) in valores] + escondidos)
    return "gente", _se_mudou_a_vez(t, antes)


def tirar(t: Tela, marca, _, valores):
    _conferir(t, marca, t.marca_dos_monstros())
    antes = t.c.vez
    t.b.tirar_do_combate(_achado([(m["nome"], m["nome"]) for m in t.c.monstros], _um(valores), "Esse monstro já saiu."))
    if not t.c.rolado or not (t.b.no_combate() or t.c.monstros):
        return "gente", []
    return "gente", [{"embed": t.b.rolar_combate()}] + _se_mudou_a_vez(t, antes)


def grupo(t: Tela, marca, _, valores):
    quais = _achado([(g["quais"], g["nome"]) for g in t.b.monstros.grupos], _um(valores), "Esse grupo não existe mais.")
    if marca != t.marca_dos_monstros():
        raise ErroDeFicha("Os monstros mudaram desde que esta tela abriu, e o grupo não entrou de novo. Confira a lista.")
    return _entrar(t, quais, "gente")


def escrevi(t: Tela, _, alvo, __, escrito=""):
    try:
        return _entrar(t, escrito, alvo)
    except ErroDeFicha as erro:
        if isinstance(erro, Conflito):
            raise
        raise ErroDeFicha(f"{erro}\n-# Você escreveu: `{escrito.replace('`', '')[:500]}`") from None


def _entrar(t: Tela, quais: str, tela: str):
    t.aviso = "➕ " + t.b.por_no_combate(quais)[:800]
    return tela, [{"embed": t.b.rolar_combate()}] if t.c.rolado else []


ACOES = {"ir": ir, "abr": abrir, "vez": vez, "dar": dar, "emp": empate, "rol": rolar, "des": desfazer, "enc": encerrar, "jog": jogadores, "tir": tirar,
         "gru": grupo, "jm": escrevi}
SEM_COMBATE = {"ir", "abr", "des"}
FICA = {"jog": "gente", "tir": "gente", "gru": "gente"}  # onde o erro aparece: na tela de onde veio o toque


def e_daqui(nome: str) -> bool:
    return nome.startswith(PREFIXO) or nome in ANTIGOS or nome == JANELA


async def clique(b, it, faltam: int = 0) -> None:
    """Qualquer toque ou janela do /combate. faltam: quantas vezes ainda dá para tentar, se outra cópia gravar no mesmo instante."""
    dados, nome, e_janela = it.data, it.data["custom_id"], it.type is discord.InteractionType.modal_submit
    if not it.permissions.manage_guild:
        return await it.response.send_message("Só o Mestre pode usar esse painel.", ephemeral=True)
    escrito = _escrito(dados).get("quais", "") if e_janela else ""
    if e_janela and not it.message:  # veio de /monstro adicionar: não há tela para atualizar
        return await b.entrar_monstros(it, escrito)
    if nome == JANELA:
        nome = "c:jm::ini"
    _, acao, marca, alvo = (nome.split(":", 3) + ["", "", ""])[:4]
    if not e_janela and (abrir_janela := janela_de(dados)):
        return await it.response.send_modal(abrir_janela)
    t, avisos, tela = Tela(b), [], "ini"
    try:
        if it.data["custom_id"] in ANTIGOS:
            t.aviso = "✨ O painel mudou de cara. Nada foi feito agora: use os botões desta tela."
        elif acao not in ACOES or e_janela != (acao == "jm"):
            raise ErroDeFicha(MUDOU)
        elif t.c.aberto or acao in SEM_COMBATE:
            valores = dados.get("values") or []
            tela, avisos = escrevi(t, marca, alvo, valores, escrito) if e_janela else ACOES[acao](t, marca, alvo, valores)
        view = t.montar(tela)
    except (ErroDeFicha, ErroDeDado) as erro:
        if isinstance(erro, Conflito) and faltam and not it.response.is_done():
            raise  # quem chamou relê e tenta de novo
        lote.descartar()
        t, avisos, tela = Tela(b, f"⚠️ {erro}"), [], alvo if acao == "jm" else FICA.get(acao, "ini")
        view = t.montar(tela)
    for q in (a["embed"] for a in avisos if "view" not in a):  # a ordem é uma rolagem; o aviso da vez, não
        b.anotar(it, "rolagem", q.title, q.description or "")
    await _mostrar(it, view)
    if avisos and not await tela_vez.dizer(it, avisos):
        t.aviso = "⚠️ Valeu, mas não consegui avisar a mesa no canal. Diga em voz alta."
        await _mostrar(it, t.montar(tela))


async def _mostrar(it, view: ui.LayoutView) -> None:
    mostrar = it.edit_original_response if it.response.is_done() else it.response.edit_message
    try:
        await mostrar(content=None, embeds=[], view=view, allowed_mentions=NINGUEM)  # o painel antigo era um quadro, e os dois não convivem
    except FALHOU as erro:
        log.warning("A tela não chegou: %s", type(erro).__name__)
