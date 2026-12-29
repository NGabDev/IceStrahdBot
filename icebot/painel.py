"""Painel do Mestre: uma página no navegador, servida pelo próprio bot e só para este PC.

Cada botão chama o mesmo comando que existe no Discord, com um Pedido no lugar da interação. Assim as regras, os arquivos
gravados e o histórico são os mesmos dos dois lados.
"""
import asyncio
import copy
import json
import logging
import re
import time
from contextlib import nullcontext
from datetime import date
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit

from aiohttp import web

from . import dificuldade, lote, magias, luta
from .analise import analisar, ca
from .sessoes import MAX_NOTAS
from .combate import CONFERE, INCAPAZ, MAX_TEXTO, _morte_certa, abalar
from .condicoes import CONDICOES, contra, no_alvo, situacao
from .dados import ErroDeDado, rolar, rolar_d20, sortear
from .fichas import ATRIBUTOS, MAX_BYTES, PERICIAS, ErroDeFicha, Ficha, inteiro, normalizar
from .historico import TIPOS
from .traducao import item

PORTA = 47116
ARQUIVOS = {"/": "index.html", "/painel.css": "painel.css", "/painel.js": "painel.js"}
PASTA = Path(__file__).resolve().parent.parent / "painel"
SEGURANCA = {"Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; "
                                        "base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
             "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Cache-Control": "no-store"}
log = logging.getLogger("icestrahdbot")


class Pedido:
    """Faz o papel da interação do Discord. O que seria público vai para o canal escolhido; sem canal, só o Mestre vê."""
    guild_id = message = command = None

    def __init__(self, canal=None, ficha: Ficha | None = None):
        self.canal, self.ficha = canal, ficha
        self.user = SimpleNamespace(id=0, display_name="Mestre (painel)")
        self.permissions = SimpleNamespace(manage_guild=True)
        self.response = SimpleNamespace(send_message=self._mandar, defer=self._esperar, is_done=lambda: False)
        self.followup = SimpleNamespace(send=self._mandar)
        self.mensagens, self.enviado, self.aviso, self.testes = [], False, "", []

    async def _esperar(self, **_) -> None:
        pass

    async def _mandar(self, texto: str = "", *, embed=None, ephemeral: bool = False) -> None:
        if texto:
            self.mensagens.append({"titulo": "", "texto": texto, "campos": [], "rodape": ""})
        if embed:
            self.mensagens.append(quadro(embed))
        if not ephemeral:
            await self.publicar(texto, embed)

    async def publicar(self, texto: str = "", embed=None, **mais) -> None:
        if not self.canal:
            return
        await lote.confirmar()  # a mesa não pode ver uma jogada que não valeu
        try:
            await self.canal.send(texto or None, embed=embed, **mais)
            self.enviado = True
        except ErroDeFicha:  # não gravou: então não está feito
            raise
        except Exception as erro:  # os dados já rolaram: o resultado tem de aparecer no painel de qualquer jeito
            log.warning("O painel não conseguiu escrever no canal: %s", type(erro).__name__)
            self.aviso = "Está feito, mas não consegui mandar para o canal do Discord."


def quadro(e) -> dict:
    return {"titulo": e.title or "", "texto": e.description or "", "campos": [[c.name, c.value] for c in e.fields],
            "rodape": e.footer.text or ""}


# --- comandos ------------------------------------------------------------------
def texto(limite=200, obrigatorio=False):
    return lambda v: isinstance(v, str) and len(v) <= limite and (bool(v.strip()) or not obrigatorio), obrigatorio


def um_de(valores, obrigatorio=False):
    return lambda v: type(v) in (str, int) and v in valores, obrigatorio


def ate(maior: int):
    return lambda v: type(v) is int and 0 <= v <= maior


def partes_certas(v) -> bool:
    return isinstance(v, list) and 1 <= len(v) <= 6 and all(
        isinstance(p, dict) and p.keys() == {"quanto", "tipo"} and isinstance(p["quanto"], str) and p["tipo"] in ("", *luta.TIPOS) for p in v)


def alvos_certos(campos: dict, tipos: str):
    """[{"quem": "m:3 lobos", "n": 0}]: de 1 a 60, sem repetir. tipos: que começos de "quem" valem."""
    def confere(v) -> bool:
        return (isinstance(v, list) and 1 <= len(v) <= 60 and all(
            isinstance(a, dict) and a.keys() == {"quem", "n", *campos} and isinstance(a["quem"], str) and 3 <= len(a["quem"]) <= 120 and a["quem"][0] in tipos and a["quem"][1] == ":"
            and ate(19)(a["n"]) and all(type(a[k]) is t for k, t in campos.items()) for a in v) and len({(a["quem"], a["n"]) for a in v}) == len(v))
    return confere


def dano_certo(v) -> bool:
    return isinstance(v, list) and len(v) <= 6 and all(
        isinstance(p, dict) and p.keys() == {"quanto", "tipo"} and ate(9999)(p["quanto"]) and p["tipo"] in ("", *luta.TIPOS) for p in v)


LIGA = (lambda v: isinstance(v, bool), False)
VANTAGEM = um_de((-1, 0, 1))
NOME = texto(100, True)
NUMERO = ate(10**9)
ROLAGEM = {"personagem": NOME, "vantagem": VANTAGEM, "extra": texto(), "secreto": LIGA}


def do_personagem(comando: str):
    async def ir(b, it, _, personagem, **k):
        it.ficha = b.achar(personagem)
        await getattr(b, comando).callback(it, **k)
    return ir


def direto(comando: str):
    async def ir(b, it, _, **k):
        await getattr(b, comando).callback(it, **k)
    return ir


async def combate_montar(b, it, _):
    b.abrir_combate()


async def combate_jogadores(b, it, _, quais):
    b.escolher_jogadores([k for k in b.fichas_da_mesa() if k in quais])


async def combate_vez(b, it, _, passo=0, para=""):
    if not passo and not para:
        raise ErroDeFicha("Diga de quem é a vez.")
    if para:
        b.combate.dar_a_vez(b.ordem_do_combate(), para)
    else:
        b.combate.passar(b.ordem_do_combate(), passo)
    a = b.tela_vez.aviso(b)
    it.mensagens.append(quadro(a["embed"]))
    await it.publicar(a.pop("content", ""), **a)


async def combate_empate(b, it, _, quem):
    b.combate.desempatar(quem)


async def combate_rolar(b, it, _):
    await b.iniciativa_do_combate(it, 0)


async def combate_encerrar(b, it, _):
    b.combate.encerrar(b.versoes())


async def monstro_adicionar(b, it, _, quais):
    await b.entrar_monstros(it, quais)


def livro_de(b, m: dict) -> dict | None:
    return next((x for x in b.monstros.todos if x["nome"] == m["de"]), None)


async def monstro_editar(b, it, _, qual, **mudancas):
    if "pv" in mudancas:
        b.combate.lembrar(f"PV de {qual}", f"m:{b.combate.monstro(qual)['nome']}")
    b.combate.editar(qual, mudancas, livro_de(b, b.combate.monstro(qual)))


async def monstro_guardar(b, it, _, nome, texto, antes="", apelidos=""):
    outros = [a for a in (" ".join(p.split()) for p in apelidos.split(",")) if normalizar(a)][:20]
    velho = b.monstros.achar(antes)["nome"] if antes else ""
    da_mesa = normalizar(velho) in b.monstros.meus
    novo = b.monstros.guardar(antes, nome, texto, outros)
    if da_mesa and novo["nome"] != velho and any(m["de"] == velho for m in b.combate.monstros):
        for m in b.combate.monstros:  # quem está na luta continua ligado à ficha
            m["de"] = novo["nome"] if m["de"] == velho else m["de"]
        b.combate.gravar()


async def monstro_apagar(b, it, _, nome):
    m = b.monstros.achar(nome)
    if not b.monstros.do_livro(m["nome"]) and any(x["de"] == m["nome"] for x in b.combate.monstros):
        raise ErroDeFicha("Esse monstro está no combate. Tire-o de lá ou encerre o combate antes de apagar.")
    b.monstros.apagar(m["nome"])


async def grupo_guardar(b, it, _, nome, quais):
    b.ler_inimigos(quais, disfarce=True)  # recusa agora o que não entraria depois
    b.monstros.guardar_grupo(" ".join(nome.split()), quais.strip())


async def grupo_apagar(b, it, _, nome):
    b.monstros.apagar_grupo(nome)


def _dia(v) -> bool:
    try:
        return isinstance(v, str) and date.fromisoformat(v).isoformat() == v
    except ValueError:
        return False


def do_caderno(lista: str, apagar: bool = False):
    """Não responde nem anota no histórico: o que o Mestre escreve não sai do caderno."""
    async def ir(b, it, _, id=0, **mudancas):
        if apagar:
            b.sessoes.apagar(lista, id)
        else:
            b.sessoes.guardar(lista, id, mudancas)
    return ir


def situacao_de(condicoes: dict, acao: str, atributo: str = ""):
    """O mesmo cálculo das fichas dos jogadores, com as condições do monstro."""
    return situacao(SimpleNamespace(condicoes=[c for c in condicoes if c != "exhaustion"], exaustao=condicoes.get("exhaustion", 0)), acao, atributo)


def aberto(b, qual: str, quem: int = 0) -> tuple[dict, str]:
    """A ficha do monstro e o nome de quem age, como "3 bandidos (2º)"."""
    m = b.combate.individuo(qual, quem)
    return b.combate.ficha(m, livro_de(b, m)), m["nome"] + (f" ({quem + 1}º)" if m["quantos"] > 1 else "")


def golpe_de(f: dict, golpe: int, opcao: int) -> tuple[dict, list]:
    """O ataque da ficha e os danos dele: [[dados, tipo]]."""
    lista = luta.golpes(f["texto"])
    if golpe >= len(lista) or opcao > len(lista[golpe]["outros"]):
        raise ErroDeFicha("Esse ataque não está mais na ficha. Abra o monstro de novo.")
    g = lista[golpe]
    return g, g["outros"][opcao - 1]["danos"] if opcao else g["danos"]


async def monstro_atacar(b, it, _, qual, golpe, quem=0, vantagem=0, opcao=0):
    f, nome = aberto(b, qual, quem)
    g, danos = golpe_de(f, golpe, opcao)
    s = situacao_de(f["condicoes"][quem], "ataque")
    if f["pv"][quem] == 0:
        s.avisos.append("está com 0 PV")
    r = rolar_d20(g["acerto"], b.somar_vantagem(vantagem, *s.desvantagens, vantagens=s.vantagens))
    acerto = f"**Ataque: {r.total}**" + (" 💥 CRÍTICO" if r.critico else " 💀 1 natural, erra" if r.falha_critica else "")
    linhas, mesa = [acerto, f"-# {r.detalhe}"], [acerto]
    if danos and not r.falha_critica:
        rolados = [(rolar(dados, critico=r.critico), tipo) for dados, tipo in danos]
        dano = "**Dano: " + " + ".join(f"{max(0, d.total)} de {tipo}" for d, tipo in rolados)
        dano += (f" = {sum(max(0, d.total) for d, _ in rolados)}" if len(rolados) > 1 else "") + "**"
        linhas += [dano, *(f"-# {d.detalhe}" for d, _ in rolados)]
        mesa.append(dano)
    nota = b.notas_da(s, vantagem)
    linhas += [f"-# {nota}"] * bool(nota)
    if g["efeito"] and not r.falha_critica:
        linhas.append(f"**Se acertar:** {g['efeito']}")
    await it.publicar(embed=b.painel(f"⚔️ {nome} ataca", "\n".join(mesa)))  # nome do golpe e bônus entregariam o que ele é
    e = b.painel(f"⚔️ {nome}: {g['nome']}", "\n".join(linhas))
    await it.followup.send(embed=e, ephemeral=True)
    b.anotar(it, "rolagem", e.title, e.description, secreto=True)


