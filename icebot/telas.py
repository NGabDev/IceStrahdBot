"""A tela da /ficha no Discord: o jogador toca, e os comandos que já existem rolam os dados.

Nada fica na memória. O que está valendo vai escrito no nome de cada botão, `f:<ação>:<estado>:<alvo>`, e a tela é montada
de novo a cada toque: serve para o PC, para qualquer cópia do bot no Vercel e para um painel aberto ontem.
"""
import logging
import re
import time
from dataclasses import dataclass, replace
from hashlib import blake2s

import aiohttp
import discord
from discord import ui

from . import conta, lote, painel, recursos, traducao, turno
from .analise import analisar, ca
from .condicoes import CONDICOES
from .dados import ErroDeDado, rolar
from .fichas import ATRIBUTOS, PERICIAS, Conflito, ErroDeFicha, Ficha, com_sinal, inteiro, normalizar, numero
from .link import ErroDeLink, limpar
from .regras import limpo

log = logging.getLogger("icestrahdbot")
PREFIXO, ROXO = "f:", 0x8A12FF
ATAQUES_POR_PAGINA, ITENS_POR_PAGINA = 6, 12
CABE_NO_CELULAR = 18  # letras de um botão
VANTAGENS = {"n": 0, "v": 1, "d": -1}
OUTRO_DADO = {"tes": "Orientação", "sal": "Bênção", "atk": "Bênção"}  # a magia que soma 1d4 em cada jogada (PDF 249 e 220)
JOGADAS = {"atk", "tes", "sal", "mor", "ini", "cas", "rep", "pub", "esp", "uso", "des", "dev", "mai", "niv", "pau", "upd"}  # clique repetido em seguida não conta
CINZA, AZUL, VERDE, VERMELHO = (discord.ButtonStyle.secondary, discord.ButtonStyle.primary, discord.ButtonStyle.success, discord.ButtonStyle.danger)
LADRAO = "Thieves' Tools"  # abrir fechadura e desarmar armadilha pedem Destreza
NOMES_DE_ROLAGEM = {"dano": "Dano", "cura": "Cura", "temporarios": "PV temporários"}
TELA_ANTIGA = "Este botão é de uma tela antiga. Use `/ficha` para abrir outra."
SEM_LINK = ("É uma vez só:\n1. No Ice5e, abra a sua ficha > **Compartilhar** > **Ferramentas** e ligue o **Link de dados** (Data link).\n"
            "2. Copie o endereço e toque em **Colar o link**.\n\nDepois disso, o botão **Atualizar** busca a sua ficha na hora.\n"
            "-# Não poste o link no canal: quem tem o endereço lê a sua ficha.")
ESCRITA = ("**Quer que os PV da luta cheguem sozinhos à sua ficha?** No Ice5e, em **Compartilhar** > **Ferramentas** (Tools), ligue o **Link de escrita** (Write link) e cole aqui. "
           "Depois da luta aparece um cartão na sua ficha, e você toca em Aceitar ou Ignorar.")
FALHOU = (discord.HTTPException, aiohttp.ClientError, OSError)  # o Discord recusou, demorou demais, ou a rede caiu
NINGUEM = discord.AllowedMentions.none()  # num texto da tela, uma menção escrita na ficha avisaria a pessoa
recentes: dict[tuple, float] = {}  # (pessoa, toque): quando. Só para o dedo que bate duas vezes nesta cópia; entre cópias, é o banco


def codigo(nome: str) -> str:
    """Um nome curto e fixo. A posição na lista muda quando a ficha muda; o nome, não."""
    return blake2s(str(nome).encode(), digest_size=3).hexdigest()


@dataclass(frozen=True)
class Estado:
    vantagem: str = "n"
    secreto: bool = False
    soma: str = ""  # letras de Tela.somas e, no fim, "o<acerto>_<dano>" digitado
    quem: str = ""  # código do personagem: só vale para o Mestre
    jogada: int = 0  # muda a cada rolagem: o mesmo botão, depois dela, é outro
    ultima: str = ""  # <ação>~<alvo>~<vantagem><soma>, para repetir

    def __str__(self) -> str:
        return f"{self.vantagem}{int(self.secreto)}.{self.soma}.{self.quem}.{self.jogada or ''}.{self.ultima}"

    def depois(self, jogada: int) -> "Estado":
        """O estado dos botões que vêm depois desta jogada."""
        return replace(self, jogada=(jogada + 1) % 1000)

    @classmethod
    def ler(cls, texto: str) -> "Estado":
        m = _ESTADO.fullmatch(texto)
        if not m:
            raise ErroDeFicha(TELA_ANTIGA)
        return cls(m[1], m[2] == "1", m[3], m[4], int(m[5] or 0), m[6])


_SOMA = r"[bifrm]{0,5}(?:o[0-9dkhl+-]{0,8}_[0-9dkhl+-]{0,8})?"
_ESTADO = re.compile(rf"([nvd])([01])\.({_SOMA})\.([0-9a-f]{{0,6}})\.(\d{{0,3}})\.(.{{0,40}})", re.ASCII)


class Jogada(painel.Pedido):
    """Faz o papel da interação para o comando rolar, e guarda o quadro em vez de mandar."""
    def __init__(self, it, ficha: Ficha):
        super().__init__(canal=True, ficha=ficha)
        self.user, self.permissions = it.user, it.permissions
        self.quadros: list[discord.Embed] = []
        self.recados: list[str] = []

    async def _mandar(self, texto: str = "", *, embed=None, ephemeral: bool = False) -> None:
        if embed:
            self.quadros.append(embed)
        elif texto:
            self.recados.append(texto)


# --- janelas: abrem sem consultar nada, porque uma janela não abre depois do "pensando…" ---------------
def _janela(titulo: str, nome: str, *campos: tuple) -> ui.Modal:
    j = ui.Modal(title=titulo, custom_id=nome)
    for chave, rotulo, exemplo, obrigatorio, maximo, *valor in campos:
        j.add_item(ui.TextInput(custom_id=chave, label=rotulo, placeholder=exemplo, required=obrigatorio, max_length=maximo, default=(valor or [""])[0] or None))
    j.stop()  # a resposta volta pelo nome, não pela memória
    return j


def janela(dados: dict) -> ui.Modal | None:
    """A janela que este botão abre, se abrir alguma."""
    partes = str(dados.get("custom_id")).split(":", 3)
    if len(partes) != 4 or partes[0] != "f" or not _ESTADO.fullmatch(partes[2]):
        return None
    _, acao, estado, alvo = partes
    if acao == "mod" and alvo == "reg":
        return _janela("Procurar uma regra", f"f:jr:{estado}:", ("busca", "O que você quer saber?", "Ex.: agarrar, bola de fogo, estou caído", True, 200))
    if acao == "mod" and alvo == "lin":
        return _janela("Link de dados do Ice5e", f"f:jl:{estado}:", ("endereco", "Endereço do link", "https://sheet.ice5e.com/...", True, 300))
    if acao == "mod" and alvo == "esc":
        return _janela("Link de escrita do Ice5e", f"f:je:{estado}:", ("endereco", "Endereço do link", "https://sheet.ice5e.com/...", True, 300))
    if acao == "mod" and re.fullmatch(r"u-\w+\.\d{1,3}", alvo, re.ASCII):
        return _janela("Usar pontos", f"f:ju:{estado}:{alvo[2:]}", ("pontos", f"Quantos pontos? Você tem {alvo.split('.')[1]}", "Ex.: 5", True, 3))
    if acao == "mod" and re.fullmatch(r"d-\w+\.\d{1,3}\.\d{1,3}", alvo, re.ASCII):
        _, restam, total = alvo.split(".")
        return _janela("Devolver pontos", f"f:jd:{estado}:{alvo[2:].rpartition('.')[0]}", ("pontos", f"Quantos voltam? Você tem {restam} de {total}", "Ex.: 5", True, 3))
    if acao == "mod" and alvo.startswith("x-"):
        e, tela = Estado.ler(estado), alvo[2:]
        acerto, _, dano = e.soma.partition("o")[2].partition("_")
        campos = [("acerto", "Somar no d20 (vazio: nada)", "Ex.: 1d4 ou 2", False, 20, acerto)]
        campos += [("dano", "Somar no dano (vazio: nada)", "Ex.: 2d8 ou 3", False, 20, dano)] * _de_ataque(tela)
        return _janela("Somar outro valor", _nome("jx", e, tela), *campos)
    return None


def _nome(acao: str, e: Estado, alvo: str) -> str:
    """O Discord recusa a tela inteira por um nome acima de 100. Antes disso, este botão esquece qual foi a última jogada."""
    nome = f"f:{acao}:{e}:{alvo}"
    return nome if len(nome) <= 100 else f"f:{acao}:{replace(e, ultima='')}:{alvo}"


def _de_ataque(tela: str) -> bool:
    return tela.split(".")[0] in ("atk", "m")


def _escrito(dados: dict) -> dict[str, str]:
    """O que a pessoa escreveu na janela."""
    achados = {}

    def olhar(pecas):
        for p in pecas:
            if "custom_id" in p:
                achados[p["custom_id"]] = str(p.get("value") or "")
            olhar(p.get("components") or [])
            olhar([p["component"]] if p.get("component") else [])
    olhar(dados.get("components") or [])
    return achados


def _expressao(texto: str) -> str:
    limpo = re.sub(r"\s", "", texto.lower()).removeprefix("+")
    if limpo:
        if not re.fullmatch(r"[0-9dkhl+-]{1,8}", limpo, re.ASCII):
            raise ErroDeFicha("Não entendi esse valor. Escreva algo curto, como `1d4`, `2` ou `1d6+2`.")
        rolar(limpo)  # se não for dado, avisa agora, e não na hora da jogada
    return limpo


def _de_sempre(soma: str) -> str:
    """O que continua valendo na jogada seguinte. Furtivo é uma vez por turno, o dado do Bardo se gasta, e o valor digitado era daquela."""
    return "".join(x for x in soma.split("o")[0] if x in "brm")


def _juntar(*partes: str) -> str:
    texto = ""
    for p in filter(None, partes):
        texto += ("+" if texto and p[0] not in "+-" else "") + p
    return texto


def _paginas(texto: str, tamanho: int) -> list[str]:
    """Corta em linhas inteiras, sem perder nenhuma."""
    feitas, atual = [], ""
    for linha in texto.split("\n"):
        while len(linha) > tamanho:
            corte = linha.rfind(" ", 1, tamanho)
            corte = corte if corte > 0 else tamanho
            feitas += [atual] * bool(atual.strip()) + [linha[:corte]]
            atual, linha = "", linha[corte:].lstrip()
        if atual and len(atual) + len(linha) + 1 > tamanho:
            feitas.append(atual)
            atual = ""
        atual += ("\n" if atual else "") + linha
    return feitas + [atual] * bool(atual.strip()) or ["Sem texto."]


def _pagina(pedida, quantas: int) -> int:
    return min(max(inteiro(pedida), 0), max(quantas - 1, 0))


def _bolinhas(restam: int, total: int) -> str:
    return ("●" * restam + "○" * (total - restam) + " " if 0 <= restam <= total <= 10 else "") + f"{restam} de {total}"


def _usos(r: dict) -> str:
    return f"{discord.utils.escape_markdown(r['nome'])}: {_bolinhas(r['restam'], r['total'])}"


def _frase(texto: str) -> str:
    return texto[:1].upper() + texto[1:]


# --- a tela ----------------------------------------------------------------------
class Tela:
    def __init__(self, b, it, estado: Estado):
        self.b, self.it, self.e = b, it, estado
        self.mestre = bool(it.permissions.manage_guild)
        self.f: Ficha | None = None
        if estado.quem and self.mestre:
            self.f = next((f for k, f in b.arquivo.fichas.items() if codigo(k) == estado.quem), None)
        if not self.f:  # o código de outro personagem num botão não vale para jogador
            self.e = replace(estado, quem="")
            self.f = b.arquivo.do_jogador(it.user.id)
        self.aviso = self.resultado = ""
        self.vejam: list[int] = []
        self.esqueci = None  # (jogada, total, secreto): ainda dá para somar o dado esquecido
        self.subiu = 0  # o nível a que a ficha acabou de chegar
        self.gastou = 0  # nível do espaço que a jogada de agora gastou

    @property
    def chave(self) -> str:
        return normalizar(self.f.nome)

    # --- peças
    def botao(self, texto: str, acao: str, alvo: str = "", cor=CINZA, emoji: str | None = None, apagado: bool = False, **muda) -> ui.Button:
        curto = texto if len(texto) <= CABE_NO_CELULAR else texto[:CABE_NO_CELULAR - 1].rstrip() + "…"
        return ui.Button(label=curto, style=cor, emoji=emoji, disabled=apagado, custom_id=_nome(acao, replace(self.e, **muda), alvo))

    def menu(self, acao: str, alvo: str, texto: str, opcoes: list[tuple], minimo: int = 1, maximo: int = 1) -> ui.ActionRow:
        """opcoes: (valor, rótulo, descrição, já escolhida)."""
        return ui.ActionRow(ui.Select(custom_id=_nome(acao, self.e, alvo), placeholder=texto[:150], min_values=minimo, max_values=maximo, options=[
            discord.SelectOption(value=v, label=n[:100], description=d[:100] or None, default=marcada) for v, n, d, marcada in opcoes[:25]]))

    @staticmethod
    def linhas(botoes: list) -> list[ui.ActionRow]:
        return [ui.ActionRow(*botoes[i:i + 5]) for i in range(0, len(botoes), 5)]

    def voltar(self, tela: str = "ini", texto: str = "Voltar") -> ui.Button:
        limpa = {"vantagem": "n", "soma": ""} if tela == "ini" else {}  # nada fica ligado escondido
        return self.botao(texto, "ir", tela, emoji="🏠" if texto == "Início" else "↩️", **limpa)

    def pe(self, aqui: str, *mais: ui.Button) -> ui.ActionRow:
        return ui.ActionRow(self.voltar(), *mais, *self.repetir(aqui))

    def repetir(self, aqui: str) -> list[ui.Button]:
        nome, (acao, alvo) = self.nome_da_ultima(), (self.e.ultima.split("~") + [""])[:2]
        if nome and acao == "sal":
            atributo = ATRIBUTOS[alvo]
            nome = atributo if len(f"Repetir: {atributo}") <= CABE_NO_CELULAR else atributo[:3].upper()
        return [self.botao(f"Repetir: {nome}", "rep", aqui, emoji="🔁")] if nome else []

    def o_que_repete(self) -> str:
        """A linha acima do Repetir, quando o botão não conta tudo."""
        nome, (acao, _, modo) = self.nome_da_ultima(), (self.e.ultima.split("~") + ["", "", ""])[:3]
        com = [{"v": "vantagem", "d": "desvantagem"}[modo[0]]] if modo[:1] in ("v", "d") else []
        nomes = {"b": "Orientação" if acao == "tes" else "Bênção", "r": "Fúria", "m": next(map(self.b.nome_da_magia, self.marcas()), "")}
        com += [nomes[x] for x in modo[1:] if nomes.get(x)]
        if not nome or not com and acao != "sal" and len(f"Repetir: {nome}") <= CABE_NO_CELULAR:
            return ""
        return f"-# 🔁 Repetir a última: {nome}" + (f", com {' e '.join([', '.join(com[:-1])] * (len(com) > 1) + com[-1:])}" if com else "") + "."

    def virar(self, tela: str, pagina: int, quantas: int) -> list[ui.ActionRow]:
        if quantas < 2:
            return []
        return [ui.ActionRow(self.botao("◀ Anterior", "ir", f"{tela}.{pagina - 1}", apagado=not pagina),
                             self.botao("Próxima ▶", "ir", f"{tela}.{pagina + 1}", apagado=pagina + 1 >= quantas))]

    def cabeca(self, titulo: str, texto: str = "") -> list:
        partes = [ui.TextDisplay(f"## {titulo}" + (f"\n{texto}" if texto else ""))]
        if self.e.secreto and self.f:  # ligado numa tela, vale em todas: não pode ficar escondido
            partes.append(ui.TextDisplay("🙈 **Em segredo, só na próxima jogada:** só você e o Mestre veem."))
        return partes + [ui.TextDisplay(t[:1100].strip()) for t in (self.aviso, self.resultado) if t]

    def barra(self, tela: str) -> list:
        """O que vale na próxima jogada. O que está ligado fica azul."""
        e = self.e
        modos = [self.botao(nome, "ir", tela, AZUL if e.vantagem == v else CINZA, vantagem=v)
                 for v, nome in (("n", "Normal"), ("v", "Vantagem"), ("d", "Desvantagem"))]
        letras, tem_outro, digitado = e.soma.partition("o")
        opcoes = [(v, n, d, v in letras) for v, n, d in self.somas(tela)]
        outro = self.botao("Outro: " + " e ".join(filter(None, digitado.split("_"))) if tem_outro else "Outro valor", "mod", f"x-{tela}", AZUL if tem_outro else CINZA, "✏️")
        return [ui.ActionRow(*modos, self.segredo(tela), outro), self.menu("x", tela, "Somar algo só nesta jogada", opcoes, 0, len(opcoes))]

    def segredo(self, tela: str) -> ui.Button:
        ligado = self.e.secreto
        return self.botao("Em segredo" if ligado else "Rolar em segredo", "ir", tela, AZUL if ligado else CINZA, "🙈", secreto=not ligado)

    def antes_da_iniciativa(self) -> list[ui.TextDisplay]:
        """Nas telas que têm o botão dela: depois de rolar, o aviso chega tarde."""
        if not self.e.secreto and not self.e.soma:
            return []
        return [ui.TextDisplay("-# ⚡ A iniciativa aparece sempre para a mesa toda" + (", e o que você somou não entra nela." if self.e.soma else "."))]

    def somas(self, tela: str) -> list[tuple[str, str, str]]:
        """O que a mesa costuma somar. Só aparece o que serve aqui e o que o personagem tem."""
        d, ataque, arma = self.valores_das_somas(), _de_ataque(tela), tela.startswith("atk")
        nome, para = ("Orientação", "No teste de perícia ou atributo") if tela == "tes" else ("Bênção", "No ataque" if ataque else "No teste de resistência")
        lista = [("b", f"{nome} ({d['b']})", para), ("i", f"Inspiração Bárdica ({d['i']})", "O dado que um Bardo deu a você")]
        if ataque:
            if "f" in d and arma:
                lista.append(("f", f"Ataque Furtivo ({d['f']})", "Arma de acuidade ou à distância, uma vez por turno"))
            if "r" in d and arma:
                lista.append(("r", f"Fúria (+{d['r']})", "No dano corpo a corpo que usa Força"))
            lista += [("m", f"{self.b.nome_da_magia(m)} ({d['m']})", "No dano, contra o alvo marcado") for m in self.marcas()[:1]]
        return lista

    def marcas(self) -> list[str]:
        magias = (self.f.c.get("magic") or {}).get("spells") or []
        return [m["name"] for m in magias if isinstance(m, dict) and m.get("name") in ("Hunter's Mark", "Hex")]

    def valores_das_somas(self) -> dict[str, str]:
        niveis = {k.get("name"): inteiro(k.get("level"), 1) for k in self.f.classes if isinstance(k.get("name"), str)}
        d = {"b": "1d4", "i": f"1d{6 + 2 * sum(self.f.nivel >= n for n in (5, 10, 15))}", "m": "1d6"}
        if (n := niveis.get("Rogue", 0)) > 0:
            d["f"] = f"{(n + 1) // 2}d6"
        if (n := niveis.get("Barbarian", 0)) > 0:
            d["r"] = str(2 + (n >= 9) + (n >= 16))
        return d

    def nao_entra(self, arma: dict | None) -> dict[str, str]:
        """O que não vale com esta arma (None: magia), e por quê."""
        a, nao = arma or {}, {}
        longe, acuidade = a.get("isRanged"), a.get("isFinesse")
        if not arma or not (longe or acuidade or "finesse" in normalizar(a.get("properties"))):
            nao["f"] = "Ataque Furtivo não entrou: só vale com arma de acuidade ou à distância."
        if not arma or longe or acuidade and self.f.mod("strength") < self.f.mod("dexterity"):
            nao["r"] = "Fúria não entrou: só vale com arma corpo a corpo que usa Força."
        return nao

    def extras(self, *nao: str) -> tuple[str, str]:
        """(o que soma no d20, o que soma no dano). nao: letras que não valem nesta jogada."""
        letras, _, digitado = self.e.soma.partition("o")
        acerto, _, dano = digitado.partition("_")
        d = self.valores_das_somas()
        return _juntar(*(d[x] for x in "bi" if x in letras), acerto), _juntar(*(d[x] for x in "frm" if x in letras and x in d and x not in nao), dano)

    # --- o que há na ficha
    def ataques(self) -> list[tuple[str, dict, str, str, str]]:
        """(alvo, campos do /ataque, nome, jeito de usar, acerto e dano)."""
        f, lista, vistos = self.f, [], {}

        def por(valor, nome, texto, jeito="", letra="", **campos):
            alvo, igual = codigo(normalizar(valor)) + letra, (valor, texto, jeito)
            if vistos.setdefault(alvo, igual) != igual:  # mesmo nome e outros números, ou uma arma com nome de magia
                alvo = codigo(f"{valor} {texto} {jeito}") + letra
            if alvo not in {a[0] for a in lista}:
                lista.append((alvo, {"arma": valor} | campos, nome, jeito, texto))

        def propriedades(a):
            return normalizar(a.get("properties")).split()

        def leve(a):
            return "light" in propriedades(a) and not a.get("isRanged")

        def conta(a, *modo):
            acerto, dano = f.ataque(a, *modo)
            tipo = traducao.dano(a.get("damageType"))
            return f"Ataque {com_sinal(acerto)} · Dano {dano}" + (f" de {tipo}" if tipo else "") + "\n⚠️ Quantidade 0 no inventário" * (f.quantidade(a) == 0)
        duas = sum(1 if (q := f.quantidade(a)) is None else q for a in f.armas if leve(a)) > 1
        for a in f.armas:
            nome = traducao.item(a["name"])
            por(a["name"], nome, conta(a), item=a)
            if "versatile" in propriedades(a):
                por(a["name"], nome, conta(a, True), "com as duas mãos", "2", duas_maos=True, item=a)
            if duas and leve(a):
                por(a["name"], nome, conta(a, False, True), "outra mão, ação bônus", "o", outra_mao=True, item=a)
        for m, (dano, tipo) in f.magias_de_ataque.items():
            por(m, self.b.nome_da_magia(m), f"Ataque {com_sinal(f.conjuracao[0])} · Dano {dano} de {traducao.dano(tipo)}", "magia")
        return lista

    def ao_lado(self, alvo: str, campos: dict, com_nivel: dict[str, str]) -> ui.Button:
        """Magia que gasta espaço se usa na tela dela: um ataque daqui sairia de graça sem ninguém perceber."""
        cod = None if campos.get("item") else com_nivel.get(campos["arma"])
        return self.botao("Abrir magia", "ir", f"m.{cod}.0", AZUL) if cod else self.botao("Atacar", "atk", alvo, VERDE)

    def espacos(self) -> dict[int, tuple[int, int]]:
        return painel.espacos_de(self.b, self.f)

    def magias(self) -> list[dict]:
        return painel.magias_de(self.b, self.f)["lista"]

    def magia(self, cod: str) -> dict:
        m = next((m for m in self.magias() if codigo(m["valor"]) == cod), None)
        if not m:
            raise ErroDeFicha("Essa magia não está mais na sua ficha. Volte e escolha de novo.")
        return m

    def nome_da_ultima(self) -> str:
        acao, alvo = (self.e.ultima.split("~") + [""])[:2]
        if not self.f:
            return ""
        if acao == "atk":
            return next((f"{a[2]} ({a[3]})" if a[3] else a[2] for a in self.ataques() if a[0] == alvo), "")
        if acao == "tes":
            return self.b.TESTES.get(alvo.replace("-", ":", 1)) or next((traducao.item(t) for t in self.f.ferramentas if alvo.startswith(f"f-{codigo(t)}")), "")
        if acao == "sal":
            return f"Salvaguarda de {ATRIBUTOS[alvo]}" if alvo in ATRIBUTOS else ""
        if acao == "cas":
            cod, _, usado = (alvo.split(".") + ["", ""])[:3]
            return next((m["nome"] + f" ({usado}º nível)" * (inteiro(usado) > 0) for m in self.magias() if codigo(m["valor"]) == cod), "")
        return "Contra a morte" if acao == "mor" and not self.b.combate.testou_agora(self.chave) else ""

    # --- telas
    def montar(self, nome: str) -> ui.LayoutView:
        parte, _, resto = nome.partition(".")
        if parte not in TELAS or not self.f and parte not in ("ini", "reg", "r", "pau", "aju"):
            parte, resto = "ini", ""
        pecas = getattr(self, f"tela_{parte}")(*resto.split(".")[:3] if resto else ())
        if parte in ("atk", "tes", "mag", "m", "hab") and self.f.pv_maximo and painel.pv_de(self.b, self.f)[0] <= 0:  # avisa e não fecha: a cura pode não ter sido marcada
            pecas[0].content += "\n⚰️ **Você está com 0 PV, inconsciente:** não pode agir. Se já curaram você, peça ao Mestre para marcar."
        onde = next((i for i, p in enumerate(pecas) if isinstance(p, ui.ActionRow) and any(str(b.custom_id).startswith("f:rep:") for b in p.children)), None)
        if onde is not None and (dito := self.o_que_repete()):
            pecas.insert(onde, ui.TextDisplay(dito))
        if self.esqueci and self.resultado:
            onde = next(i for i, p in enumerate(pecas) if isinstance(p, ui.TextDisplay) and p.content == self.resultado[:1100].strip())
            pecas.insert(onde + 1, ui.ActionRow(self.botao(f"Somar {OUTRO_DADO[self.esqueci[0]]}", "mai", f"{'.'.join(map(str, self.esqueci))}.{'mag' if parte == 'm' else parte if parte in ('tes', 'res', 'atk') else 'ini'}", emoji="➕")))
        textos = [p for p in pecas if isinstance(p, ui.TextDisplay)]
        sobra = 3950 - sum(len(p.content) for p in textos) - sum(len(t.content) for p in pecas if isinstance(p, ui.Section) for t in p.children)
        if sobra < 0:  # o Discord recusa a tela inteira por uma letra a mais
            maior = max(textos, key=lambda p: len(p.content))
            maior.content = maior.content[:sobra - 2] + "…"
        tela = ui.LayoutView(timeout=None)
        tela.add_item(ui.Container(*pecas, accent_colour=ROXO))
        tela.stop()  # parada, a biblioteca não guarda na memória nem responde em dobro
        return tela

    def tela_ini(self, *_) -> list:
        f, b = self.f, self.b
        if not f:
            return self._sem_ficha()
        agora, maximo = painel.pv_de(b, f)
        esta = b.como_esta(f)
        cheias = 0 if agora <= 0 or maximo <= 0 else max(1, min(8, round(8 * agora / maximo)))
        temporarios = painel.temporarios_de(b, f)
        linhas = ["▶️ **É a sua vez!**"] * (b.combate.aberto and b.combate.rolado and b.combate.vez == f"j:{self.chave}")
        linhas += [b.resumo(f), f"❤️ {'▰' * cheias}{'▱' * (8 - cheias)} **{agora}/{maximo}** PV" + (f" (+{temporarios} temporários)" if temporarios > 0 else ""),
                   f"🛡️ CA {ca(f)} · ⚡ Iniciativa {com_sinal(f.iniciativa)} · 👁️ Percepção passiva {painel.passiva(f)}"]
        bons, ruins = b.combate.morte_de(self.chave, f.versao)
        if agora <= 0:
            linhas.append("💀 **Três falhas.** Fale com o Mestre." if ruins >= 3 else "🕯️ **Você está estável**, e continua inconsciente até recuperar PV." if bons >= 3
                          else "⚰️ Você está inconsciente, e já fez o teste desta rodada. Espere a sua próxima vez." if b.combate.testou_agora(self.chave)
                          else "⚰️ Você está inconsciente: na sua vez, toque em **Contra a morte**.")
            linhas.append(f"Sucessos {_bolinhas(bons, 3)} · Falhas {_bolinhas(ruins, 3)}")
            linhas += ["-# Se alguém curar você, a contagem zera e você acorda."] * (max(bons, ruins) < 3)
        estado = [CONDICOES[c] for c in esta.condicoes] + [f"exaustão {esta.exaustao}" + " (PV máximo pela metade)" * (esta.exaustao >= 4)] * bool(esta.exaustao)
        linhas += [f"🩸 Você está: **{', '.join(estado)}**"] * bool(estado)
        if b.combate.estado_de(self.chave, f.versao).get("pv") is None:  # senão, quem manda é o número da mesa
            linhas.append(f"-# PV da ficha de {b.hora(f.exportada)}.")
        if concentra := b.combate.concentra_de(self.chave, f.versao):
            linhas.append(f"🧠 Concentrando em **{discord.utils.escape_markdown(concentra['magia'])}**" + (
                f". Você sofreu dano: toque em **Resistir** e em **Constituição**, CD {concentra['cds'][0]}. Se não alcançar, a magia acaba." if concentra["cds"] else ""))
        espacos = self.espacos()
        linhas += ["✨ Espaços de magia: " + " · ".join(f"{n}º {_bolinhas(*v)}" for n, v in espacos.items())] * bool(espacos)
        linhas += [f"💪 {_usos(r)}" for r in recursos.de(b, f)[:2]]
        linhas += ["-# Você está jogando por este personagem, como Mestre."] * bool(self.e.quem)
        pecas = self.cabeca(f"🧛 {discord.utils.escape_markdown(f.nome)}", "\n".join(linhas))
        explicar = [("exaustao", "exaustão")] * bool(esta.exaustao) + [(c, CONDICOES[c]) for c in esta.condicoes]
        pecas += self.linhas([self.botao(_frase(nome), "cnd", c, emoji="❔") for c, nome in explicar[:5]])
        if agora <= 0 and max(bons, ruins) < 3:
            pecas.append(ui.ActionRow(self.botao("Contra a morte", "mor", "ini", VERMELHO, "⚰️", apagado=b.combate.testou_agora(self.chave)), self.botao("Como funciona", "sel", "morte", emoji="❔")))
        azul = AZUL if agora > 0 else CINZA  # com 0 PV, nada compete com o teste
        tem_magia = any(isinstance(m, dict) and m.get("name") for m in (f.c.get("magic") or {}).get("spells") or [])
        pecas += [*self.antes_da_iniciativa(), ui.ActionRow(self.botao("Atacar", "ir", "atk.0", azul, "⚔️"), self.botao("Testar", "ir", "tes", azul, "🎲"),
                               self.botao("Resistir", "ir", "res", azul, "🛡️"), *[self.botao("Magias", "ir", "mag", azul, "✨")] * tem_magia,
                               self.botao("Habilidades", "ir", "hab", azul, "💪")),
                  ui.ActionRow(self.botao("Meu turno", "ir", "vez", emoji="🧭"), self.botao("Iniciativa", "ini", "ini", emoji="⚡"), self.botao("Itens", "ir", "ite.0", emoji="🎒"),
                               self.botao("Regras", "ir", "reg", emoji="📖"), self.botao("Ficha", "ir", "fic", emoji="📜"))]
        pecas += [ui.ActionRow(*r) for r in [self.repetir("ini") + [self.segredo("ini")] * self.e.secreto
                                             + [self.botao("Atualizar", "upd", "", emoji="🔄")] * bool(b.links.de(self.chave))
                                             + [self.botao("Ajuda", "ir", "aju", emoji="❔"), self.botao("Pausa", "ir", "pau", emoji="⏸️")]] if r]
        pecas += [ui.ActionRow(self.botao("Trocar personagem", "ir", "ini", emoji="🔄", quem="", ultima=""))] * bool(self.e.quem)
        return pecas + [ui.TextDisplay("-# Só você vê esta tela. As jogadas aparecem para a mesa, menos as secretas.")]

    def _sem_ficha(self) -> list:
        regras = ui.ActionRow(self.botao("Regras", "ir", "reg", AZUL, "📖"), self.botao("Pausa", "ir", "pau", emoji="⏸️"))
        fichas = sorted(self.b.arquivo.fichas.items())
        if self.mestre and fichas:
            menus = [self.menu("per", str(i), "Jogar por qual personagem?", [(codigo(k), f.nome, self.b.resumo(f), False) for k, f in fichas[i:i + 25]])
                     for i in range(0, min(len(fichas), 100), 25)]
            return [*self.cabeca("🧛 Mestre", "Escolha um personagem para ver a tela dele e jogar por quem faltou.\n"
                                 "Para cuidar da mesa inteira, use `/mestre painel`."), *menus, regras]
        return [*self.cabeca("🧛 Você ainda não tem ficha aqui", "Peça ao Mestre para ligar você ao seu personagem. Só é preciso uma vez.\n"
                             "Depois, use `/ficha` de novo: os seus ataques, testes e magias aparecem prontos.\n\nEnquanto isso, dá para consultar as regras."), regras]

    def tela_vez(self, *_) -> list:
        return turno.cartao(self)

    def tela_nao(self, *_) -> list:
        return turno.tela_nao(self)

    def tela_atk(self, pagina="0", *_) -> list:
        lista = self.ataques()
        if not lista:
            return [*self.cabeca("⚔️ Atacar", "Nenhuma arma nem magia de ataque na sua ficha.\nPonha a arma na ficha do Ice5e, volte aqui e toque em "
                                 "**Ficha** e depois em **Atualizar**."), self.pe("atk.0")]
        quantas = -(-len(lista) // ATAQUES_POR_PAGINA)
        n = _pagina(pagina, quantas)
        quantos = f"Você faz **{self.f.ataques} ataques** quando usa a ação Atacar: toque uma vez para cada um." if self.f.ataques > 1 else ""
        com_nivel = {m["ataque"]: codigo(m["valor"]) for m in self.magias() if m["ataque"] and m["nivel"]}
        linhas = [ui.Section(f"**{nome[:100]}**" + f" ({jeito})" * bool(jeito) + f"\n{texto}", accessory=self.ao_lado(alvo, campos, com_nivel))
                  for alvo, campos, nome, jeito, texto in lista[n * ATAQUES_POR_PAGINA:(n + 1) * ATAQUES_POR_PAGINA]]
        return [*self.cabeca("⚔️ Atacar", quantos), *self.barra(f"atk.{n}"), *linhas, *self.virar("atk", n, quantas), self.pe(f"atk.{n}")]

    def tela_tes(self, *_) -> list:
        f, opcoes = self.f, []
        for k, (nome, atributo) in sorted(PERICIAS.items(), key=lambda p: (-f.pericia(p[0]), normalizar(p[1][0]))):
            p = f.c["skills"].get(k) or {}
            dito = ATRIBUTOS[atributo] + (" · especialista" if p.get("expertise") else " · treinada" if p.get("proficiency") else "")
            dito += " · desvantagem pela armadura" * (k == "stealth" and f.desvantagem_furtividade)
            opcoes.append((f"p-{k}", f"{nome} {com_sinal(f.pericia(k))}", dito, False))
        outros = [(f"a-{k}", f"{n} {com_sinal(f.teste_atributo(k))}", "Teste de atributo, sem perícia", False) for k, n in ATRIBUTOS.items()]
        outros.append(("ini", f"Iniciativa {com_sinal(f.iniciativa)}", "Para entrar na ordem do combate", False))
        outros += [(f"f-{codigo(t)}", f"{traducao.item(t)[:80]} {com_sinal(n + (f.mod('dexterity') if t == LADRAO else 0))}",
                    "Ferramenta · Destreza" if t == LADRAO else "Ferramenta · some o atributo que o Mestre pedir", False) for t, n in list(f.ferramentas.items())[:18]]
        return [*self.cabeca("🎲 Testar", "Escolha o que o Mestre pediu. As suas melhores perícias vêm primeiro."), *self.barra("tes"),
                *self.antes_da_iniciativa(), self.menu("tes", "p", "Escolha a perícia", opcoes), self.menu("tes", "a", "Atributo, iniciativa ou ferramenta", outros), self.pe("tes")]

    def tela_fer(self, cod="", *_) -> list:
        f = self.f
        t = next((t for t in f.ferramentas if codigo(t) == cod), None)
        if not t:
            raise ErroDeFicha("Essa ferramenta não está mais na sua ficha.")
        botoes = [self.botao(f"{n} {com_sinal(f.mod(k) + f.ferramentas[t])}", "tes", f"f-{cod}-{i}", AZUL) for i, (k, n) in enumerate(ATRIBUTOS.items())]
        return [*self.cabeca(f"🎲 {traducao.item(t)[:150]}", "Qual atributo o Mestre pediu?"), ui.ActionRow(*botoes[:3]), ui.ActionRow(*botoes[3:]),
                ui.ActionRow(self.voltar("tes"))]

    def tela_res(self, *_) -> list:
        f = self.f
        botoes = [self.botao(f"{n} {com_sinal(f.salvaguarda(k))}", "sal", k, AZUL) for k, n in ATRIBUTOS.items()]
        pesa = {}  # o que muda: em quais atributos
        for k, nome in ATRIBUTOS.items():
            s = self.b.situacao(f, "salvaguarda", k)
            for a in [f"desvantagem: {', '.join(s.desvantagens)}"] * bool(s.desvantagens) + s.avisos:
                pesa.setdefault(a, []).append(nome)
        avisos = [f"**{'Todos' if len(nomes) == len(ATRIBUTOS) else ' e '.join([', '.join(nomes[:-1])] * (len(nomes) > 1) + nomes[-1:])}** · {a}" for a, nomes in pesa.items()]
        texto = "Teste de resistência, também chamado de salvaguarda. Toque no atributo que o Mestre pediu." + "".join(f"\n⚠️ {a}." for a in avisos)
        return [*self.cabeca("🛡️ Resistir", texto), *self.barra("res"), ui.ActionRow(*botoes[:3]), ui.ActionRow(*botoes[3:]),
                ui.ActionRow(self.botao("Contra a morte", "mor", "res", VERMELHO, "⚰️", apagado=self.b.combate.testou_agora(self.chave))), self.pe("res")]

    def tela_mag(self, *_) -> list:
        f, espacos, lista = self.f, self.espacos(), self.magias()
        linhas = [f"Ataque mágico {com_sinal(f.conjuracao[0])} · Para resistir às suas magias: CD **{f.conjuracao[1]}**"] if f.conjuracao else []
        linhas += [f"Espaços de {n}º nível: {_bolinhas(*v)}" for n, v in espacos.items()]
        pecas = self.cabeca("✨ Magias", "\n".join(linhas) or ("" if lista else "Nenhuma magia na sua ficha."))
        menus = []
        for nivel in sorted({m["nivel"] for m in lista}):
            grupo = list({m["valor"]: m for m in sorted((m for m in lista if m["nivel"] == nivel), key=lambda m: not m["preparada"])}.values())
            for i in range(0, len(grupo), 25):
                parte = grupo[i:i + 25]
                opcoes = [(f"m.{codigo(m['valor'])}.0", m["nome"], " · ".join(
                    ["não preparada"] * (not m["preparada"]) + ["ataque"] * bool(m["ataque"]) + [f"o alvo resiste com {m['salva']}"] * bool(m["salva"])
                    + ["concentração"] * m["concentracao"] + ["ritual"] * m["ritual"]), False) for m in parte]
                nome = "Magias de" + f" {nivel}º nível" if nivel else "Truques (não gastam espaço)"
                menus.append(self.menu("sel", f"{nivel}-{i}", nome + (f", a partir de {parte[0]['nome']}" if len(grupo) > 25 else ""), opcoes))
        gastos = [self.botao("Recuperar espaços", "ir", "esp", emoji="🌙")] * any(r < t for r, t in espacos.values())
        return [*pecas, *menus[:14], self.pe("mag", *gastos)]

    def tela_m(self, cod="", pagina="0", usado="", *_) -> list:
        m, f, espacos = self.magia(cod), self.f, self.espacos()
        nivel, folhas = m["nivel"], _paginas(m["texto"] or "Não tenho o texto desta magia. Os botões funcionam; confira a regra com o Mestre.", 2000)
        n = _pagina(pagina, len(folhas))
        usado = usado if usado in [str(i) for i in range(nivel + 1, 10)] and nivel else ""  # lançada num espaço maior: o resto dela sai nesse nível
        fim = f".{usado}" * bool(usado)
        aqui = f"m.{cod}.{n}{fim}"
        # o texto da base já começa com nível, alcance e concentração
        topo = [] if m["texto"] else [f"{nivel}º nível" if nivel else "Truque"] + ["concentração"] * m["concentracao"] + ["ritual"] * m["ritual"]
        topo += [f"ataque {com_sinal(f.conjuracao[0])}"] if m["ataque"] else []  # quem não conjura não tem esse número
        topo += [f"o alvo resiste com {m['salva']}" + (f", CD {f.conjuracao[1]}" if f.conjuracao else "")] * bool(m["salva"])
        dito = [_frase(" · ".join(topo))] * bool(topo) + ["⚠️ Esta magia não está preparada na sua ficha."] * (not m["preparada"])
        if not f.conjuracao and (m["salva"] or re.search(r"ataque (?:de magia|mágico)|modificador de habilidade de conjuração", m["texto"], re.I)):
            dito.append("⚠️ A sua ficha não diz o atributo de conjuração: some à mão ou confira com o Mestre.")
        pecas = self.cabeca(f"✨ {m['nome'][:150]}", "\n".join(dito))
        lendo = not self.resultado  # depois de rolar, o que importa é o resultado: o texto volta com um toque
        if lendo:
            pecas.append(ui.TextDisplay(folhas[n]))
        usar = [self.botao(f"Usar de novo {i}º" if i == self.gastou else f"Usar {i}º ({restam} de {total})", "cas", f"{cod}.{i}.{restam}.a",
                           CINZA if i == self.gastou else VERDE, apagado=not restam)
                for i, (restam, total) in espacos.items() if i >= nivel] if nivel else []
        usar.append(self.botao(f"Sem gastar ({usado}º)" if usado else "Sem gastar espaço", "cas", f"{cod}.0.{usado or 0}.a") if nivel else self.botao("Usar", "cas", f"{cod}.0.0.a", VERDE))
        dados = [self.botao(f"{NOMES_DE_ROLAGEM.get(r['para'], 'Rolar')} {r['dados']}" + (f" {r['tipo']}" if r["tipo"] else ""), "cas", f"{cod}.0.{usado or 0}.{i}", emoji="🎲")
                 for i, r in enumerate(painel.lancada(m, inteiro(usado))["rolagens"]) if m["ataque"] or i]
        pecas += [*(self.barra(aqui) if m["ataque"] else []), *self.linhas(usar), *self.linhas(dados)]
        pe = [self.voltar("mag", "Magias"), self.voltar("ini", "Início"), *self.repetir(aqui)]
        if not m["ataque"]:  # nas de ataque, ele já está na barra
            pe.append(self.segredo(aqui))
        if lendo:
            pecas += self.virar(f"m.{cod}", n, len(folhas))
        else:
            pe.append(self.botao("Ler a magia", "ir", f"m.{cod}", emoji="📖"))
        return [*pecas, ui.ActionRow(*pe)]

    def tela_esp(self, *_) -> list:
        espacos = self.espacos()
        gastos = {n: v for n, v in espacos.items() if v[0] < v[1]}
        botoes = [self.botao(f"Devolver {n}º nível", "esp", f"{n}.{r}", AZUL) for n, (r, _) in gastos.items()]
        botoes += [self.botao("Todos (descanso)", "esp", "t." + "-".join(str(r) for r, _ in espacos.values()), VERDE, "🌙")] * bool(gastos)
        texto = "\n".join(f"Espaços de {n}º nível: {_bolinhas(*v)}" for n, v in espacos.items()) or "Sua ficha não tem espaços de magia."
        return [*self.cabeca("🌙 Recuperar espaços", texto + "\n-# Combine o descanso com o Mestre. Isto muda só aqui: marque o descanso no Ice5e também."),
                *self.linhas(botoes), ui.ActionRow(self.voltar("mag"))]

    def tela_hab(self, *_) -> list:
        tem, (ler, sem) = recursos.de(self.b, self.f), recursos.paginas(self.b, self.f)
        linhas = [f"**{_usos(r)}**" + (f" · volta no {recursos.VOLTA[r['volta']]}" if r["volta"] else "") for r in tem]
        usar = [self.botao(r["nome"] if len(r["nome"]) > CABE_NO_CELULAR - 5 else f"Usar {r['nome']}", *(("mod", f"u-{r['cod']}.{r['restam']}") if r["pontos"] and r["restam"] else ("uso", f"{r['cod']}.{r['restam']}")),
                           VERDE, apagado=not r["restam"]) for r in tem]
        textos = ["\n".join(linhas) or "Nenhuma habilidade com número de usos na sua ficha."]
        if fora := len(recursos.todos(self.b, self.f)) - len(tem):
            textos.append(f"-# Mais {fora} na sua ficha não couberam aqui. Controle no Ice5e.")
        textos += [f"-# Também na sua ficha, mas não tenho a página: {', '.join(sem)[:600]}."] * bool(sem)
        menus = [self.menu("sel", f"h{i}", "Como funciona?", [(f"r.{p}.0", n, "", False) for n, p in ler[i:i + 25]]) for i in range(0, min(len(ler), 75), 25)]
        return [*self.cabeca("💪 Habilidades"), ui.TextDisplay("\n".join(textos)), *self.linhas(usar), *menus,
                ui.ActionRow(self.voltar(), *[self.botao("Descanso", "ir", "des", emoji="🌙")] * bool(tem or self.espacos()), *[self.segredo("hab")] * bool(tem))]

    def tela_des(self, *_) -> list:
        """O que volta em cada descanso, antes de tocar."""
        linhas, botoes, tem = [], [], recursos.todos(self.b, self.f)
        gastou_espaco = any(r < total for r, total in self.espacos().values())
        falta = gastou_espaco or any(r["restam"] < r["total"] for r in tem)
        na_luta = self.b.combate.aberto and self.b.combate.vez and self.chave in self.b.combate.jogadores
        caiu = self.f.pv_maximo and painel.pv_de(self.b, self.f)[0] <= 0
        for letra, nome, curto in (("c", "Descanso curto", True), ("l", "Descanso longo", False)):
            usos, espacos = recursos.que_voltam(self.b, self.f, curto)
            volta = [r["nome"] for r in usos] + [f"espaços de {n}º nível" for n in espacos]
            linhas.append(f"**{nome}** devolve: {', '.join(volta) or ('nada do que você gastou' if falta else 'nada, está tudo cheio')}.")
            botoes.append(self.botao(nome, "des", f"{letra}.{self.marca_dos_gastos()}", VERDE, "🌙", apagado=not volta or self.sem_descanso(letra)))
        linhas += ["⚔️ Você está no meio de uma luta: descanse depois que ela acabar."] * bool(na_luta)
        linhas += ["⚰️ O descanso longo pede ao menos 1 PV no começo."] * bool(caiu)
        classes = [c.get("name") for c in self.f.classes]
        if gastou_espaco and "Warlock" in classes and len(classes) > 1:
            linhas.append("⚠️ Os espaços da **Magia de Pacto** voltam no descanso curto, mas com duas classes não sei quais são. Devolva em **Magias**.")
        # pontos se gastam de muitos em muitos: devolver de um em um pediria 20 toques
        devolver = [self.botao(f"+ {r['nome']}", "mod", f"d-{r['cod']}.{r['restam']}.{r['total']}") if r["pontos"] else self.botao(f"+1 {r['nome']}", "dev", f"{r['cod']}.{r['restam']}")
                    for r in recursos.de(self.b, self.f) if r["restam"] < r["total"]]
        return [*self.cabeca("🌙 Descanso", "\n".join(linhas) + "\n-# Combine com o Mestre: os PV e a exaustão são com ele. Gastou sem querer? Devolva nos botões abaixo. Isto muda só aqui: marque o descanso no Ice5e também."),
                ui.ActionRow(*botoes), *self.linhas(devolver), ui.ActionRow(self.voltar("hab"), self.voltar("ini", "Início"))]

    def sem_descanso(self, letra: str) -> bool:
        """No meio da luta não há descanso, e o longo pede ao menos 1 PV (PDF 187)."""
        c = self.b.combate
        return bool(c.aberto and c.vez and self.chave in c.jogadores or letra == "l" and self.f.pv_maximo and painel.pv_de(self.b, self.f)[0] <= 0)

    def marca_dos_gastos(self) -> str:
        return codigo(str([(r["cod"], r["restam"]) for r in recursos.de(self.b, self.f)] + sorted(self.espacos().items())))

    @staticmethod
    def em_uso(item: dict) -> list[str]:
        return ["equipado"] * bool(item.get("equipped")) + ["sintonizado"] * bool(item.get("attuned"))

    def _itens(self) -> list[tuple[str, dict]]:
        vistos, lista = {}, []
        for i in self.f.itens:
            c = codigo(i["name"])
            vistos[c] = vistos.get(c, 0) + 1
            lista.append((f"{c}-{vistos[c]}", i))
        return lista

    def tela_ite(self, pagina="0", *_) -> list:
        f, lista = self.f, self._itens()
        quantas = max(1, -(-len(lista) // ITENS_POR_PAGINA))
        n = _pagina(pagina, quantas)
        moedas = ", ".join(f"{v} {k}" for k, v in f.moedas.items()) or "nenhuma moeda"
        aqui = [(c, traducao.item(i["name"]), " · ".join([f"×{i.get('quantity', 1)}"[:20]] + self.em_uso(i))) for c, i in lista[n * ITENS_POR_PAGINA:(n + 1) * ITENS_POR_PAGINA]]
        pecas = self.cabeca("🎒 Itens" + (f" ({n + 1} de {quantas})" if quantas > 1 else ""), f"💰 {moedas}\n⚖️ {self.b.peso(f.peso)} de {self.b.peso(f.capacidade)}")
        pecas.append(ui.TextDisplay("\n".join(f"• {nome[:120]} {marcas}" for _, nome, marcas in aqui) or "Nenhum item na ficha."))
        tesouro = str((f.c.get("personality") or {}).get("treasure") or "").strip()
        if tesouro and n == quantas - 1:
            pecas.append(ui.TextDisplay(f"**Tesouro anotado na ficha**\n{tesouro[:900]}"))
        if aqui:
            pecas.append(self.menu("sel", str(n), "Ver um item", [(f"i.{c}.{n}", nome, marcas, False) for c, nome, marcas in aqui]))
        return [*pecas, *self.virar("ite", n, quantas), ui.ActionRow(self.voltar())]

    def tela_i(self, cod="", pagina="0", *_) -> list:
        i = next((i for c, i in self._itens() if c == cod), None)
        if not i:
            raise ErroDeFicha("Esse item não está mais na sua ficha.")
        pesa = numero(i.get("weight"))
        marcas = [f"Quantidade: {i.get('quantity', 1)}"[:40]] + [f"Peso: {self.b.peso(pesa)} cada"] * bool(pesa)
        marcas += self.em_uso(i)
        texto = "\n\n".join(filter(None, [traducao.descricao(i.get("description")), str(i.get("notes") or "").strip()])) or "A ficha não tem descrição deste item."
        return [*self.cabeca(f"🎒 {traducao.item(i['name'])[:150]}", " · ".join(marcas)), ui.TextDisplay(texto),
                ui.ActionRow(self.voltar(f"ite.{_pagina(pagina, 1000)}"))]

    def tela_reg(self, *_) -> list:
        comuns = [(f"q.{a}", _frase(a), "", False) for a in self.b.ASSUNTOS_COMUNS]
        estados = [(f"q.{c}", _frase(c), "", False) for c in (*sorted(CONDICOES.values(), key=normalizar), "exaustão")]
        return [*self.cabeca("📖 Regras", "Escolha um assunto, ou procure por palavra: regra, magia, arma, condição."),
                self.menu("sel", "c", "Assuntos mais comuns", comuns), self.menu("sel", "e", "O que faz cada condição", estados),
                ui.ActionRow(self.botao("Procurar", "mod", "reg", AZUL, "🔎"), self.voltar())]

    def tela_aju(self, *_) -> list:
        palavras = ("concentração", "reação", "ação bônus", "vantagem e desvantagem", "bônus de proficiência", "espaço de magia", "descanso curto",
                    "descanso longo", "crítico", "pontos de vida temporários")
        return [*self.cabeca("❔ Ajuda", "\n".join((
                    "🧭 **Chegou a sua vez?** **Meu turno** mostra o que dá para fazer.",
                    "⚔️ **Vai atacar?** Toque em **Atacar** e na arma. Saem o acerto e o dano; o Mestre diz se acertou.",
                    "🎲 **O Mestre pediu um teste?** Perícia ou atributo: **Testar**. Resistir a algo: **Resistir**.",
                    "✨ **Magia:** escolher só mostra. O espaço só é gasto quando você toca em **Usar**.",
                    "🙈 **Rolar em segredo:** só você e o Mestre veem.",
                    "", "**CA** é o número que o ataque precisa alcançar para acertar você.",
                    "**CD** é o número que você precisa alcançar num teste."))),
                self.menu("sel", "a", "O que quer dizer…", [(f"q.{p}", _frase(p), "", False) for p in palavras]),
                ui.ActionRow(self.voltar(), self.botao("Regras", "ir", "reg", emoji="📖"), self.botao("Pausa", "ir", "pau", emoji="⏸️"))]

    def tela_pau(self, *_) -> list:
        return [*self.cabeca("⏸️ Pedir uma pausa", "Precisa parar um pouco, ou a cena passou do ponto para você? Eu aviso a mesa **sem dizer quem pediu**, e ninguém precisa explicar.\n"
                             "-# O aviso sai neste canal. Se este canal é só seu, abra a `/ficha` no canal da mesa."),
                ui.ActionRow(self.botao("Avisar a mesa", "pau", "", AZUL, "⏸️", quem="", ultima=""), self.voltar())]

    def tela_r(self, qual="", pagina="0", *_) -> list:
        entradas = self.b.regras.entradas
        i = int(qual) if qual.isascii() and qual.isdigit() else -1
        if not 0 <= i < len(entradas):
            raise ErroDeFicha("Não achei essa página. Procure de novo.")
        folhas = _paginas(limpo(entradas[i]["texto"]), 2600)
        n = _pagina(pagina, len(folhas))
        pecas = self.cabeca(f"📖 {self.b.regras.rotulo(entradas[i])}" + (f" ({n + 1} de {len(folhas)})" if len(folhas) > 1 else ""))
        pecas += [ui.TextDisplay(folhas[n]), ui.TextDisplay(f"-# {self.b.painel_regra(f'#{i}').footer.text}")]
        if self.vejam:
            pecas.append(self.menu("sel", "v", "Não era isso? Veja também", [(f"r.{v}.0", self.b.regras.rotulo(entradas[v]), "", False) for v in self.vejam]))
        return [*pecas, *self.virar(f"r.{i}", n, len(folhas)), ui.ActionRow(self.voltar("reg", "Regras"), self.botao("Procurar", "mod", "reg", emoji="🔎"),
                                                                            self.botao("Mostrar à mesa", "pub", str(i), emoji="📢")),
                ui.ActionRow(self.voltar("ini", "Início"))]

    def tela_fic(self, *_) -> list:
        f, e = self.f, self.b.painel_ficha(self.f)
        corrigir, _ = analisar(f)
        # as perícias em linha corrida: uma por linha enchia três telas de celular
        texto = "\n\n".join(f"**{c.name}**\n{c.value.replace(chr(10), ' · ') if c.name == 'Perícias' else c.value}" for c in e.fields if c.name != "Combate")
        return [*self.cabeca(f"📜 {discord.utils.escape_markdown(f.nome)}", f"{e.description}\n{e.fields[0].value}\n-# {e.footer.text}"),
                *[ui.ActionRow(self.botao("Contar para a mesa", "niv", str(self.subiu), VERDE, "🎉"), self.botao("Ver habilidades", "ir", "hab", emoji="💪"))
                  for _ in range(bool(self.subiu))],
                ui.ActionRow(self.botao("Atualizar", "upd", "", AZUL, "🔄"), self.botao("Conferir" + (f" ({len(corrigir)})" if corrigir else ""), "ir", "con", emoji="🔎"),
                             self.botao("Link do Ice5e", "ir", "lin", emoji="🔗")), ui.TextDisplay(texto), ui.ActionRow(self.voltar())]

    def tela_con(self, *_) -> list:
        return [*self.cabeca("🔎 Conferência da ficha", "Corrija no Ice5e e depois toque em **Atualizar**."), ui.TextDisplay(self.b.painel_analise(self.f).description),
                ui.ActionRow(self.voltar("fic", "Ficha"), self.botao("Atualizar", "upd", "", AZUL, "🔄"), self.voltar("ini", "Início"))]

    def tela_lin(self, *_) -> list:
        tem = bool(self.b.links.de(self.chave))
        antes = "✅ Já tenho o seu link. Só cole outro se ele mudou.\n\n" if tem else "Com ele, eu busco a sua ficha sozinho. "
        return [*self.cabeca("🔗 Link de dados do Ice5e", antes + SEM_LINK),
                ui.ActionRow(self.botao("Colar o link", "mod", "lin", CINZA if tem else AZUL, "📋"), self.voltar("fic")),
                ui.TextDisplay(("✅ Já tenho o seu link de escrita.\n" if self.b.links.escrita(self.chave) else "") + ESCRITA), ui.ActionRow(self.botao("Link de escrita", "mod", "esc", emoji="✍️"))]


TELAS = {n.removeprefix("tela_") for n in vars(Tela) if n.startswith("tela_")}


# --- jogadas: cada uma devolve (tela seguinte, quadros para a mesa) ---------------------------------
async def _rolar(t: Tela, comando, acao: str, alvo: str, tela: str, **campos) -> tuple[str, list]:
    j = Jogada(t.it, t.f)
    await comando(j, **campos)
    return _rolou(t, j, tela, f"{acao}~{alvo}~{t.e.vantagem}{_de_sempre(t.e.soma)}")


def _o_que_faltou(t: Tela, j: Jogada, acao: str) -> tuple | None:
    """(jogada, total, secreto), se ainda dá para somar o dado esquecido sem rolar o d20 de novo."""
    if acao not in OUTRO_DADO or "b" in t.e.soma.split("o")[0] or len(j.quadros) != 1:
        return None
    totais = re.findall(r"^(?:# |\*\*Ataque: )(-?\d{1,3})(?:\*\*)?(.*)$", j.quadros[0].description or "", re.M)
    return (acao, int(totais[0][0]), int(t.e.secreto)) if len(totais) == 1 and not totais[0][1] else None  # 20 ou 1 natural: o dado não muda nada


async def somar_depois(t: Tela, alvo: str, _) -> tuple[str, list]:
    m = re.fullmatch(r"(tes|sal|atk)\.(-?\d{1,3})\.([01])\.(tes|res|atk|mag|ini)", alvo, re.ASCII)
    if not m:
        raise ErroDeFicha(TELA_ANTIGA)
    nome, r, j = OUTRO_DADO[m[1]], rolar("1d4"), Jogada(t.it, t.f)
    t.e = replace(t.e, secreto=m[3] == "1")
    ultima = t.nome_da_ultima()
    await t.b.responder(j, "rolagem", t.b.painel(f"➕ {t.f.nome} soma {nome}" + (f": {ultima}" if ultima else ""),
                                                 f"# {int(m[2]) + r.total}\n{'Ataque: ' if m[1] == 'atk' else ''}era {m[2]}, + {r.detalhe}"), t.e.secreto, t.f)
    return _rolou(t, j, m[4], t.e.ultima)


def _rolou(t: Tela, j: Jogada, tela: str, ultima: str) -> tuple[str, list]:
    secreto, t.esqueci = t.e.secreto, _o_que_faltou(t, j, ultima.split("~")[0]) if j.quadros and not j.quadros[0].title.startswith(("➕", "💪")) else None
    t.resultado = "\n".join([f"**{q.title}**\n{q.description}" for q in j.quadros] + j.recados)
    # vantagem ou segredo esquecido ligado estraga o turno seguinte
    t.e = replace(t.e, vantagem="n", soma="", secreto=False, ultima=ultima if len(ultima) <= 40 else "")
    return tela, [] if secreto else j.quadros  # secreto: já está na tela, e o Mestre vê no histórico


def _modo(t: Tela) -> dict:
    return {"vantagem": VANTAGENS[t.e.vantagem], "secreto": t.e.secreto}


async def atacar(t: Tela, alvo: str, _) -> tuple[str, list]:
    lista = t.ataques()
    n = next((i for i, a in enumerate(lista) if a[0] == alvo), None)
    if n is None:
        raise ErroDeFicha("Esse ataque não está mais na sua ficha. Escolha de novo.")
    nao = t.nao_entra(lista[n][1].get("item"))
    t.aviso = "\n".join(f"⚠️ {dito}" for letra, dito in nao.items() if letra in t.e.soma.split("o")[0])
    acerto, dano = t.extras(*nao)
    # Rajada Mística: todos os feixes do nível saem no mesmo toque
    if magia := next((m for m in t.magias() if not lista[n][1].get("item") and m["valor"] == lista[n][1]["arma"] and m["ataque"]), None):
        lista[n][1]["magia"] = painel.lancada(magia)
    saida = await _rolar(t, t.b.atacar_com, "atk", alvo, f"atk.{n // ATAQUES_POR_PAGINA}", **lista[n][1], **_modo(t), acerto_extra=acerto, dano_extra=dano)
    t.resultado += conta.dizer(conta.arma(t.f, a) if (a := lista[n][1].get("item")) else conta.magia(t.f), " do ataque")
    return saida


async def testar(t: Tela, alvo: str, valores: list) -> tuple[str, list]:
    qual = valores[0] if valores else alvo
    if qual == "ini":
        return await iniciativa(t, "tes", [])
    tipo, _, resto = qual.partition("-")
    if tipo == "f":
        cod, _, i = resto.partition("-")
        ferramenta = next((f for f in t.f.ferramentas if codigo(f) == cod), None)
        if not ferramenta:
            raise ErroDeFicha("Essa ferramenta não está mais na sua ficha.")
        if ferramenta != LADRAO and i not in tuple("012345"):
            return f"fer.{cod}", []
        campos, partes = {"qual": "ferramenta", "ferramenta": ferramenta, "atributo": list(ATRIBUTOS)[int(i)] if i in tuple("012345") else ""}, []
    elif f"{tipo}:{resto}" in t.b.TESTES:
        campos, partes = {"qual": f"{tipo}:{resto}"}, conta.pericia(t.f, resto) if resto in PERICIAS else conta.atributo(t.f, resto) if resto in ATRIBUTOS else []
    else:
        raise ErroDeFicha("Não achei esse teste. Escolha de novo.")
    saida = await _rolar(t, t.b.cmd_teste.callback, "tes", qual, "tes", extra=t.extras()[0], **campos, **_modo(t))
    t.resultado += conta.dizer(partes)
    return saida


async def resistir(t: Tela, alvo: str, _) -> tuple[str, list]:
    if alvo not in ATRIBUTOS:
        raise ErroDeFicha("Escolha um dos seis atributos.")
    saida = await _rolar(t, t.b.cmd_salvaguarda.callback, "sal", alvo, "res", atributo=alvo, extra=t.extras()[0], **_modo(t))
    t.resultado += conta.dizer(conta.salvaguarda(t.f, alvo))
    return saida


async def morte(t: Tela, alvo: str, _) -> tuple[str, list]:
    tela = "ini" if alvo == "ini" else "res"
    return await _rolar(t, t.b.cmd_morte.callback, "mor", tela, tela, extra=t.extras()[0], **_modo(t))


async def iniciativa(t: Tela, alvo: str, _) -> tuple[str, list]:
    antes, tela = t.e, "tes" if alvo == "tes" else "ini"
    t.e = replace(antes, secreto=False)
    tela, quadros = await _rolar(t, t.b.iniciativa_de_um, "ini", alvo, tela, ficha=t.f, vantagem=VANTAGENS[antes.vantagem])
    t.e = replace(t.e, secreto=antes.secreto, ultima=antes.ultima)
    return tela, quadros


async def conjurar(t: Tela, alvo: str, _) -> tuple[str, list]:
    cod, nivel_do_espaco, restavam, qual = (alvo.split(".") + [""] * 4)[:4]
    b, f, m, espaco = t.b, t.f, t.magia(cod), inteiro(nivel_do_espaco)
    indice = 0 if qual == "a" else inteiro(qual, -1)
    if indice < 0 or qual != "a" and indice >= len(m["rolagens"]):
        raise ErroDeFicha("Essa magia mudou na sua ficha. Escolha de novo.")
    dito, usado = "", espaco or min(9, inteiro(restavam))  # sem gastar, o segundo número é o nível em que ela foi lançada
    if espaco:
        nivel = painel.conferir_espaco(b, f, m["valor"], espaco)
        restam = t.espacos()[espaco][0]
        if not restam or str(restam) != restavam:
            raise ErroDeFicha("Os seus espaços de magia mudaram desde que esta tela abriu. Nada foi gasto agora: confira e toque de novo.")
        dito = painel.descontar(b, f, nivel, espaco, m["falta"])  # antes dos dados: se não der para gravar, nada foi rolado
    j, faltou = Jogada(t.it, f), None
    if qual == "a" and m["ataque"]:
        acerto, dano = t.extras("f", "r")
        await b.atacar_com(j, arma=m["ataque"], magia=painel.lancada(m, usado) | {"nota": painel.concentrar(b, f, m)}, **_modo(t), acerto_extra=acerto, dano_extra=dano)
        faltou = _o_que_faltou(t, j, "atk")
    else:
        await painel.conjurar(b, j, None, f.nome, m["valor"], rolagem=indice, secreto=t.e.secreto, no_nivel=usado)
    saida = _rolou(t, j, f"m.{cod}.0.{usado}", "" if espaco else f"cas~{alvo}~{t.e.vantagem}{_de_sempre(t.e.soma)}")
    t.esqueci = faltou
    if dito:
        t.resultado += f"\n✨ {dito}"
        t.gastou = espaco
        if len(m["rolagens"]) > (not m["ataque"]):
            t.resultado += "\n-# Os outros dados desta magia estão nos botões 🎲, sem gastar outro espaço."
    return saida


async def repetir(t: Tela, alvo: str, _) -> tuple[str, list]:
    acao, destino, modo = (t.e.ultima.split("~") + ["", ""])[:3]
    if acao not in ("atk", "tes", "sal", "mor", "cas") or not re.fullmatch(rf"[nvd]{_SOMA}", modo) or acao == "cas" and not re.fullmatch(r"\w+\.0\.\d\.\w+", destino):
        raise ErroDeFicha("Não sei mais qual foi a última jogada. Escolha de novo.")
    t.e = replace(t.e, vantagem=modo[0], soma=_de_sempre(modo[1:]))
    _, quadros = await ACOES[acao](t, destino, [])
    return alvo, quadros  # fica na tela em que a pessoa estava


async def publicar(t: Tela, alvo: str, _) -> tuple[str, list]:
    e = t.b.painel_regra(f"#{alvo}") if re.fullmatch(r"\d{1,5}", alvo, re.ASCII) and int(alvo) < len(t.b.regras.entradas) else None
    if not e:
        raise ErroDeFicha("Não achei essa página. Procure de novo.")
    t.aviso = "📢 Mostrei esta regra para a mesa."
    return f"r.{alvo}.0", [e]


async def devolver(t: Tela, alvo: str, _) -> tuple[str, list]:
    qual, _, tinha = alvo.partition(".")
    espacos, f, n = t.espacos(), t.f, inteiro(qual)
    mudou = ErroDeFicha("Os seus espaços mudaram desde que esta tela abriu. Confira e toque de novo.")
    if qual == "t":
        if tinha != "-".join(str(r) for r, _ in espacos.values()):
            raise mudou
        t.b.combate.mudar_espacos(t.chave, f.versao, {n: total for n, (_, total) in espacos.items()}, f"descanso de {f.nome}")
        t.aviso = "🌙 Todos os espaços de magia voltaram."
        return "mag", []
    if n not in espacos or str(espacos[n][0]) != tinha or espacos[n][0] >= espacos[n][1]:
        raise mudou
    t.b.combate.mudar_espaco(t.chave, f.versao, n, espacos[n][0] + 1, f"espaços de {f.nome}")
    t.aviso = f"🌙 Um espaço de {n}º nível voltou."
    return "esp" if any(r < total for r, total in t.espacos().values()) else "mag", []


# --- habilidades com número de usos -----------------------------------------------------
def _recurso(t: Tela, alvo: str) -> dict:
    cod, _, tinha = alvo.partition(".")
    r = next((r for r in recursos.de(t.b, t.f) if r["cod"] == cod), None)
    if not r or str(r["restam"]) != tinha:
        raise ErroDeFicha("Os seus usos mudaram desde que esta tela abriu, e nada foi gasto. Confira e toque de novo.")
    return r


async def usar(t: Tela, alvo: str, _, quantos: int = 1) -> tuple[str, list]:
    r = _recurso(t, alvo)
    if not 0 < quantos <= r["restam"]:
        raise ErroDeFicha(f"Você tem {r['restam']} de {r['total']} em {r['nome']}. Nada foi gasto.")
    t.b.combate.mudar_espacos(t.chave, t.f.versao, {}, f"{r['nome']} de {t.f.nome}", {r["cod"]: r["restam"] - quantos})
    gastou = f"Gastou {quantos} ponto{'s' * (quantos > 1)}. " if r["pontos"] else ""
    gastou += f"Isso cura até **{quantos} PV**. Diga ao Mestre quem recebeu.\n" if r["ingles"] == "lay on hands" else ""
    j = Jogada(t.it, t.f)
    await t.b.responder(j, "rolagem", t.b.painel(f"💪 {t.f.nome} usa {r['nome']}"[:250], f"{gastou}Restam {r['restam'] - quantos} de {r['total']}."), t.e.secreto, t.f)
    return _rolou(t, j, "hab", t.e.ultima)


async def usar_pontos(t: Tela, alvo: str, _) -> tuple[str, list]:
    escrito = _escrito(t.it.data).get("pontos", "").strip()
    if not re.fullmatch(r"\d{1,3}", escrito, re.ASCII):
        raise ErroDeFicha("Escreva só o número de pontos, como 5. Nada foi gasto.")
    return await usar(t, alvo, None, int(escrito))


async def devolver_uso(t: Tela, alvo: str, _, quantos: int = 1) -> tuple[str, list]:
    r = _recurso(t, alvo)
    if quantos := min(quantos, r["total"] - r["restam"]):
        t.b.combate.mudar_espacos(t.chave, t.f.versao, {}, f"{r['nome']} de {t.f.nome}", {r["cod"]: r["restam"] + quantos})
        t.aviso = f"🌙 {'Voltou' if quantos == 1 else 'Voltaram'} {quantos} em {r['nome']}: {r['restam'] + quantos} de {r['total']}."
    return "des", []


async def devolver_pontos(t: Tela, alvo: str, _) -> tuple[str, list]:
    escrito = _escrito(t.it.data).get("pontos", "").strip()
    if not re.fullmatch(r"\d{1,3}", escrito, re.ASCII) or not int(escrito):
        raise ErroDeFicha("Escreva só o número de pontos, como 5. Nada mudou.")
    return await devolver_uso(t, alvo, None, int(escrito))


async def descansar(t: Tela, alvo: str, _) -> tuple[str, list]:
    letra, _, marca = alvo.partition(".")
    if letra not in ("c", "l") or marca != t.marca_dos_gastos():
        raise ErroDeFicha("Os seus gastos mudaram desde que esta tela abriu. Confira e toque de novo.")
    if t.sem_descanso(letra):
        raise ErroDeFicha("Agora não dá para descansar: há uma luta acontecendo, ou você está com 0 PV.")
    usos, espacos = recursos.que_voltam(t.b, t.f, letra == "c")
    nome = "curto" if letra == "c" else "longo"
    t.b.combate.mudar_espacos(t.chave, t.f.versao, espacos, f"descanso {nome} de {t.f.nome}", {r["cod"]: r["total"] for r in usos})
    t.aviso = f"🌙 Descanso {nome}: voltou o que estava na lista."
    return "hab", []


# --- o resto: trocar de tela, menus e janelas ----------------------------------------
async def ir(t: Tela, alvo: str, _) -> tuple[str, list]:
    return alvo, []


async def escolher(t: Tela, alvo: str, valores: list) -> tuple[str, list]:
    qual = str(valores[0]) if valores else "q.teste de morte" if alvo == "morte" else "ini"
    if qual.startswith("q."):
        return procurar(t, qual[2:])
    if qual.startswith("r."):
        anotar_regra(t, qual.split(".")[1])
    return qual, []


def anotar_regra(t: Tela, qual: str) -> None:
    if re.fullmatch(r"\d{1,5}", qual, re.ASCII) and int(qual) < len(t.b.regras.entradas):
        t.b.anotar(t.it, "consulta", f"📖 {t.b.regras.rotulo(t.b.regras.entradas[int(qual)])}", "", t.f)


async def pausar(t: Tela, _, __) -> tuple[str, list]:
    """Sem nome em lugar nenhum: nem no aviso, nem no histórico. Vai direto ao canal, porque a resposta a um toque mostra de onde ele saiu."""
    try:
        await t.it.client.get_partial_messageable(t.it.channel_id).send(embed=t.b.painel("⏸️ Pausa", (
            "Alguém da mesa pediu para parar um pouco. Não é preciso explicar.\nRespirem, bebam uma água, e o Mestre retoma quando todos estiverem bem.")))
    except FALHOU as erro:
        log.warning("A pausa não chegou ao canal: %s", type(erro).__name__)
        t.aviso = "⚠️ Não consegui avisar neste canal. Mande uma mensagem particular ao Mestre."
        return "pau", []
    t.aviso = "⏸️ Avisei a mesa, sem dizer quem pediu."
    return "ini", []


async def contar_nivel(t: Tela, alvo: str, _) -> tuple[str, list]:
    if alvo != str(t.f.nivel):
        raise ErroDeFicha("A sua ficha mudou de nível de novo. Abra a `/ficha`.")
    festa = t.b.painel(f"🎉 {t.f.nome} chegou ao nível {alvo}!", t.b.resumo(t.f))
    festa.color, t.aviso = t.b.DOURADO, "🎉 Contei para a mesa."
    return "fic", [festa]


def procurar(t: Tela, busca: str) -> tuple[str, list]:
    achados = t.b.regras.buscar(busca, 6)
    if not achados:
        t.b.anotar(t.it, "consulta", "📖 Não encontrei", busca[:200], t.f)
        t.aviso = ("⚠️ Não encontrei. Tente com outras palavras. A minha base não tem o livro inteiro, "
                   "então isso não quer dizer que a regra não existe: na dúvida, pergunte ao Mestre.")
        return "reg", []
    t.vejam = achados[1:]
    anotar_regra(t, str(achados[0]))
    return f"r.{achados[0]}.0", []


async def condicao(t: Tela, alvo: str, _) -> tuple[str, list]:
    return procurar(t, CONDICOES.get(alvo, "exaustão"))


async def procurei(t: Tela, _, __) -> tuple[str, list]:
    return procurar(t, _escrito(t.it.data).get("busca", ""))


async def somar(t: Tela, alvo: str, valores: list) -> tuple[str, list]:
    digitado = t.e.soma[t.e.soma.index("o"):] if "o" in t.e.soma else ""
    t.e = replace(t.e, soma="".join(v for v in "bifrm" if v in valores) + digitado)
    return alvo, []


async def somei(t: Tela, alvo: str, _) -> tuple[str, list]:
    dito = _escrito(t.it.data)
    acerto, dano = _expressao(dito.get("acerto", "")), _expressao(dito.get("dano", ""))
    t.e = replace(t.e, soma=t.e.soma.split("o")[0] + (f"o{acerto}_{dano}" if acerto or dano else ""))
    return alvo, []


async def personagem(t: Tela, _, valores: list) -> tuple[str, list]:
    novo = Tela(t.b, t.it, Estado(quem=(valores or [""])[0], jogada=t.e.jogada))
    t.e, t.f = novo.e, novo.f
    return "ini", []


async def _buscar(t: Tela, url: str, guardar: bool) -> tuple[str, list]:
    b, f, chave = t.b, t.f, t.chave
    gastou = b.combate.gastos.get(chave, {}).get("versao") == f.versao
    await t.it.response.defer()  # o Ice5e pode demorar
    try:
        texto, _ = await b.buscar_pelo_link(t.it, chave, url)
    except ErroDeFicha as erro:
        if isinstance(erro, ErroDeLink) and not guardar:
            b.anotar(t.it, "ficha", f"Link não funcionou: {f.nome}", str(erro), f)
        t.aviso = f"⚠️ {erro}\nContinuo com a ficha de {b.hora(f.exportada)}."
        return "lin" if guardar else "fic", []
    if guardar:
        b.links.guardar(chave, url)
        b.anotar(t.it, "ficha", f"Link de dados: {f.nome}", "Link cadastrado.", f)
    t.f = b.arquivo.fichas[chave]
    t.resultado = ("🔗 Link guardado.\n" if guardar else "") + f"✅ Direto do Ice5e:\n{texto}"
    if t.f.nivel > f.nivel:
        t.subiu = t.f.nivel
        t.resultado = f"🎉 **{discord.utils.escape_markdown(t.f.nome)} chegou ao nível {t.f.nivel}!**\n{t.resultado}"
    if gastou and t.f.versao != f.versao:
        t.resultado += "\n⚠️ Os espaços de magia voltaram ao que está marcado no Ice5e."
    return "fic", []


async def atualizar(t: Tela, _, __) -> tuple[str, list]:
    url = t.b.links.de(t.chave)
    return await _buscar(t, url, False) if url else ("lin", [])


async def colei(t: Tela, _, __) -> tuple[str, list]:
    return await _buscar(t, limpar(_escrito(t.it.data).get("endereco", "")), True)


async def colei_escrita(t: Tela, _, __) -> tuple[str, list]:
    t.b.guardar_escrita(t.it, t.f, _escrito(t.it.data).get("endereco", ""))
    t.resultado = "✍️ Link de escrita guardado. Depois da luta, olhe o cartão na sua ficha do Ice5e."
    return "fic", []


ACOES = {"atk": atacar, "tes": testar, "sal": resistir, "mor": morte, "ini": iniciativa, "cas": conjurar, "rep": repetir, "pub": publicar, "esp": devolver, "uso": usar, "ju": usar_pontos, "dev": devolver_uso, "jd": devolver_pontos, "mai": somar_depois, "niv": contar_nivel, "pau": pausar, "des": descansar,
         "ir": ir, "sel": escolher, "x": somar, "per": personagem, "cnd": condicao, "upd": atualizar, "jr": procurei, "jx": somei, "jl": colei, "je": colei_escrita}
SEM_FICHA = {"ir", "sel", "pub", "per", "jr", "pau"}
DEPOIS_DO_ERRO = {"atk": "atk.0", "tes": "tes", "sal": "res", "mor": "res", "cas": "mag", "esp": "esp", "uso": "hab", "ju": "hab", "dev": "des", "jd": "des", "des": "des", "pub": "reg", "jr": "reg", "jl": "lin", "je": "lin"}


def toque(pedido: dict) -> str | None:
    """O nome deste toque, se ele for uma jogada: a mensagem, o botão e a opção do menu. A cada jogada os botões mudam de nome."""
    dados = pedido.get("data") or {}
    nome = str(dados.get("custom_id"))
    if not nome.startswith(PREFIXO) or nome.split(":")[1] not in JOGADAS:
        return None
    return ":".join([str((pedido.get("message") or {}).get("id")), nome, *map(str, dados.get("values") or [])])


def repetido(it) -> bool:
    nome = toque({"data": it.data, "message": {"id": getattr(it.message, "id", None)}})
    if not nome:
        return False
    agora, chave = time.monotonic(), (it.user.id, nome)
    for k in [k for k, quando in recentes.items() if agora - quando > 3]:
        del recentes[k]
    if chave in recentes:
        return True
    recentes[chave] = agora
    return False


def _depois_do_erro(t: Tela, partes: list[str]) -> ui.LayoutView:
    """Volta para a tela de onde o toque saiu, com o aviso no alto. Se nem ela abrir, vai para o início."""
    acao, alvo = (partes[1], partes[3]) if len(partes) == 4 else ("", "")
    voltas = [f"m.{alvo.split('.')[0]}.0"] * (acao == "cas") + [alvo] * (acao in ("x", "jx", "rep")) + [DEPOIS_DO_ERRO.get(acao, "ini"), "ini"]
    for tela in voltas:
        try:
            return t.montar(tela)
        except ErroDeFicha:
            continue
    raise ErroDeFicha(TELA_ANTIGA)


async def _mostrar(it, view: ui.LayoutView) -> None:
    mostrar = it.edit_original_response if it.response.is_done() else it.response.edit_message
    try:
        await mostrar(view=view, allowed_mentions=NINGUEM)
    except FALHOU as erro:  # passou do prazo ou caiu a rede: a jogada ainda precisa chegar à mesa
        log.warning("A tela não chegou: %s", type(erro).__name__)


async def clique(b, it, faltam: int = 0) -> None:
    """Qualquer toque ou janela da /ficha. faltam: quantas vezes ainda dá para tentar, se outra cópia gravar no mesmo instante."""
    dados, nome = it.data, it.data["custom_id"]
    if j := janela(dados):
        return await it.response.send_modal(j)
    partes, t, quadros, tela = nome.split(":", 3), Tela(b, it, Estado()), [], ""
    try:
        if len(partes) != 4 or partes[1] not in ACOES:
            raise ErroDeFicha(TELA_ANTIGA)
        _, acao, estado, alvo = partes
        t = Tela(b, it, Estado.ler(estado))
        if t.mestre and Estado.ler(estado).quem != t.e.quem:  # senão a jogada sairia pela ficha do próprio Mestre
            raise ErroDeFicha("Esse personagem não está mais na mesa. Escolha outro.")
        tela, desta = "ini", t.e.jogada
        if t.f or acao in SEM_FICHA:
            tela, quadros = await ACOES[acao](t, alvo, dados.get("values") or [])
        if acao in JOGADAS:
            t.e = t.e.depois(desta)
        await _mostrar(it, t.montar(tela))  # grava antes de mostrar
    except (ErroDeFicha, ErroDeDado) as erro:
        if isinstance(erro, Conflito) and faltam and not it.response.is_done():
            raise  # quem chamou relê e tenta de novo
        lote.descartar()
        t.f = Tela(b, it, t.e).f  # a ficha que está mesmo gravada
        t.aviso, t.resultado, t.gastou, quadros, t.e = f"⚠️ {erro}", "", 0, [], t.e.depois(t.e.jogada)  # nada foi rolado: tocar de novo vale
        await _mostrar(it, _depois_do_erro(t, partes))
    if quadros:
        await _mandar_para_a_mesa(t, tela, quadros, partes[1])


async def _mandar_para_a_mesa(t: Tela, tela: str, quadros: list, acao: str) -> None:
    """Os dados já caíram: se a resposta comum falhar, vai direto ao canal; se nem isso der, a tela e o histórico dizem."""
    it, fila = t.it, list(quadros)
    canal = lambda **k: it.client.get_partial_messageable(it.channel_id).send(**k)  # noqa: E731
    for mandar in (it.followup.send, canal):
        try:
            while fila:
                await mandar(embed=fila[0])
                fila.pop(0)
            return
        except FALHOU as erro:
            log.warning("Não chegou ao canal: %s", type(erro).__name__)
    if acao == "pub":
        t.aviso = "⚠️ Não consegui mostrar esta regra para a mesa. Tente de novo."
    else:
        t.aviso = "⚠️ A jogada valeu, mas não consegui mostrar para a mesa. Diga o resultado em voz alta."
        for q in fila:
            t.b.anotar(it, "rolagem", f"⚠️ Não apareceu no Discord: {q.title}", q.description or "", t.f)
    await _mostrar(it, t.montar(tela))