async def monstro_acao(b, it, _, qual, acao, quem=0):
    """Sopro, olhar, presença: rola o dano uma vez, e o quadro reparte entre os alvos."""
    f, nome = aberto(b, qual, quem)
    lista = luta.acoes_com_teste(f["texto"])
    if acao >= len(lista):
        raise ErroDeFicha("Essa ação não está mais na ficha. Abra o monstro de novo.")
    a = lista[acao]
    rolados = [(rolar(dados), tipo) for dados, tipo in a["danos"]]
    dano = "**Dano: " + " + ".join(f"{max(0, d.total)} de {tipo}" for d, tipo in rolados) + "**"
    linhas = [f"**Teste de resistência: {ATRIBUTOS[a['atributo']]}, CD {a['cd']}**" + (" · passou: metade" if a["metade"] else "")]
    if rolados:
        linhas += [dano, *(f"-# {d.detalhe}" for d, _ in rolados)]
    if a["efeito"]:
        linhas.append(f"**Se falhar:** {a['efeito']}")
    # nome da ação e CD entregariam o que ele é
    await it.publicar(embed=b.painel(f"⚔️ {nome} age", f"Façam um teste de resistência de **{ATRIBUTOS[a['atributo']]}**." + (f"\n{dano}" if rolados else "")))
    e = b.painel(f"⚔️ {nome}: {a['nome']}", "\n".join(linhas))
    await it.followup.send(embed=e, ephemeral=True)
    b.anotar(it, "rolagem", e.title, e.description, secreto=True)


async def monstros_testar(b, it, _, alvos, atributo, cd=None, vantagem=0, magia=False):
    """Um d20 para cada alvo, com o bônus da ficha e o que as condições mudam. Só o Mestre vê."""
    abertos = [(a, *aberto(b, a["quem"][2:], a["n"])) for a in alvos]  # um alvo errado recusa tudo, antes de rolar
    it.testes, linhas = [], []
    for a, f, nome in abertos:
        bonus = luta.bonus_de(f["texto"], atributo, "salvaguarda")
        if bonus is None:
            it.testes.append(a | {"total": None, "passou": None, "nota": "A ficha dele não tem os atributos: role o dado e escolha à mão."})
            linhas.append(f"**{nome}:** sem atributos na ficha")
            continue
        s = situacao_de(f["condicoes"][a["n"]], "salvaguarda", atributo)
        if magia and "**Resistência à Magia" in f["texto"]:
            s.vantagens.append("Resistência à Magia")
        r = rolar_d20(bonus, b.somar_vantagem(vantagem, *s.desvantagens, vantagens=s.vantagens))
        passou = None if cd is None else r.total >= cd and not s.avisos  # o único aviso numa salvaguarda é o de falha automática
        nota = b.notas_da(s, vantagem)
        if passou is False and "**Resistência Lendária" in f["texto"]:
            nota = "\n-# ".join(filter(None, [nota, "Tem Resistência Lendária: você pode escolher que ele passe."]))
        it.testes.append(a | {"total": r.total, "passou": passou, "nota": nota.replace("\n-# ", " ")})
        linhas.append(f"**{nome}: {r.total}**" + ("" if passou is None else " passou" if passou else " falhou") + f"\n-# {r.detalhe}" + (f"\n-# {nota}" if nota else ""))
    e = b.painel(f"🎲 Teste de {ATRIBUTOS[atributo]}" + (f", CD {cd}" if cd is not None else ""), "\n".join(linhas))
    await it.followup.send(embed=e, ephemeral=True)
    b.anotar(it, "rolagem", e.title, e.description, secreto=True)


async def monstro_iniciativa(b, it, _, qual, vantagem=0):
    m = b.combate.monstro(qual)
    todos = b.combate.ficha(m, livro_de(b, m))["condicoes"]
    comuns = {c: min(t[c] for t in todos) for c in todos[0] if all(c in t for t in todos)}  # o grupo rola um dado só
    s = situacao_de(comuns, "teste")
    r, nota = rolar_d20(m["bonus"], b.somar_vantagem(vantagem, *s.desvantagens)), b.notas_da(s, vantagem)
    b.combate.editar(qual, {"total": r.total}, livro_de(b, m))
    e = b.painel(f"🎲 {m['nome']}: Iniciativa", f"# {r.total}\n{r.detalhe}" + (f"\n-# {nota}" if nota else ""))
    await it.followup.send(embed=e, ephemeral=True)
    b.anotar(it, "rolagem", e.title, e.description, secreto=True)
    if b.combate.rolado:  # a mesa já viu uma ordem: manda a nova
        await b.mostrar_mudanca(it, "A ordem mudou.", True)


async def monstro_dano(b, it, _, qual, partes, origem, quem=0):
    f, nome = aberto(b, qual, quem)
    if not f["pv_maximo"]:
        raise ErroDeFicha("Preencha antes o **PV máximo** deste monstro.")
    contas = [(rolar(p["quanto"]), p["tipo"]) for p in partes]
    if any(r.total < 0 for r, _ in contas):
        raise ErroDeFicha("O dano não pode ser negativo.")
    linhas, soma = [], 0
    for r, tipo in contas:
        entra, por_que = luta.sofrer(f["texto"], r.total, tipo, origem, f["condicoes"][quem])
        soma += entra
        linhas.append(f"{r.total} de {tipo or 'dano sem tipo'}" + (f" → **{entra}**" if por_que or entra != r.total else "") + (f" ({por_que})" if por_que else "")
                      + (f"\n-# {r.detalhe}" if "d" in r.detalhe else ""))
    antes = f["pv"][quem]
    depois = max(0, antes - soma)
    if any(not tipo for _, tipo in contas) and tem_defesa(f["texto"]):
        linhas.append("⚠️ Sem tipo de dano, não apliquei resistência nem imunidade. Se for o caso, desfaça e escolha o tipo.")
    b.combate.lembrar(f"{soma} de dano em {nome}", f"m:{b.combate.monstro(qual)['nome']}")
    b.combate.editar(qual, {"pv": [depois if i == quem else pv for i, pv in enumerate(f["pv"])]}, livro_de(b, b.combate.monstro(qual)))
    linhas.append(f"PV: {antes} → **{depois} PV**" + (" 💀 fora de combate" if not depois else ""))
    e = b.painel(f"🩸 {nome} sofre {soma}", "\n".join(linhas))
    await it.followup.send(embed=e, ephemeral=True)  # a resistência é segredo do Mestre
    b.anotar(it, "mestre", e.title, e.description)


async def monstro_condicao(b, it, _, qual, condicao, nivel, quem=0, rodadas=0):
    f, nome = aberto(b, qual, quem)
    dita = luta.NOMES.get(condicao, "")
    if nivel and condicao in luta.imune_a(f["texto"], f["condicoes"][quem]):
        await it.followup.send(embed=b.painel(f"🛡️ {nome} é imune a {dita}", "A condição não pega, e eu não marquei."), ephemeral=True)
        return
    b.combate.lembrar(f"{dita} em {nome}", f"m:{b.combate.monstro(qual)['nome']}")
    if nivel:
        b.combate.marcar_prazo(f"m:{b.combate.monstro(qual)['nome']}", quem, condicao, rodadas)
    b.combate.condicao(qual, quem, condicao, nivel)
    if nivel:
        titulo = f"{nome}: {dita}" + (f" {nivel}" if condicao == "exhaustion" else "")
        await it.followup.send(embed=b.painel(titulo, luta.EFEITOS[condicao]), ephemeral=True)


def passiva(f: Ficha, pericia: str = "perception") -> int:
    observador = 5 * (pericia != "insight" and f.tem_traco("Observant", "feats"))  # talento Observador, Livro do Jogador, 2014
    return 10 + f.pericia(pericia) + observador


def geral_de(f: Ficha) -> dict:
    """O que o Mestre compara entre os personagens, e o que a conferência apontou."""
    corrigir, confirmar = analisar(f)
    andar = f.combate.get("speed")
    return {"chave": normalizar(f.nome), "nome": f.nome, "nivel": f.nivel, "iniciativa": f.iniciativa, "cd": f.conjuracao[1] if f.conjuracao else None,
            "passivas": {k: passiva(f, k) for k in ("perception", "insight", "investigation")},
            "pericias": {k: f.pericia(k) for k in PERICIAS}, "salvas": {k: f.salvaguarda(k) for k in ATRIBUTOS},
            "escuro": any(isinstance(t, dict) and "Darkvision" in str(t.get("name")) for lista in (f.c.get("traits") or {}).values() if isinstance(lista, list) for t in lista),
            "desloca": {k: n for k, v in andar.items() if (n := inteiro(v)) > 0} if isinstance(andar, dict) else {},
            "corrigir": corrigir, "confirmar": confirmar}


def espacos_de(b, f: Ficha) -> dict[int, tuple[int, int]]:
    return b.combate.espacos_de(normalizar(f.nome), f.versao, f.espacos)


def conferir_espaco(b, f: Ficha, magia: str, espaco: int) -> int:
    """Nível da magia. Roda antes dos dados: pedido errado não rola nem gasta."""
    m = next((m for m in (f.c.get("magic") or {}).get("spells") or [] if isinstance(m, dict) and m.get("name") == magia), None)
    if not m:
        raise ErroDeFicha("Essa magia não está mais na ficha. Abra o personagem de novo.")
    nivel = inteiro(m.get("level"))
    if not nivel:
        raise ErroDeFicha("Truque não gasta espaço de magia.")
    if espaco < nivel:
        raise ErroDeFicha(f"Essa magia pede um espaço de {nivel}º nível ou maior.")
    if espaco not in f.espacos:
        raise ErroDeFicha(f"A ficha de {f.nome} não tem espaços de {espaco}º nível.")
    return nivel


def descontar(b, f: Ficha, nivel: int, espaco: int, falta: str = "") -> str:
    """Gasta o espaço e diz como ficou. Sem espaço, avisa e deixa: quem decide é o Mestre. falta: o que magias.ler não soube calcular."""
    restam, total = espacos_de(b, f)[espaco]
    if restam:
        b.combate.mudar_espaco(normalizar(f.nome), f.versao, espaco, restam - 1, f"magia de {f.nome}")
        dito = f"Gastou um espaço de {espaco}º nível: resta {restam - 1} de {total}."
    else:
        dito = f"⚠️ Sem espaço de {espaco}º nível. A magia saiu mesmo assim, e nada foi descontado."
    if espaco > nivel and falta:
        dito += f"\nA magia é de {nivel}º nível: " + ("some o que a regra dela diz para níveis superiores." if falta == "dados" else "veja na regra dela o que muda num nível maior.")
    return dito


def lancada(m: dict, espaco: int = 0) -> dict:
    """A magia no espaço usado: {titulo, rolagens, vezes, cada, dano (do ataque)}. m vem de magias_de."""
    nivel = max(m["nivel"], espaco) if m["nivel"] else 0
    como, do_ataque = magias.no_espaco(m, nivel), magias.no_espaco(m | {"rolagens": m.get("do_ataque", [])}, nivel)["rolagens"]
    return como | {"dano": do_ataque[0]["dados"] if nivel > m["nivel"] and m["sobe"] and do_ataque else "","titulo": m["nome"] + (f" ({nivel}º nível)" if nivel else ""), "cada": m["cada"]}


def concentrar(b, f: Ficha, m: dict) -> str:
    """Começa a concentração desta magia, se ela pedir, e devolve o que dizer."""
    if not m["concentracao"]:
        return ""
    chave = normalizar(f.nome)
    antes = (b.combate.concentra_de(chave, f.versao) or {}).get("magia", m["nome"])
    b.combate.concentrar(chave, f.versao, f.nome, m["nome"])
    return "-# Concentração" + (f" · a de {antes} acabou" if antes != m["nome"] else "")


async def atacar(b, it, _, personagem, magia="", espaco=0, **k):
    f = it.ficha = b.achar(personagem)
    nivel = conferir_espaco(b, f, magia, espaco) if espaco else 0
    m = next((m for m in magias_de(b, f)["lista"] if m["valor"] == magia), None)
    with nullcontext() if lote.atual() else b.combate.tudo_ou_nada():
        if m:
            k["magia"] = lancada(m, espaco) | {"nota": concentrar(b, f, m)}
        gasto = descontar(b, f, nivel, espaco, m["falta"]) if espaco else ""  # antes de falar: a mesa só vê o que ficou guardado
        await b.atacar_com(it, **k)
    if gasto:
        await it.followup.send(gasto, ephemeral=True)


async def espacos(b, it, _, personagem, nivel, restam):
    f = b.achar(personagem)
    if nivel not in f.espacos or restam > f.espacos[nivel][1]:
        raise ErroDeFicha("A ficha não tem tantos espaços desse nível.")
    b.combate.mudar_espaco(normalizar(f.nome), f.versao, nivel, restam, f"espaços de {f.nome}")


def _pes(n: str) -> str:
    return f"{int(n) * 0.3:.1f}".rstrip("0").rstrip(".").replace(".", ",")


def texto_dos_ataques(b, f: Ficha, todas: dict) -> dict[str, str]:
    """O que cada ataque faz, para ler antes de rolar: alcance, duas mãos e a regra de cada propriedade, tirada da base."""
    regra = {normalizar(m[2]): (m[1], e["texto"]) for e in b.regras.entradas if (m := re.match(r"Propriedade ([^:(]+?)(?::[^(]*)? \((.+)\)$", e["nome"]))}
    saida = {m["ataque"]: m["texto"].split("\n__")[0] for m in todas["lista"] if m["ataque"] == m["valor"]}
    for a in f.armas:
        tem = [p for p in regra if re.search(rf"\b{p}\b", normalizar(a.get("properties")))]
        longe = re.fullmatch(r"(\d{1,4})/(\d{1,4})", str(a.get("range") or "").strip())
        linhas = [] if a.get("isRanged") is not False else ["Corpo a corpo: 10 pés (3 m)" if "reach" in tem else "Corpo a corpo: 5 pés (1,5 m)"]
        if longe:
            n, l = longe.groups()
            linhas.append(f"{'À distância' if a.get('isRanged') else 'Arremessada'}: {n}/{l} pés ({_pes(n)}/{_pes(l)} m). Depois do primeiro número, desvantagem.")
        if "versatile" in tem:
            linhas.append(f"Com as duas mãos: {f.ataque(a, True)[1]}")
        linhas += [f"**{regra[p][0]}:** {regra[p][1].splitlines()[0]}" for p in tem]
        saida[a["name"]] = "\n".join(linhas)
    return saida


def magias_de(b, f: Ficha) -> dict:
    """As magias da ficha, com o texto da base de regras e o que cada uma rola."""
    paginas = {e["nome"].rsplit("(", 1)[-1].rstrip(")"): e for e in b.regras.entradas if e["tipo"] == "Magia"}
    magia, lista, de_ataque = f.c.get("magic") or {}, [], f.magias_de_ataque
    mod = f.mod(magia["spellcastingAbility"]) if f.conjuracao else None
    for m in magia.get("spells") or []:
        if not isinstance(m, dict) or not m.get("name"):
            continue
        nome, nivel = str(m["name"]), inteiro(m.get("level"))
        texto_ = paginas[nome]["texto"] if nome in paginas else ""
        lida = magias.ler(texto_, f.nivel, mod)
        pede_ataque = f.conjuracao and re.search(r"ataque (?:de magia|mágico)", texto_, re.I)
        ataque = nome if nome in de_ataque else "Ataque mágico" if pede_ataque else ""
        if ataque == nome:
            lida |= {"rolagens": [], "do_ataque": lida["rolagens"]}  # o botão de atacar já rola o dano
        lista.append(lida | {"valor": nome, "nome": b.nome_da_magia(nome), "nivel": nivel, "texto": texto_, "ataque": ataque,
                             "preparada": not nivel or bool(m.get("prepared") or m.get("alwaysPrepared")), "ritual": m.get("ritual") is True,
                             "concentracao": m.get("concentration") is True})
    lista.sort(key=lambda m: (m["nivel"], normalizar(m["nome"])))
    ataque, cd = f.conjuracao or (None, None)
    return {"ataque": ataque, "cd": cd, "espacos": [[n, *v] for n, v in espacos_de(b, f).items()], "lista": lista}


SOMA_NA_HORA = {"Bless", "Bane", "Guidance", "Resistance"}  # o dado é de cada jogada futura, e não do lançamento


async def conjurar(b, it, _, personagem, magia, rolagem=0, secreto=False, espaco=0, no_nivel=0):
    """no_nivel: mais um dado de uma magia já lançada nesse nível, sem gastar outro espaço."""
    f = b.achar(personagem)
    todas = magias_de(b, f)
    m = next((m for m in todas["lista"] if m["valor"] == magia), None)
    if not m or rolagem and rolagem >= len(m["rolagens"]):
        raise ErroDeFicha("Essa magia não está mais na ficha. Abra o personagem de novo.")
    nivel = conferir_espaco(b, f, magia, espaco) if espaco else 0
    como, linhas, nota = lancada(m, espaco or no_nivel), [], concentrar(b, f, m)
    if m["salva"]:
        linhas.append(f"**Teste de resistência: {m['salva']}" + (f", CD {todas['cd']}" if todas["cd"] else "") + "**")
    if magia in SOMA_NA_HORA and como["rolagens"]:  # rolar agora mostraria um número que não vale para ninguém
        dado = como["rolagens"][0]["dados"]
        linhas += [magias.sobre(m["texto"], m["rolagens"][0]["dados"], dado), f"-# O {dado} é rolado na hora, por quem fizer a jogada."]
    elif como["rolagens"]:
        r, vezes = como["rolagens"][rolagem], 1 if m["ataque"] else como["vezes"]  # cada raio que ataca acerta ou erra por si
        d = [rolar(r["dados"]) for _ in range(vezes)]
        total = max(0, sum(x.total for x in d))
        if r["para"] == "dano" and m["salva"] and m["metade"]:
            linhas.append(f"**Falhou: {total}** de {r['tipo']} · **Passou: {total // 2}**")
        else:
            linhas.append({"dano": f"**Dano: {total}** de {r['tipo']}", "cura": f"**Cura: {total} PV**",
                           "temporarios": f"**PV temporários: {total}**"}.get(r["para"], f"# {total}"))
        if r["para"] == "outro" and (frase := magias.sobre(m["texto"], m["rolagens"][rolagem]["dados"], r["dados"])):
            linhas.append(frase)  # um número sozinho não diz nada a quem está lendo
        linhas += ["-# Diga ao Mestre quem recebeu."] * (r["para"] in ("cura", "temporarios"))
        linhas.append(f"-# {vezes} {m['cada']}s: {' + '.join(str(x.total) for x in d)} = {total}" if vezes > 1 else f"-# {d[0].detalhe}")
    if not linhas:
        linhas = ["Lançou a magia."] + [f"-# {m['texto'].split(chr(10))[0].strip('* ')}"] * bool(m["texto"])
    linhas += [nota] * bool(nota)
    gasto = descontar(b, f, nivel, espaco, m["falta"]) if espaco else ""  # antes de falar: a mesa só vê o que ficou guardado
    await b.responder(it, "rolagem", b.painel(f"✨ {f.nome}: {como['titulo']}", "\n".join(linhas)), secreto)
    if gasto:
        await it.followup.send(gasto, ephemeral=True)


async def concentracao(b, it, _, personagem, como, vantagem=0, extra=""):
    """Responde ao teste que falta: rolar aqui, ou dizer como foi quando quem joga rolou."""
    f = b.achar(personagem)
    chave, nome = normalizar(f.nome), f.nome
    c = b.combate.concentra_de(chave, f.versao)
    if not c:
        raise ErroDeFicha(f"**{nome}** não está se concentrando em nenhuma magia.")
    if como != "perdeu" and not c["cds"]:
        raise ErroDeFicha(f"Nenhum teste de concentração de **{nome}** está faltando.")
    magia, cd = c["magia"], c["cds"][0] if c["cds"] else 0
    manteve, dito = como == "manteve", ""
    if como == "rolar":
        s = b.situacao(f, "salvaguarda", "constitution")
        total = await b.rolar_teste(it, f, "Salvaguarda de Constituição", f.salvaguarda("constitution"), b.somar_vantagem(vantagem, *s.desvantagens), False,
                                    b.notas_da(s, vantagem), extra, lambda n: b.combate.testar_concentracao(chave, nome, n >= cd))
        manteve, dito = total >= cd, f"{total} contra CD {cd}: "
    else:
        b.combate.testar_concentracao(chave, nome, manteve)
    e = b.painel(f"🎯 {nome}: {magia}", dito + ("a concentração continua." if manteve else "a concentração acabou."))
    await it.followup.send(embed=e, ephemeral=True)
    b.anotar(it, "mestre", e.title, e.description)


def perigo_de(b, dentro: dict) -> dict | None:
    fichas = [b.combate.ficha(m, livro_de(b, m)) for m in b.combate.monstros]
    return dificuldade.avaliar([f.nivel for f in dentro.values()], [(f["nome"], sum(p != 0 for p in f["pv"]), dificuldade.xp_de(f["texto"])) for f in fichas])


def tipo_de(texto: str) -> str:
    """"*Médio · fera · tendência...*" vira "fera"."""
    partes = texto.strip().split("\n")[0].strip("*").split(" · ")
    return partes[1] if len(partes) > 1 else ""


def tem_defesa(texto: str) -> bool:
    return any(luta.campo(texto, t) for t in ("Vulnerável a", "Resistente a", "Imune a"))


def golpes_de(texto: str, magia: bool = False) -> list[dict]:
    """O que saiu em cada ataque, lido do resultado que a mesa vê: assim a tela nunca diz um número diferente."""
    golpes = []
    for linha in texto.split("\n"):
        if m := re.match(r"\*\*Ataque: (-?\d+)\*\*(.*)", linha):
            golpes.append({"total": int(m[1]), "critico": "CRÍTICO" in m[2], "falha": "1 natural" in m[2], "danos": [], "efeito": ""})
        elif m := re.match(r"\*\*Teste de resistência: (\w+)(?:, CD (\d+))?\*\*(.*)", linha):
            golpes.append({"total": None, "critico": False, "falha": False, "danos": [], "efeito": "", "salva": m[1], "cd": int(m[2]) if m[2] else None, "metade": "metade" in m[3]})
        elif m := re.match(r"\*\*Cura: (\d+) PV\*\*", linha):
            golpes.append({"total": None, "critico": False, "falha": False, "danos": [], "efeito": "", "cura": int(m[1])})
        elif (golpes or magia) and (m := re.match(r"\*\*Dano: (.+?)\*\*(?: de ([^,\n]+))?", linha)):
            if not golpes:  # magia sem ataque nem teste, como Mísseis Mágicos
                golpes.append({"total": None, "critico": False, "falha": False, "danos": [], "efeito": "", "direto": True})
            golpes[-1]["danos"] = ([[int(n), t] for n, t in re.findall(r"(\d+) de ([^+=]+?)(?= \+| =|$)", m[1])] or [[int(m[1]), (m[2] or "").strip()]])
        elif golpes and (m := re.match(r"\*\*Falhou: (\d+)\*\* de (.+?) · \*\*Passou: \d+\*\*", linha)):
            golpes[-1] |= {"danos": [[int(m[1]), m[2]]], "metade": True}
        elif golpes and linha.startswith("**Se acertar:** "):
            golpes[-1]["efeito"] = linha[16:]
        elif golpes and linha.startswith("**Se falhar:** "):
            golpes[-1] |= {"efeito": linha[15:], "condicao": luta.condicao_em(linha[15:])}
    return golpes


def pesa(condicoes: dict, exaustao: int = 0) -> dict:
    """O que as condições mudam: em quem ataca (o bot já soma) e em quem apanha (o Mestre escolhe)."""
    s = situacao_de(condicoes | ({"exhaustion": exaustao} if exaustao else {}), "ataque")
    ataca = [f"{', '.join(quais)}: {o_que}, que já entra na conta" for quais, o_que in ((s.desvantagens, "desvantagem"), (s.vantagens, "vantagem")) if quais]
    return {"ataca": "; ".join(ataca + s.avisos), "apanha": contra(condicoes)}


def pv_de(b, f: Ficha) -> list[int]:
    """[agora, máximo]. Começa com o que está na ficha e continua de uma luta para a outra. Exaustão 4 corta o máximo pela metade (PDF 292)."""
    ferido = b.combate.estado_de(normalizar(f.nome), f.versao).get("pv")
    agora = inteiro((f.combate.get("hitPoints") or {}).get("current")) if ferido is None else ferido
    if b.como_esta(f).exaustao < 4 or not f.pv_maximo:
        return [agora, f.pv_maximo]
    return [min(agora, f.pv_maximo // 2), f.pv_maximo // 2]


def temporarios_de(b, f: Ficha) -> int:
    """Os da ficha, até um golpe gastar: aí vale o que restou aqui."""
    resta = b.combate.estado_de(normalizar(f.nome), f.versao).get("temp")
    return max(0, min(9999, inteiro((f.combate.get("hitPoints") or {}).get("temporary")))) if resta is None else resta


def como_esta_agora(b, f: Ficha) -> dict:
    """Uma cópia de tudo o que está guardado do personagem, para mudar e devolver ao combate sem perder nada no caminho."""
    chave = normalizar(f.nome)
    return copy.deepcopy(b.combate.estado_de(chave, f.versao)) | {"pv": pv_de(b, f)[0], "condicoes": dict(b.combate.condicoes_de(chave, f.versao)), "versao": f.versao}


def ferir(b, f: Ficha, novo: dict, soma: int) -> list[str]:
    """Tira o dano de novo (ver como_esta_agora) e devolve o que dizer ao Mestre. Os PV temporários caem primeiro (PDF 199)."""
    antes, tinha, notas = novo["pv"], novo.get("temp", temporarios_de(b, f)), []
    passou = max(0, soma - tinha)
    novo["pv"] = depois = max(0, antes - passou)
    if tinha and soma:
        novo["temp"] = max(0, tinha - soma)
        notas.append(f"PV temporários: {tinha} → **{novo['temp']}**")
    bons, ruins = novo.get("morte", [0, 0])
    if antes and "morte" in novo:  # curou-se: as marcas da queda passada não contam
        bons = ruins = 0
        novo["morte"] = [0, 0]
    if morte := mata_na_hora(b, f, antes, passou):
        novo["morte"] = [bons, 3]  # senão a /ficha manda fazer o teste
        notas.append(f"💀 {morte}")
    elif antes == 0 and passou:  # PDF 198: dano com 0 PV é uma falha
        if bons == 3:  # deixa de estar estável e volta a testar do zero (PDF 198 e 199)
            bons = ruins = 0
            notas.append("Deixou de estar estável.")
        novo["morte"] = [bons, min(3, ruins + 1)]
        notas.append(f"Já estava com 0 PV: marquei **1 falha** no teste contra a morte ({min(3, ruins + 1)} de 3). Se foi acerto crítico, são 2: marque a outra.")
    return notas + list(filter(None, [abalar(novo, soma, depois)]))


def sem_mexer(b, novos: dict) -> dict:
    """Quem não perdeu nem ganhou PV continua com os da ficha: senão a Mesa diria ao Ice5e que mudou."""
    for quem, novo in novos.items():
        f = b.arquivo.fichas.get(quem[2:]) if quem[0] == "j" else None
        if f and b.combate.estado_de(quem[2:], f.versao).get("pv") is None and novo["pv"] == pv_de(b, f)[0]:
            novo["pv"] = None
    return novos


def mata_na_hora(b, f: Ficha, antes: int, soma: int) -> str:
    """PDF 198: chegar a 0 PV e ainda sobrar dano igual ou maior que o PV máximo. soma: sem o que os temporários seguraram."""
    maximo = pv_de(b, f)[1]
    return f"Sobram {soma - antes} de dano, e o PV máximo é {maximo}: pela regra, morre na hora (PDF 198)." if maximo and soma - antes >= maximo else ""


async def jogador_dano(b, it, _, personagem, partes):
    f = b.achar(personagem)
    contas = [(rolar(p["quanto"]), p["tipo"]) for p in partes]
    if any(r.total < 0 for r, _ in contas):
        raise ErroDeFicha("O dano não pode ser negativo.")
    b.combate.ferido(normalizar(f.nome), f.versao)  # recusa quem não está no combate
    soma, novo = sum(r.total for r, _ in contas), como_esta_agora(b, f)
    antes, notas = novo["pv"], ferir(b, f, novo, soma)
    fim = novo["pv"]
    b.combate.mudar_varios(f"{soma} de dano em {f.nome}", sem_mexer(b, {f"j:{normalizar(f.nome)}": novo}))
    linhas = [f"{r.total} de {tipo or 'dano sem tipo'}" + (f"\n-# {r.detalhe}" if "d" in r.detalhe else "") for r, tipo in contas]
    linhas.append(f"PV: {antes} → **{fim} PV**" + (". Na próxima vez, faz o teste contra a morte." if not fim and novo.get("morte", [0, 0])[1] < 3 else ""))
    linhas += notas
    e = b.painel(f"🩸 {f.nome} sofre {soma}", "\n".join(linhas))
    await it.followup.send(embed=e, ephemeral=True)
    b.anotar(it, "mestre", e.title, e.description)


def alvo_de(b, novos: dict, quem: str, n: int) -> SimpleNamespace:
    """Quem vai sofrer: nome, texto da ficha, condições (tem) e PV (antes). O que mudar em novo entra em novos, para o mudar_varios."""
    if quem[0] == "m":
        f, nome = aberto(b, quem[2:], n)
        if not f["pv_maximo"]:
            raise ErroDeFicha(f"Preencha antes o **PV máximo** de **{f['nome']}**.")
        novo = novos.setdefault(quem, {"pv": list(f["pv"]), "condicoes": [dict(c) for c in f["condicoes"]]})
        return SimpleNamespace(quem=quem, n=n, nome=nome, ficha=None, texto=f["texto"], ca=f["ca"], novo=novo, tem=novo["condicoes"][n], antes=novo["pv"][n])
    f = next((f for k, f in b.arquivo.fichas.items() if k == quem[2:]), None)
    if not f or quem[2:] not in b.combate.jogadores:
        raise ErroDeFicha("Um dos alvos não está mais no combate. Confira a lista.")
    novo = novos[quem] = como_esta_agora(b, f)
    return SimpleNamespace(quem=quem, n=n, nome=f.nome, ficha=f, texto="", ca=ca(f), novo=novo, tem=novo["condicoes"], antes=novo["pv"])


async def dano_area(b, it, _, alvos, partes, origem, metade=False, condicao="", rodadas=0):
    """O mesmo dano em vários alvos, com um Desfazer só. Quem passou sofre metade ou nada, e não recebe a condição."""
    if not partes and not condicao:
        raise ErroDeFicha("Falta dizer o dano ou a condição.")
    novos, linhas, total, pegou = {}, [], 0, []
    for a in alvos:  # nada muda até todos os alvos estarem certos
        contas = [(p["quanto"] // (2 if a["passou"] else 1), p["tipo"]) for p in partes if metade or not a["passou"]]
        pega = condicao if not a["passou"] else ""
        if a["quem"][0] == "m":
            f, nome = aberto(b, a["quem"][2:], a["n"])
            if not f["pv_maximo"]:
                raise ErroDeFicha(f"Preencha antes o **PV máximo** de **{f['nome']}**.")
            novo = novos.setdefault(a["quem"], {"pv": list(f["pv"]), "condicoes": [dict(c) for c in f["condicoes"]]})
            tem, antes = novo["condicoes"][a["n"]], novo["pv"][a["n"]]
            entra = [luta.sofrer(f["texto"], n, tipo, origem, tem) for n, tipo in contas]
            soma, notas = sum(n for n, _ in entra), [por_que for _, por_que in entra if por_que]
            novo["pv"][a["n"]] = depois = max(0, antes - soma)
            if pega and pega in luta.imune_a(f["texto"], tem):
                pega = notas.append(f"imune a {luta.NOMES[pega]}") or ""
        else:
            f = next((f for k, f in b.arquivo.fichas.items() if k == a["quem"][2:]), None)
            if not f or a["quem"][2:] not in b.combate.jogadores:
                raise ErroDeFicha("Um dos alvos não está mais no combate. Confira a lista.")
            novo = novos[a["quem"]] = como_esta_agora(b, f)
            nome, tem, antes = f.nome, novo["condicoes"], novo["pv"]
            entra = [luta.sofrer("", n, tipo, origem, {*tem, *f.condicoes}) for n, tipo in contas]
            soma, notas = sum(n for n, _ in entra), [por_que for _, por_que in entra if por_que]
        if pega:
            pegou.append((a["quem"], a["n"]))
            tem.setdefault(pega, 1)
            notas.append(f"agora está {luta.NOMES[pega]}")
        if a["quem"][0] == "j":  # depois da condição: quem fica incapacitado perde a concentração sem teste
            notas += ferir(b, f, novo, soma)
            depois = novo["pv"]
        total += soma
        linhas.append(f"**{nome}:** {'passou' if a['passou'] else 'falhou'}" + (f", sofre **{soma}** · PV: {antes} → **{depois}**" if partes else "") + (" 💀" if soma and not depois else "")
                      + (f"\n-# {'; '.join(notas)}" if notas else ""))
    quantos = f"{len(alvos)} alvo" + "s" * (len(alvos) > 1)
    for quem, n in pegou:
        b.combate.marcar_prazo(quem, n, condicao, rodadas)
    b.combate.mudar_varios(f"dano em {quantos}" if partes else f"{luta.NOMES[condicao]} em {quantos}", sem_mexer(b, novos))
    e = b.painel(f"🩸 {quantos[0].upper()}{quantos[1:]}" + (f": {total} de dano ao todo" if partes else f": {luta.NOMES[condicao]}"), "\n".join(linhas))
    await it.followup.send(embed=e, ephemeral=True)  # a resistência é segredo do Mestre
    b.anotar(it, "mestre", e.title, e.description)


def saldo(x) -> str:
    """"Ana: 2 de 3 acertaram (1 crítico), 11 de perfuração": o que a mesa inteira pode ouvir."""
    if not x.acertos:
        return f"**{x.nome}:** ninguém acertou (0 de {x.ataques})"
    danos = " e ".join(f"{n} de {tipo}" for tipo, n in x.saiu.items())
    return (f"**{x.nome}:** {x.acertos} de {x.ataques} acert{'aram' if x.acertos > 1 else 'ou'}"
            + (f" ({x.criticos} crítico{'s' * (x.criticos > 1)})" if x.criticos else "") + (f", **{danos}**" if danos else ""))


async def monstros_atacar(b, it, _, qual, golpe, alvos, quais=None, vantagem=0, opcao=0, medio=False, origem="comum"):
    """Turno rápido: cada um do grupo ataca um alvo sorteado entre os marcados. Só muda algo com a conta toda feita, e o Desfazer é um só."""
    f = aberto(b, qual, max(quais or [0]))[0]
    g, danos = golpe_de(f, golpe, opcao)
    de_pe = [i for i in sorted(quais or range(len(f["pv"]))) if f["pv"][i] != 0]
    parados = {i: min(INCAPAZ & set(f["condicoes"][i])) for i in de_pe if INCAPAZ & set(f["condicoes"][i])}
    atacam = [i for i in de_pe if i not in parados]
    if not atacam:
        raise ErroDeFicha("Ninguém deste grupo pode atacar agora.")
    novos, detalhes, avisos, sobraram = {}, [], [], 0
    mira = [alvo_de(b, novos, a["quem"], a["n"]) for a in alvos]  # um alvo errado recusa tudo, antes de rolar
    for x in mira:
        if x.quem[0] == "m" and b.combate.monstro(x.quem[2:]) is b.combate.monstro(qual):
            raise ErroDeFicha("O grupo não pode atacar a si mesmo. Escolha outros alvos.")
        if x.ca is None:
            raise ErroDeFicha(f"Preencha antes a **CA** de **{x.nome}**.")
        if not x.antes:
            raise ErroDeFicha(f"**{x.nome}** já está com 0 PV. Para atacar quem caiu, escolha um monstro de cada vez.")
        x.pv, x.ataques, x.acertos, x.criticos, x.saiu, x.entrou, x.notas = x.antes, 0, 0, 0, Counter(), 0, []
        x.condicoes = {*x.tem, *(x.ficha.condicoes if x.ficha else ())}
    for i in atacam:
        if not (vivos := [x for x in mira if x.pv]):
            sobraram += 1
            continue
        x = sortear(vivos)
        s, nele = situacao_de(f["condicoes"][i], "ataque"), no_alvo(x.condicoes, g["perto"])
        bons, ruins = s.vantagens + nele.vantagens, s.desvantagens + nele.desvantagens
        r = rolar_d20(g["acerto"], b.somar_vantagem(vantagem, *ruins, vantagens=bons))
        acertou = r.critico or not r.falha_critica and r.total >= x.ca
        critico = acertou and (r.critico or g["perto"] and bool(x.condicoes & {"paralyzed", "unconscious"}))  # PDF 292 e 293
        x.ataques, x.acertos, x.criticos = x.ataques + 1, x.acertos + acertou, x.criticos + critico
        soma, contas = 0, []
        for quanto, tipo in danos if acertou else ():
            d = luta.media(quanto, critico) if medio else max(0, rolar(quanto, critico=critico).total)
            entra, por_que = luta.sofrer(x.texto, d, tipo, origem, x.condicoes)
            x.saiu[tipo] += d
            soma += entra
            contas.append(f"{d} de {tipo}")
            x.notas += [por_que] * bool(por_que)
        if soma:
            x.entrou += soma
            if x.ficha:
                x.notas += ferir(b, x.ficha, x.novo, soma)
                x.pv = x.novo["pv"]
            else:
                x.novo["pv"][x.n] = x.pv = max(0, x.pv - soma)
        x.notas += [n[0].upper() + n[1:] + "." for n in nele.avisos]
        avisos += [f"{i + 1}º: {a}." for a in s.avisos]
        nota = b.nota_de(ruins, vantagem, bons)
        detalhes.append(f"-# {i + 1}º em {x.nome}: {r.total} contra CA {x.ca}, " + ("crítico" if critico else "acertou" if acertou else "errou")
                        + (f", {' e '.join(contas)}" if contas else "") + f" · {r.detalhe}" + (f" · {nota}" if nota else ""))
    atacados = [x for x in mira if x.ataques]
    feridos = {x.quem for x in atacados if x.entrou}
    if feridos:
        b.combate.mudar_varios(f"ataque de {f['nome']}", {q: novo for q, novo in novos.items() if q in feridos})
    nome = f["nome"] if len(atacam) > 1 else aberto(b, qual, atacam[0])[1]
    await it.publicar(embed=b.painel(f"⚔️ {nome} ataca" + "m" * (len(atacam) > 1), "\n".join(map(saldo, atacados))))  # sem PV, CA, resistência nem nome do golpe
    linhas = []
    for x in atacados:
        linhas.append(saldo(x) + (f", entram **{x.entrou}**" if x.entrou != sum(x.saiu.values()) else "")
                      + (f" · PV: {x.antes} → **{x.pv}**" if x.entrou else "") + (" 💀 caiu" if not x.pv else ""))
        linhas += [n + (f" ({vezes} vezes)" if vezes > 1 else "") for n, vezes in Counter(x.notas).items()]
    if g["efeito"] and any(x.acertos for x in atacados):
        linhas.append(f"**Quem foi acertado:** {g['efeito']}")
    linhas += [f"{i + 1}º está {luta.NOMES[c]}: não atacou." for i, c in parados.items()] + avisos
    if sobraram:
        linhas.append(f"{sobraram} não atac{'aram' if sobraram > 1 else 'ou'}: os alvos já caíram.")
    e = b.painel(f"⚔️ {nome}: {g['nome']}" + " (dano médio)" * medio, "\n".join(linhas + detalhes))
    await it.followup.send(embed=e, ephemeral=True)
    b.anotar(it, "rolagem", e.title, e.description, secreto=True)


async def jogador_editar(b, it, _, personagem, pv=None, morte=None, **k):
    f = b.achar(personagem)
    if "iniciativa" in k:
        b.combate.escrever_iniciativa(normalizar(f.nome), k["iniciativa"])
        return
    b.combate.ferido(normalizar(f.nome), f.versao)
    b.combate.lembrar(f"{'PV' if morte is None else 'marcas da morte'} de {f.nome}", f"j:{normalizar(f.nome)}")
    if morte is not None:
        b.combate.marcar_morte(normalizar(f.nome), morte)
    if pv is not None:
        if morte is None and not pv and pv_de(b, f)[0] and any(b.combate.morte_de(normalizar(f.nome), f.versao)):
            b.combate.marcar_morte(normalizar(f.nome), [0, 0])  # é outra queda
        b.combate.mudar_pv(normalizar(f.nome), pv)


async def jogador_condicao(b, it, _, personagem, condicao, nivel, rodadas=0):
    f, dita = b.achar(personagem), luta.NOMES.get(condicao, "")
    antes = b.combate.concentra_de(normalizar(f.nome), f.versao)
    b.combate.ferido(normalizar(f.nome), f.versao)
    b.combate.lembrar(f"{dita} em {f.nome}", f"j:{normalizar(f.nome)}")
    if nivel:
        b.combate.marcar_prazo(f"j:{normalizar(f.nome)}", 0, condicao, rodadas)
    if condicao == "exhaustion" and (nivel >= 4) != (b.como_esta(f).exaustao >= 4) and f.pv_maximo:
        # entrar na exaustão 4 corta os PV de verdade: sair dela devolve o máximo, e não a vida (PDF 292)
        b.combate.ferido(normalizar(f.nome), f.versao)["pv"] = min(pv_de(b, f)[0], f.pv_maximo // 2)
    b.combate.condicao_de_jogador(normalizar(f.nome), condicao, nivel)
    if nivel:
        await it.followup.send(embed=b.painel(f"{f.nome}: {dita}" + (f" {nivel}" if condicao == "exhaustion" else ""), luta.EFEITOS[condicao]
                                              + (f"\nA concentração em **{antes['magia']}** acabou." if antes and not b.combate.concentra_de(normalizar(f.nome), f.versao) else "")), ephemeral=True)


async def descanso_longo(b, it, _, quais):
    """PDF 187: todos os PV e espaços de magia, e um nível a menos de exaustão."""
    if b.combate.aberto:
        raise ErroDeFicha("O combate ainda está aberto. Encerre a luta antes do descanso.")
    if not quais or not all(k in b.arquivo.fichas for k in quais):
        raise ErroDeFicha("Escolha quem vai descansar.")
    fichas = [b.arquivo.fichas[k] for k in quais]
    if caidos := [f.nome for f in fichas if not pv_de(b, f)[0]]:
        raise ErroDeFicha(f"Com 0 PV não dá para começar o descanso longo: {', '.join(caidos)}. Cure antes, ou deixe fora do descanso.")
    como = {}
    for f in fichas:
        exaustao = max(f.exaustao, b.combate.condicoes_de(normalizar(f.nome), f.versao).get("exhaustion", 0) - 1)
        como[normalizar(f.nome)] = {"versao": f.versao, "pv": f.pv_maximo // 2 if exaustao >= 4 else f.pv_maximo,
                                    "espacos": {n: total for n, (_, total) in f.espacos.items()},
                                    "usos": {r["cod"]: r["total"] for r in b.recursos.que_voltam(b, f, False)[0]}}
    b.combate.descansar(como)
    cansados = [f.nome for f in fichas if f.exaustao]
    e = b.painel("🌙 Descanso longo", f"{', '.join(f.nome for f in fichas)}: PV cheios e espaços de magia de volta.\n"
                 "Voltam também até metade dos Dados de Vida e as habilidades de descanso longo: marque isso, e o descanso, no Ice5e."
                 + (f"\n⚠️ {', '.join(cansados)}: tire 1 nível de exaustão na ficha do Ice5e." if cansados else ""))
    await it.followup.send(embed=e, ephemeral=True)
    b.anotar(it, "mestre", e.title, e.description)
    await it.publicar(embed=b.painel("🌙 Descanso longo", f"Descansaram: {', '.join(f.nome for f in fichas)}.\n"
                                     "PV, espaços de magia e habilidades de descanso longo já voltaram na `/ficha`. Marque o descanso longo também no Ice5e."))


async def combate_desfazer(b, it, _):
    await it.followup.send(f"Desfeito: {b.combate.voltar_atras()}.", ephemeral=True)


async def link(b, it, _, personagem, endereco):
    await b.cadastrar_link(it, b.achar(personagem), endereco)


async def link_escrita(b, it, _, personagem, endereco):
    f = b.achar(personagem)
    b.guardar_escrita(it, f, endereco)
    await it.followup.send(f"✍️ Link de escrita de **{f.nome}** guardado. Em **Visão geral**, **Mandar para o Ice5e** leva os PV e as condições daqui.", ephemeral=True)


def mudanca_de(b, f: Ficha, la: Ficha) -> tuple[dict, dict, list[str]]:
    """O que sugerir ao Ice5e, o que anotar como mandado e como dizer. la: a ficha como está no Ice5e agora.

    Só vai o que a Mesa mudou desde a ficha ou desde o último envio: o que o jogador mexeu lá depois é dele.
    """
    chave = normalizar(f.nome)
    aqui, antes = b.combate.estado_de(chave, f.versao), b.links.mandado(chave, f.versao)
    postas, vida, vida_la = aqui.get("condicoes", {}), f.combate.get("hitPoints") or {}, la.combate.get("hitPoints") or {}
    # a ficha daqui pode já trazer o que saiu da Mesa: era e dele são a exaustão e as condições que o próprio jogador marcou
    era, dele, ja = antes.get("era", f.exaustao), antes.get("dele", f.condicoes), set(antes.get("condicoes", []))
    campos = [("currentHp", "PV", aqui.get("pv") is not None, inteiro(vida.get("current")), inteiro(vida_la.get("current")), pv_de(b, f)[0]),
              ("temporaryHp", "PV temporários", aqui.get("temp") is not None, inteiro(vida.get("temporary")), inteiro(vida_la.get("temporary")), temporarios_de(b, f)),
              ("exhaustion", "Exaustão", "exhaustion" in postas, era, la.exaustao, max(era, postas.get("exhaustion", 0)))]
    muda, mandado, dito = {}, {"versao": f.versao, "era": era, "dele": dele}, []
    for campo, nome, mexeu, na_ficha, de, para in campos:
        teto = 6 if campo == "exhaustion" else 9999
        ultimo, de, para = (max(0, min(teto, n)) for n in (antes.get(campo, na_ficha), antes.get(campo, de) if la is f else de, para))
        if mexeu or campo in antes:
            if para != ultimo and (de != para or campo in antes):  # voltou ao que era: desfaz a sugestão que espera lá
                muda[campo] = {"from": de, "to": para}
                dito.append(f"{nome}: {de} → {para}")
            mandado[campo] = para
    postas = {c for c in postas if c != "exhaustion"} - set(dele)
    if poe := sorted(postas - ja - (set() if la is f else set(la.condicoes))):
        muda["addConditions"] = poe
        dito.append("Põe: " + ", ".join(luta.NOMES[c] for c in poe))
    if tira := sorted(ja - postas):
        muda["removeConditions"] = tira
        dito.append("Tira: " + ", ".join(luta.NOMES[c] for c in tira))
    mandado["condicoes"] = sorted(postas & (ja | set(poe)))
    mandado["foi"] = [*{*antes.get("foi", []), *poe, *([mandado["exhaustion"]] if "exhaustion" in muda else [])}]
    return muda, mandado, dito


async def _no_ice(b, f: Ficha) -> Ficha:
    """A ficha como está lá, só para saber os valores de agora: guardar trocaria o que a luta anotou."""
    if dados := b.links.de(normalizar(f.nome)):
        try:
            nova = await b.link.baixar(dados)
            return nova if normalizar(nova.nome) == normalizar(f.nome) else f
        except ErroDeFicha:
            pass  # vale a que tenho; se ela mudou lá, o Ice5e avisa o jogador
    return f


async def mandar_ice(b, it, _):
    """Sugere a cada ficha com link de escrita o que mudou aqui. O erro de uma não para as outras."""
    com = [(k, f, url) for k, f in list(b.arquivo.fichas.items()) if (url := b.links.escrita(k))]
    if not com:
        raise ErroDeFicha("Nenhuma ficha tem o **link de escrita** ainda. O jogador cola em `/ficha` > **Ficha** > **Link do Ice5e**, ou você guarda em **Ajustes**.")
    fora = [f.nome for k, f, _ in com if b.combate.aberto and k not in b.combate.jogadores]
    com = [c for c in com if c[1].nome not in fora]
    linhas, vao = [], []
    for (k, f, url), la in zip(com, await asyncio.gather(*(_no_ice(b, f) for _, f, _ in com))):
        muda, mandado, dito = mudanca_de(b, f, la)
        if muda:
            vao.append((k, f, url, muda, dito, b.links.mandado(k, f.versao)))
            b.links.anotar_mandado(k, mandado)
        else:
            linhas.append(f"**{f.nome}**\nNada novo para mandar.")
    await lote.confirmar()  # duas cópias juntas mandariam o mesmo cartão; e sem gravar, nada sai
    for (k, f, _, _, dito, antes), r in zip(vao, await asyncio.gather(*(b.link.mandar(url, muda | {"note": "Mandado pelo Mestre"}) for _, _, url, muda, _, _ in vao), return_exceptions=True)):
        if isinstance(r, BaseException):
            b.links.anotar_mandado(k, antes)
            if not isinstance(r, ErroDeFicha):
                log.error("Erro ao mandar para o Ice5e: %s", type(r).__name__)
                r = "Algo deu errado. Nada mudou lá."
        linhas.append(f"**{f.nome}**\n" + (f"⚠️ {r}" if r else " · ".join(dito)))
    if fora:
        linhas.append(f"**Está fora da luta aberta, não mandei:** {', '.join(fora)}")
    if sem := [f.nome for k, f in b.arquivo.fichas.items() if not b.links.escrita(k)]:
        linhas.append(f"**Sem link de escrita, não mandei:** {', '.join(sem)}")
    linhas.append("-# Cada jogador vê um cartão na própria ficha do Ice5e e toca em Aceitar ou Ignorar. Espaços de magia não vão.")
    e = b.painel("Mandado para o Ice5e", "\n".join(linhas))
    await it.followup.send(embed=e, ephemeral=True)
    b.anotar(it, "ficha", e.title, e.description)


async def atualizar_todas(b, it, _):
    """Busca as fichas com link ao mesmo tempo. O erro de uma não para as outras."""
    com = [(k, f, url) for k, f in list(b.arquivo.fichas.items()) if (url := b.links.de(k))]
    if not com:
        raise ErroDeFicha("Nenhuma ficha tem o link de dados ainda. Guarde o link em **Ajustes**, no personagem.")
    achados = await asyncio.gather(*(b.buscar_pelo_link(it, k, url) for k, _, url in com), return_exceptions=True)
    linhas = []
    for (_, f, _), r in zip(com, achados):
        if isinstance(r, ErroDeFicha):
            dito = f"⚠️ {r} Continuo com a de {b.hora(f.exportada)}."
        elif isinstance(r, BaseException):
            log.error("Erro ao atualizar uma ficha", exc_info=r)
            dito = f"⚠️ Algo deu errado. Continuo com a de {b.hora(f.exportada)}."
        else:
            dito = r[0]
        linhas.append(f"**{f.nome}**\n{dito}")
    if sem := [f.nome for k, f in b.arquivo.fichas.items() if not b.links.de(k)]:
        linhas.append(f"**Sem link, não busquei:** {', '.join(sem)}")
    await it.followup.send(embed=b.painel("Fichas buscadas no Ice5e", "\n".join(linhas)), ephemeral=True)


async def enviar(b, it, _, arquivo):
    bruto = arquivo.encode("utf-8", "replace")

    async def read():
        return bruto
    await b.mestre_enviar.callback(it, SimpleNamespace(size=len(bruto), read=read))


async def vincular(b, it, cliente, personagem, jogador):
    servidor = servidor_de(cliente)
    try:
        pessoa = await servidor.fetch_member(int(jogador))
    except Exception:
        raise ErroDeFicha("Não achei essa pessoa no servidor. O bot está conectado ao Discord?") from None
    await b.mestre_vincular.callback(it, pessoa, personagem)


COMANDOS = {  # nome: (o que faz, {campo: (confere, obrigatório)})
    "rolar": (direto("cmd_rolar"), {"dados": texto(200, True), "secreto": LIGA}),
    "teste": (do_personagem("cmd_teste"), ROLAGEM | {"qual": NOME, "atributo": um_de(ATRIBUTOS), "ferramenta": texto(100)}),
    "salvaguarda": (do_personagem("cmd_salvaguarda"), ROLAGEM | {"atributo": um_de(ATRIBUTOS, True)}),
    "morte": (do_personagem("cmd_morte"), ROLAGEM),
    "ataque": (atacar, {
        "personagem": NOME, "arma": NOME, "vantagem": VANTAGEM, "duas_maos": LIGA, "outra_mao": LIGA, "secreto": LIGA,
        "dano_extra": texto(), "acerto_extra": texto(), "vezes": (lambda v: type(v) is int and 1 <= v <= 5, False), "magia": texto(100), "espaco": (ate(9), False)}),
    "magia": (conjurar, {"personagem": NOME, "magia": NOME, "rolagem": (ate(9), False), "secreto": LIGA, "espaco": (ate(9), False)}),
    "concentracao": (concentracao, {"personagem": NOME, "como": um_de(("rolar", "manteve", "perdeu"), True), "vantagem": VANTAGEM, "extra": texto()}),
    "espacos": (espacos, {"personagem": NOME, "nivel": (ate(9), True), "restam": (ate(99), True)}),
    "iniciativa": (direto("cmd_iniciativa"), {"quem": NOME, "vantagem": VANTAGEM}),
    "combate_montar": (combate_montar, {}),
    "combate_jogadores": (combate_jogadores, {"quais": (lambda v: isinstance(v, list) and len(v) <= 100 and all(isinstance(q, str) for q in v), True)}),
    "combate_rolar": (combate_rolar, {}),
    "combate_vez": (combate_vez, {"passo": um_de((1, -1)), "para": texto(120)}),
    "combate_empate": (combate_empate, {"quem": texto(120, True)}),
    "combate_encerrar": (combate_encerrar, {}),
    "descanso_longo": (descanso_longo, {"quais": (lambda v: isinstance(v, list) and len(v) <= 100 and all(isinstance(k, str) for k in v), True)}),
    "monstro_adicionar": (monstro_adicionar, {"quais": texto(1000, True)}),
    "monstro_remover": (direto("monstro_remover"), {"qual": NOME}),
    "sessao_guardar": (do_caderno("sessoes"), {"id": (NUMERO, False), "nome": texto(80), "dia": (_dia, False), "notas": texto(MAX_NOTAS)}),
    "sessao_apagar": (do_caderno("sessoes", True), {"id": (NUMERO, True)}),
    "item_guardar": (do_caderno("itens"), {"id": (NUMERO, False), "o_que": texto(200), "com": texto(100), "sessao": (NUMERO, False)}),
    "item_apagar": (do_caderno("itens", True), {"id": (NUMERO, True)}),
    "lembrete_guardar": (do_caderno("lembretes"), {"id": (NUMERO, False), "o_que": texto(200), "feito": um_de((0, 1))}),
    "lembrete_apagar": (do_caderno("lembretes", True), {"id": (NUMERO, True)}),
    "monstro_guardar": (monstro_guardar, {"antes": texto(100), "nome": (texto(60)[0], True), "texto": texto(MAX_TEXTO, True), "apelidos": texto(400)}),
    "monstro_apagar": (monstro_apagar, {"nome": NOME}),
    "grupo_guardar": (grupo_guardar, {"nome": texto(60, True), "quais": texto(1000, True)}),
    "grupo_apagar": (grupo_apagar, {"nome": texto(60, True)}),
    "monstro_editar": (monstro_editar, {"qual": NOME} | dict.fromkeys(CONFERE, (lambda v: True, False))),  # quem confere é o combate
    "monstro_atacar": (monstro_atacar, {"qual": NOME, "golpe": (ate(99), True), "quem": (ate(19), False), "vantagem": VANTAGEM, "opcao": (ate(9), False)}),
    "monstros_atacar": (monstros_atacar, {"qual": NOME, "golpe": (ate(99), True), "alvos": (alvos_certos({}, "mj"), True), "vantagem": VANTAGEM, "opcao": (ate(9), False), "medio": LIGA, "origem": um_de(luta.ORIGENS),
                                          "quais": (lambda v: isinstance(v, list) and 1 <= len(v) <= 20 and all(map(ate(19), v)) and len(set(v)) == len(v), False)}),
    "monstro_acao": (monstro_acao, {"qual": NOME, "acao": (ate(99), True), "quem": (ate(19), False)}),
    "monstros_testar": (monstros_testar, {"alvos": (alvos_certos({}, "m"), True), "atributo": um_de(ATRIBUTOS, True), "cd": (ate(99), False), "vantagem": VANTAGEM, "magia": LIGA}),
    "dano_area": (dano_area, {"alvos": (alvos_certos({"passou": bool}, "mj"), True), "partes": (dano_certo, True), "origem": um_de(luta.ORIGENS, True),
                              "metade": LIGA, "condicao": um_de(luta.NOMES), "rodadas": (ate(99), False)}),
    "monstro_iniciativa": (monstro_iniciativa, {"qual": NOME, "vantagem": VANTAGEM}),
    "monstro_dano": (monstro_dano, {"qual": NOME, "quem": (ate(19), False), "origem": um_de(luta.ORIGENS, True), "partes": (partes_certas, True)}),
    "monstro_condicao": (monstro_condicao, {"qual": NOME, "quem": (ate(19), False), "condicao": um_de(luta.NOMES, True), "nivel": (ate(6), True), "rodadas": (ate(99), False)}),
    "jogador_dano": (jogador_dano, {"personagem": NOME, "partes": (partes_certas, True)}),
    "jogador_editar": (jogador_editar, {"personagem": NOME, "pv": (ate(9999), False), "morte": (_morte_certa, False), "iniciativa": (CONFERE["total"], False)}),
    "jogador_condicao": (jogador_condicao, {"personagem": NOME, "condicao": um_de(luta.NOMES, True), "nivel": (ate(6), True), "rodadas": (ate(99), False)}),
    "combate_desfazer": (combate_desfazer, {}),
    "atualizar": (do_personagem("ficha_atualizar"), {"personagem": NOME}),
    "atualizar_todas": (atualizar_todas, {}),
    "link": (link, {"personagem": NOME, "endereco": texto(300, True)}),
    "link_escrita": (link_escrita, {"personagem": NOME, "endereco": texto(300, True)}),
    "mandar_ice": (mandar_ice, {}),
    "enviar": (enviar, {"arquivo": texto(MAX_BYTES, True)}),
    "vincular": (vincular, {"personagem": NOME, "jogador": (lambda v: isinstance(v, str) and re.fullmatch(r"\d{1,20}", v, re.ASCII), True)}),
    "regra": (direto("cmd_regra"), {"busca": texto(200, True), "publico": LIGA}),
    "owlbear": (direto("mestre_owlbear"), {"trocar": LIGA}),
    "monstro": (direto("mestre_monstro"), {"nome": texto(100, True)}),
}

# onde cada comando do Discord aparece no painel: um teste confere que nenhum ficou de fora
ONDE_FICA = {
    "ficha": "Personagem",
    "rolar": "Dados", "teste": "Personagem", "salvaguarda": "Personagem", "ataque": "Personagem", "morte": "Personagem",
    "iniciativa": "Personagem e Combate", "combate": "Combate", "monstro adicionar": "Combate", "monstro remover": "Combate",
    "ficha ver": "Ficha", "ficha analisar": "Conferência", "ficha atualizar": "Ajustes", "ficha link": "Ajustes", "inventario": "Itens",
    "mestre ver": "Ficha", "mestre analisar": "Conferência", "mestre fichas": "lista de personagens", "mestre link": "Ajustes",
    "mestre enviar": "Ajustes", "mestre vincular": "Ajustes", "mestre monstro": "Consulta", "mestre painel": "a própria tela",
    "mestre owlbear": "Sessão, na aba Owlbear",
    "mestre historico": "Histórico",
    "regra": "Consulta", "regras": "Consulta", "historico": "Histórico", "ajuda": "a própria tela",
}


# --- servidor --------------------------------------------------------------------
def servidor_de(cliente):
    return cliente.get_guild(cliente.guild_id_da_mesa)


def canais_de(cliente) -> list:
    servidor = servidor_de(cliente)
    if not servidor:
        return []
    pode = ((c, c.permissions_for(servidor.me)) for c in servidor.text_channels)
    return [c for c, p in pode if p.view_channel and p.send_messages and p.embed_links]


def nomes_dos_canais(cliente) -> list[dict]:
    """Nome repetido leva a categoria junto: mandar para o canal errado não tem volta."""
    canais = canais_de(cliente)
    vezes = Counter(c.name for c in canais)
    return [{"id": str(c.id), "nome": c.name + (f" ({c.category.name if c.category else 'sem categoria'})" if vezes[c.name] > 1 else "")} for c in canais]


class Nomes:
    """Nome das pessoas pelo ID. Pergunta ao Discord uma vez; se falhar, tenta de novo depois de um minuto."""

    def __init__(self, cliente):
        self.cliente, self.achados, self.falhas = cliente, {}, {}

    async def de(self, usuario: str) -> str:
        if usuario not in self.achados and time.monotonic() >= self.falhas.get(usuario, 0) and (servidor := servidor_de(self.cliente)):
            try:
                self.achados[usuario] = (await servidor.fetch_member(int(usuario))).display_name
            except Exception:
                self.falhas[usuario] = time.monotonic() + 60
        return self.achados.get(usuario, "alguém do servidor")

    async def trocar(self, t: str) -> str:
        """No Discord, <@123> vira o nome sozinho; aqui é preciso trocar."""
        for u in set(re.findall(r"<@!?(\d+)>", t)):
            t = re.sub(rf"<@!?{u}>", lambda _, n=await self.de(u): f"**{n}**", t)
        return t


@web.middleware
async def porteiro(pedido: web.Request, handler):  # o aiohttp exige o nome handler
    """Um site aberto no mesmo navegador não pode ler nem mandar nada aqui."""
    if urlsplit(f"//{pedido.host}").hostname not in ("127.0.0.1", "localhost"):
        return web.json_response({"erro": "Endereço recusado."}, status=403)
    if pedido.method != "GET" and (pedido.headers.get("X-Painel") != "1"
                                   or pedido.headers.get("Origin", f"http://{pedido.host}") != f"http://{pedido.host}"):
        return web.json_response({"erro": "Pedido recusado."}, status=403)
    try:
        return await handler(pedido)
    except web.HTTPException:
        raise
    except (ErroDeFicha, ErroDeDado) as erro:
        return web.json_response({"erro": str(erro)}, status=400)
    except Exception:
        log.exception("Erro no painel em %s", pedido.path)
        return web.json_response({"erro": "Algo deu errado. O detalhe está no terminal do bot."}, status=500)


async def _cabecalhos(_, resposta) -> None:
    resposta.headers.update(SEGURANCA)


def criar_app(b, cliente) -> web.Application:
    """b é o módulo do bot, para usar os mesmos dados que ele tem na memória."""
    nomes = Nomes(cliente)

    async def pagina(pedido):
        return web.FileResponse(PASTA / ARQUIVOS[pedido.path])

    async def estado(_):
        dono = {k: u for u, k in b.arquivo.vinculos.items()}
        await asyncio.gather(*(nomes.de(u) for u in dono.values()))  # todos de uma vez; depois ficam guardados
        mesa, dentro = b.fichas_da_mesa(), b.no_combate()
        fichas = [{"chave": k, "nome": f.nome, "resumo": b.resumo(f), "ca": ca(f), "exportada": b.hora(f.exportada),
                   "pv": [inteiro((f.combate.get("hitPoints") or {}).get("current")), f.pv_maximo],
                   "condicoes": [CONDICOES[c] for c in f.condicoes] + [f"exaustão {f.exaustao}"] * bool(f.exaustao),
                   "espacos": [[n, *v, f.espacos[n][0]] for n, v in espacos_de(b, f).items()],
                   "jogador": await nomes.de(dono[k]) if k in dono else "", "link": bool(b.links.de(k)), "escrita": bool(b.links.escrita(k))}
                  for k, f in list(b.arquivo.fichas.items())]
        rolados, ordem = b.combate.rolados, [o["quem"] for o in b.ordem_do_combate()]
        lugar = {q: i for i, q in enumerate(ordem)}
        prazos = {f"m:{m['nome']}": [b.combate.prazos_de(lugar, f"m:{m['nome']}", n, tem) for n, tem in enumerate(m.get("condicoes", []))] for m in b.combate.monstros} \
            | {f"j:{k}": [b.combate.prazos_de(lugar, f"j:{k}", 0, b.combate.condicoes_de(k, f.versao))] for k, f in mesa.items()}
        nomes_de = {f"j:{k}": f.nome for k, f in mesa.items()} | {f"m:{m['nome']}": m["nome"] for m in b.combate.monstros}
        vencidas = [{"quem": q, "nome": nomes_de[q] + (f" ({n + 1}º)" if len(todos) > 1 else ""), "n": n, "condicao": c, "dita": luta.NOMES[c]}
                    for q, todos in prazos.items() for n, faltam in enumerate(todos) for c, p in faltam.items() if not p]

        def marca(condicoes, faltam) -> str:
            quanto = lambda c: "" if c not in faltam else f" ({faltam[c]} rodada{'s' * (faltam[c] > 1)})" if faltam[c] else " (acabou?)"  # noqa: E731
            return ", ".join(luta.NOMES[c] + (f" {v}" if c == "exhaustion" else "") + quanto(c) for c, v in condicoes.items())

        monstros = [{k: v for k, v in b.combate.ficha(m, livro_de(b, m)).items() if k not in ("texto", "texto_mudado", "notas", "condicoes")}
                    | {"pesa": [pesa(c) for c in b.combate.ficha(m, livro_de(b, m))["condicoes"]], "tipo": tipo_de(b.combate.ficha(m, livro_de(b, m))["texto"]), "defende": tem_defesa(b.combate.ficha(m, livro_de(b, m))["texto"]), "lembrete": (re.search(r"\*\*Regeneração:\*\*\s*(.+)", b.combate.ficha(m, livro_de(b, m))["texto"]) or ["", ""])[1], "marcas": [marca(tem, faltam) for tem, faltam in zip(m.get("condicoes", []), prazos[f"m:{m['nome']}"])], "prazos": prazos[f"m:{m['nome']}"]}
                    for m in b.combate.monstros]
        return web.json_response({
            "ligado": cliente.is_ready(), "canais": nomes_dos_canais(cliente), "fichas": fichas,
            "combate": {"aberto": b.combate.aberto, "rolado": b.combate.rolado, "vez": b.combate.vez, "rodada": b.combate.rodada,
                        "ordem": ordem, "vencidas": vencidas, "empates": b.empates_abertos(),
                        "desfazer": b.combate.desfazer[-1][0] if b.combate.desfazer else "", "monstros": monstros, "perigo": perigo_de(b, dentro),
                        "jogadores": [{"chave": k, "nome": f.nome, "dentro": k in dentro, "total": rolados.get(k, [None])[0],
                                         "pv": pv_de(b, f), "temp": temporarios_de(b, f), "condicoes": b.combate.condicoes_de(k, f.versao), "morte": b.combate.morte_de(k, f.versao), "concentra": b.combate.concentra_de(k, f.versao), "prazos": prazos[f"j:{k}"][0],
                                         "pesa": pesa(dict.fromkeys(f.condicoes, 1) | b.combate.condicoes_de(k, f.versao), f.exaustao)} for k, f in mesa.items()]},
            "testes": b.TESTES, "atributos": ATRIBUTOS, "pericias": {f"p:{k}": a for k, (_, a) in PERICIAS.items()}, "tipos": TIPOS, "danos": luta.TIPOS, "origens": luta.ORIGENS,
            "condicoes": [{"chave": k, "nome": n, "efeito": luta.EFEITOS[k]} for k, n in luta.NOMES.items()]})

    async def geral(_):
        return web.json_response({"personagens": [geral_de(f) for f in list(b.arquivo.fichas.values())]})

    async def ficha(pedido):
        f = b.achar(pedido.query.get("nome", ""))
        analise, numeros, todas = quadro(b.painel_analise(f)), b.numeros_de_ataque(f), magias_de(b, f)
        textos = texto_dos_ataques(b, f, todas)
        analise["texto"] = analise["texto"].replace(" Se algo estiver certo do jeito que está, explique ao Mestre.", "")  # aqui quem lê é o Mestre
        return web.json_response({
            "chave": normalizar(f.nome), "nome": f.nome, "ficha": quadro(b.painel_ficha(f)), "analise": analise,
            "inventario": quadro(b.painel_inventario(f, pedido.query.get("filtro", "")[:100])),
            "atributos": {k: {"valor": inteiro(f.c["attributes"][k]["score"], 10), "mod": f.mod(k)} for k in ATRIBUTOS},
            "bonus": {f"s:{k}": f.salvaguarda(k) for k in ATRIBUTOS} | {"iniciativa": f.iniciativa}
            | {t: (f.pericia if t[0] == "p" else f.teste_atributo)(t[2:]) for t in b.TESTES},
            "magias": todas, "ataques": f.ataques, "armas": [{"valor": n, "nome": pt, "acerto": numeros[n][0], "dano": numeros[n][1], "texto": textos.get(n, "")} for n, pt in b.nomes_de_ataque(f).items()],
            "ferramentas": [{"valor": t, "nome": item(t)} for t in f.ferramentas]})

    async def monstro(pedido):
        m = b.combate.monstro(pedido.query.get("nome", ""))
        f = b.combate.ficha(m, livro_de(b, m))
        titulos = {t: luta.campo(f["texto"], t) for t in ("Vulnerável a", "Resistente a", "Imune a", "Imune às condições")}
        imune = luta.imune_a(f["texto"])
        return web.json_response(f | {
            "golpes": luta.golpes(f["texto"]), "multiplos": luta.multiplos(f["texto"]), "ataques": luta.quantos_ataques(f["texto"]), "acoes": luta.acoes_com_teste(f["texto"]),
            "defesas": {t: v for t, v in titulos.items() if v}, "tipos": luta.TIPOS, "origens": luta.ORIGENS,
            "lista_condicoes": [{"chave": k, "nome": n, "efeito": luta.EFEITOS[k], "imune": k in imune} for k, n in luta.NOMES.items()]})

    async def monstros(_):
        def numero(m, sigla):
            achado = re.search(rf"\*\*{sigla}:\*\* *(\d+)", m["texto"])
            return int(achado[1]) if achado else None
        return web.json_response({"grupos": b.monstros.grupos, "monstros": [
            {k: m[k] for k in ("nome", "en", "nd", "tipo")} | {"ca": numero(m, "CA"), "pv": numero(m, "PV"), "apelidos": b.monstros.apelidos_de(m),
                                                               "da_mesa": normalizar(m["nome"]) in b.monstros.meus} for m in b.monstros.todos]})

    async def monstro_guardado(pedido):
        m = b.monstros.achar(pedido.query.get("nome", ""))
        da_mesa = normalizar(m["nome"]) in b.monstros.meus
        return web.json_response({k: m[k] for k in ("nome", "en", "nd", "tipo", "texto")} | {
            "da_mesa": da_mesa, "troca_o_original": da_mesa and b.monstros.do_livro(m["nome"]), "apelidos": m.get("apelidos", []), "fonte": m.get("fonte", "")})

    async def sugestoes(pedido):
        tipo, q = pedido.query.get("tipo"), pedido.query.get("q", "")[:100]
        if tipo == "pessoa":
            servidor = servidor_de(cliente)
            if not servidor or not q.strip():
                return web.json_response([])
            procurar = getattr(cliente, "procurar_pessoas", None) or servidor.query_members
            pessoas = await procurar(q.strip(), limit=10)
            return web.json_response([{"nome": p.display_name, "valor": str(p.id)} for p in pessoas if not p.bot])
        completar = {"regra": b.completar_regra, "monstro": b.completar_monstro}.get(tipo)
        if not completar:
            raise ErroDeFicha("Não sei sugerir isso.")
        return web.json_response([{"nome": c.name, "valor": c.value} for c in await completar(Pedido(), q)])

    async def historico(pedido):
        quantos, tipo = pedido.query.get("quantos", "30"), pedido.query.get("tipo", "")
        if not re.fullmatch(r"\d{1,4}", quantos, re.ASCII) or tipo and tipo not in TIPOS:
            raise ErroDeFicha("Não entendi esse filtro do histórico.")
        achados = await asyncio.to_thread(b.historico.ler, int(quantos), ficha=normalizar(pedido.query.get("ficha", "")), tipo=tipo)
        return web.json_response([{k: e.get(k) for k in ("quando", "tipo", "nome", "titulo", "secreto")}
                                  | {"texto": await nomes.trocar(str(e["texto"]))} for e in achados])

    async def sessoes(_):
        return web.json_response(b.sessoes.tudo())

    async def owlbear(_):
        codigo = b.sala.codigo
        return web.json_response({"codigo": codigo, "ate": b.validade(codigo)} if b.codigo_vale(codigo) else {"codigo": "", "ate": ""})

    async def comando(pedido):
        try:
            corpo = json.loads(await pedido.text())
            fazer, aceita = COMANDOS[corpo["comando"]]
            campos = corpo["campos"]
            certo = campos.keys() <= aceita.keys() and all(c in campos or not precisa for c, (_, precisa) in aceita.items())
        except (ValueError, KeyError, TypeError, AttributeError):
            raise ErroDeFicha("Não entendi esse pedido.") from None
        if not certo or not all(aceita[c][0](v) for c, v in campos.items()):
            raise ErroDeFicha("Confira os campos: falta algum, ou um deles tem um valor que não aceito.")
        canal = None
        if corpo.get("canal"):
            canal = next((c for c in canais_de(cliente) if str(c.id) == corpo["canal"]), None)
            if not canal:
                raise ErroDeFicha("O bot não consegue escrever nesse canal agora. Escolha outro, ou **Só aqui**. Nada foi feito.")
        it = Pedido(canal)
        await fazer(b, it, cliente, **campos)
        for m in it.mensagens:
            m["texto"] = await nomes.trocar(m["texto"])
        return web.json_response({"mensagens": it.mensagens, "enviado": it.enviado, "aviso": it.aviso, "testes": it.testes,
                                  "golpes": golpes_de("\n".join(m["texto"] for m in it.mensagens), corpo["comando"] == "magia") if corpo["comando"] in ("ataque", "monstro_atacar", "monstro_acao", "magia") else []})

    app = web.Application(middlewares=[porteiro], client_max_size=2 * MAX_BYTES + 100_000)
    app.on_response_prepare.append(_cabecalhos)
    for caminho in ARQUIVOS:
        app.router.add_get(caminho, pagina)
    app.router.add_get("/api/estado", estado)
    app.router.add_get("/api/geral", geral)
    app.router.add_get("/api/ficha", ficha)
    app.router.add_get("/api/monstro", monstro)
    app.router.add_get("/api/monstros", monstros)
    app.router.add_get("/api/monstro_guardado", monstro_guardado)
    app.router.add_get("/api/sessoes", sessoes)
    app.router.add_get("/api/owlbear", owlbear)
    app.router.add_get("/api/sugestoes", sugestoes)
    app.router.add_get("/api/historico", historico)
    app.router.add_post("/api/comando", comando)
    return app


async def ligar(b, cliente, porta: int = PORTA) -> web.AppRunner | None:
    """Sem o painel o bot continua valendo: porta ocupada só vira aviso."""
    corredor = web.AppRunner(criar_app(b, cliente), access_log=None)
    await corredor.setup()
    try:
        await web.TCPSite(corredor, "127.0.0.1", porta).start()
    except OSError:
        await corredor.cleanup()
        log.warning("O painel não abriu: a porta %d está ocupada. O resto do bot funciona.", porta)
        return None
    log.info("Painel do Mestre: http://127.0.0.1:%d", porta)
    return corredor
