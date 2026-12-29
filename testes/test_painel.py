"""Painel do Mestre no navegador: usa os mesmos comandos do Discord, grava nos mesmos arquivos e só abre neste PC."""
import asyncio
import json
import re
import socket
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from aiohttp.test_utils import TestClient, TestServer

import bot
from icebot import painel
from icebot.fichas import Arquivo, Ficha
from icebot.link import ErroDeLink
from test_bot import dados_ficha, mesa  # noqa: F401 (mesa é fixture)
from test_comandos_link import BOM, nova, site  # noqa: F401 (site é fixture)


class Discord:
    """O pedaço do Discord que o painel usa: um canal e duas pessoas."""
    guild_id_da_mesa = 10

    def __init__(self):
        self.canal = SimpleNamespace(id=77, name="mesa", send=AsyncMock(), permissions_for=lambda eu: SimpleNamespace(
            view_channel=True, send_messages=True, embed_links=True))
        fechado = SimpleNamespace(id=78, name="fechado", send=AsyncMock(), permissions_for=lambda eu: SimpleNamespace(
            view_channel=True, send_messages=False, embed_links=True))
        gente = [SimpleNamespace(id=1, display_name="Pessoa Um", bot=False, mention="<@1>"),
                 SimpleNamespace(id=2, display_name="Pessoa Dois", bot=False, mention="<@2>"),
                 SimpleNamespace(id=3, display_name="Pessoa Robô", bot=True, mention="<@3>")]
        self.guild = SimpleNamespace(
            me=object(), text_channels=[self.canal, fechado], query_members=AsyncMock(return_value=gente),
            fetch_member=AsyncMock(side_effect=lambda i: next(p for p in gente if p.id == i)))

    def is_ready(self): return True
    def get_guild(self, i): return self.guild if i == 10 else None


CABECALHO = {"X-Painel": "1"}


@pytest.fixture
def cli(mesa):  # noqa: F811
    d = Discord()

    def usar(*passos):
        """Cada passo é (comando, campos) ou o endereço de uma leitura. Devolve [(status, resposta)]."""
        async def ir():
            async with TestClient(TestServer(painel.criar_app(bot, d))) as c:
                saida = []
                for p in passos:
                    if isinstance(p, str):
                        r = await c.get(p)
                    else:
                        corpo = {"comando": p[0], "campos": p[1]} | (p[2] if len(p) > 2 else {})
                        r = await c.post("/api/comando", json=corpo, headers=CABECALHO)
                    saida.append((r.status, await r.json()))
                return saida
        return asyncio.run(ir())
    usar.discord, usar.mesa = d, mesa
    return usar


def ok(respostas):
    assert [s for s, _ in respostas] == [200] * len(respostas), respostas
    return respostas[-1][1]


def texto(r):
    return "\n".join((m.get("titulo") or "") + "\n" + m["texto"] for m in r["mensagens"])


NA_MESA = {"canal": "77"}


# --- segurança -------------------------------------------------------------
def pedir(metodo, caminho, **k):
    async def ir():
        async with TestClient(TestServer(painel.criar_app(bot, Discord()))) as c:
            r = await c.request(metodo, caminho, **k)
            return r.status, await r.text(), r.headers
    return asyncio.run(ir())


def test_site_de_fora_nao_le_nem_manda_no_painel(mesa):  # noqa: F811
    assert pedir("GET", "/api/estado", headers={"Host": "site-ruim.com"})[0] == 403
    corpo = json.dumps({"comando": "combate_montar", "campos": {}})
    assert pedir("POST", "/api/comando", data=corpo)[0] == 403  # sem o cabeçalho do painel
    assert pedir("POST", "/api/comando", data=corpo, headers=CABECALHO | {"Origin": "https://site-ruim.com"})[0] == 403
    assert pedir("POST", "/api/comando", data=corpo, headers=CABECALHO | {"Origin": "null"})[0] == 403
    assert not bot.combate.aberto


def test_pagina_abre_e_nao_busca_nada_de_fora(mesa):  # noqa: F811
    for caminho in ("/", "/painel.css", "/painel.js"):
        status, corpo, cab = pedir("GET", caminho)
        assert status == 200 and corpo
        assert "default-src 'none'" in cab["Content-Security-Policy"] and cab["X-Content-Type-Options"] == "nosniff"
        assert not re.search(r"(src|href)=.https?:|@import|innerHTML|insertAdjacentHTML", corpo)
    assert pedir("GET", "/../.env")[0] == 404 and pedir("GET", "/bot.py")[0] == 404


def test_servidor_so_escuta_neste_pc(mesa, monkeypatch):  # noqa: F811
    async def ir():
        s = await painel.ligar(bot, Discord(), porta=0)
        try:
            return [e[0] for e in s.addresses]
        finally:
            await s.cleanup()
    assert asyncio.run(ir()) == ["127.0.0.1"]


def test_porta_ocupada_nao_derruba_o_bot(mesa):  # noqa: F811
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        s.listen()
        assert asyncio.run(painel.ligar(bot, Discord(), porta=s.getsockname()[1])) is None


def test_comando_ou_campo_estranho_e_recusado(cli):
    for passo in (("nada", {}), ("__init__", {}), ("rolar", {"dados": 5}), ("rolar", {"dados": "1d6", "outro": 1}), ("rolar", {}),
                  ("rolar", {"dados": "9" * 5000}), ("teste", {"personagem": "Ana", "qual": "p:stealth", "vantagem": 7}),
                  ("salvaguarda", {"personagem": "Ana", "atributo": "sorte"}), ("ataque", {"personagem": "Ana", "arma": "Rapier", "vezes": 99}),
                  ("ataque", {"personagem": "Ana", "arma": "Rapier", "vezes": True}), ("combate_jogadores", {"quais": "ana"})):
        [(status, r)] = cli(passo)
        assert status == 400 and r["erro"], passo


# --- rolagens ----------------------------------------------------------------
def test_rola_pelo_personagem_sem_ser_o_dono(cli):
    r = ok(cli(("teste", {"personagem": "Bia", "qual": "p:stealth"})))
    assert "Bia: Furtividade" in texto(r) and "+ 10" in texto(r)
    for passo in (("salvaguarda", {"personagem": "Bia", "atributo": "dexterity", "vantagem": 1}), ("morte", {"personagem": "Bia"}),
                  ("ataque", {"personagem": "Bia", "arma": "Rapier", "vezes": 2}), ("iniciativa", {"quem": "Bia"})):
        assert "Bia" in texto(ok(cli(passo)))
    assert bot.arquivo.vinculos == {"1": "ana"}  # rolar por alguém não muda quem joga


def test_erro_do_comando_chega_em_portugues(cli):
    [(status, r)] = cli(("ataque", {"personagem": "Ana", "arma": "canhão"}))
    assert status == 400 and "não está na sua ficha" in r["erro"]
    [(status, r)] = cli(("rolar", {"dados": "abc"}))
    assert status == 400 and "2d6+3" in r["erro"]


def test_defeito_interno_nao_mostra_detalhe(cli, monkeypatch):
    monkeypatch.setattr(bot, "rolar", lambda *a, **k: 1 / 0)
    [(status, r)] = cli(("rolar", {"dados": "1d6"}))
    assert status == 500 and "division" not in r["erro"]


def test_so_vai_para_o_canal_quando_o_mestre_escolhe(cli):
    enviar = cli.discord.canal.send
    r = ok(cli(("rolar", {"dados": "1d6"})))
    assert not enviar.called and r["enviado"] is False
    assert bot.historico.ler(1)[0]["secreto"]  # só o Mestre viu
    r = ok(cli(("rolar", {"dados": "1d6"}, NA_MESA)))
    assert enviar.call_count == 1 and r["enviado"] is True and not bot.historico.ler(1)[0]["secreto"]
    ok(cli(("rolar", {"dados": "1d6", "secreto": True}, NA_MESA)))
    assert enviar.call_count == 1


def test_canal_que_o_bot_nao_pode_usar_e_recusado_antes_de_rolar(cli):
    for canal in ("78", "999", "abc"):
        [(status, r)] = cli(("rolar", {"dados": "1d6"}, {"canal": canal}))
        assert status == 400 and "canal" in r["erro"]
    assert bot.historico.ler(5) == []


def test_se_o_discord_falhar_a_rolagem_nao_se_perde(cli):
    cli.discord.canal.send.side_effect = OSError("caiu")
    r = ok(cli(("rolar", {"dados": "1d6"}, NA_MESA)))
    assert r["mensagens"] and "não consegui" in r["aviso"].lower() and r["enviado"] is False


# --- combate --------------------------------------------------------------------
def test_combate_inteiro_grava_e_vale_no_discord(cli):
    cli.mesa.vincular(2, "Bia")
    e = ok(cli(("combate_montar", {}), "/api/estado"))["combate"]
    assert e["aberto"] and [j["dentro"] for j in e["jogadores"]] == [True, True]
    ok(cli(("combate_jogadores", {"quais": ["ana"]}), ("monstro_adicionar", {"quais": "3 lobos, Vulto = vampiro"})))
    salvo = json.loads(bot.combate.arq.read_text("utf-8"))
    assert salvo["jogadores"] == ["ana"] and [m["nome"] for m in salvo["monstros"]] == ["3 lobos", "Vulto"]
    assert "Vulto" in str(bot.tela_combate.Tela(bot).montar("gente").to_components())  # o painel do Discord lê o mesmo combate
    r = ok(cli(("combate_rolar", {}, NA_MESA)))
    publico = cli.discord.canal.send.call_args.kwargs["embed"].description
    assert "Vulto" in publico and "ampiro" not in publico and "Bia" not in publico and "Ana" in texto(r)
    antes = dict(bot.combate.rolados)
    ok(cli(("monstro_adicionar", {"quais": "Capanga +2"}, NA_MESA)))
    assert cli.discord.canal.send.call_count == 2 and bot.combate.rolados == antes
    e = ok(cli(("monstro_remover", {"qual": "3 lobos"}), "/api/estado"))["combate"]
    assert [m["nome"] for m in e["monstros"]] == ["Vulto", "Capanga"]
    assert not ok(cli(("combate_encerrar", {}), "/api/estado"))["combate"]["aberto"]


def test_combate_so_aceita_jogador_da_mesa(cli):
    ok(cli(("combate_montar", {}), ("combate_jogadores", {"quais": ["ana", "bia", "ninguem"]})))
    assert bot.combate.jogadores == ["ana"]  # Bia não tem jogador


def test_iniciativa_de_todos_e_de_um_no_combate(cli):
    assert "Ana" in texto(ok(cli(("iniciativa", {"quem": "todos"}))))
    ok(cli(("combate_montar", {}), ("iniciativa", {"quem": "Ana"})))
    assert "ana" in bot.combate.rolados


# --- fichas ----------------------------------------------------------------------
def test_estado_e_ficha_trazem_o_que_a_tela_mostra(cli):
    e = ok(cli("/api/estado"))
    ana = next(f for f in e["fichas"] if f["chave"] == "ana")
    assert ana["nome"] == "Ana" and ana["pv"] == [38, 38] and ana["jogador"] == "Pessoa Um" and ana["link"] is False
    assert [c["nome"] for c in e["canais"]] == ["mesa"]  # só onde o bot consegue escrever
    f = ok(cli("/api/ficha?nome=ana&filtro=carta"))
    assert f["ataques"] == 1
    assert {a["valor"] for a in f["armas"]} >= {"Rapier", "Quarterstaff"}
    assert "Carta" in f["inventario"]["texto"] and "Conferência" in f["analise"]["titulo"] and f["ficha"]["campos"]
    assert f["bonus"]["p:stealth"] == 10 and f["bonus"]["s:dexterity"] == 7 and f["bonus"]["a:strength"] == 0
    assert f["atributos"]["dexterity"]["mod"] == (f["atributos"]["dexterity"]["valor"] - 10) // 2
    assert ok(cli("/api/estado"))["pericias"]["p:stealth"] == "dexterity"
    assert cli("/api/ficha?nome=ninguem")[0][0] == 400
    assert bot.historico.ler(5) == []  # abrir uma ficha não enche o histórico


def test_cada_arma_do_jogador_vem_explicada(cli):
    f = bot.arquivo.fichas["ana"]
    f.c["combat"]["weapons"] += [
        {"name": "Dagger", "damage": "1d4", "properties": "Finesse, Light, Thrown", "range": "20/60", "isRanged": False, "isFinesse": True, "damageType": "Piercing"},
        {"name": "Longbow", "damage": "1d8", "properties": "Ammunition, Heavy, Two-Handed", "range": "150/600", "isRanged": True},
        {"name": "Whip", "damage": "1d4", "properties": ["Finesse", "Reach"], "isRanged": False},
        {"name": "Torta", "damage": "1", "properties": "Gostosa", "range": "longe", "isRanged": True}]
    armas = {a["valor"]: a["texto"] for a in ok(cli("/api/ficha?nome=ana"))["armas"]}
    assert "20/60 pés (6/18 m)" in armas["Dagger"] and "**Acuidade:**" in armas["Dagger"] and "**Leve:**" in armas["Dagger"]
    assert "À distância: 150/600 pés (45/180 m)" in armas["Longbow"] and "**Duas Mãos:**" in armas["Longbow"] and "Corpo a corpo" not in armas["Longbow"]
    assert "10 pés (3 m)" in armas["Whip"]
    assert "Com as duas mãos: 1d8" in armas["Quarterstaff"]
    assert armas["Torta"] == ""  # o que não se entende não vira regra inventada


def test_canais_de_nome_igual_mostram_a_categoria(cli):
    c = cli.discord.canal
    c.category = SimpleNamespace(name="Campanha")
    cli.discord.guild.text_channels.append(SimpleNamespace(**vars(c) | {"id": 79, "category": SimpleNamespace(name="Outra mesa")}))
    cli.discord.guild.text_channels.append(SimpleNamespace(**vars(c) | {"id": 80, "name": "solto", "category": None}))
    assert [c["nome"] for c in ok(cli("/api/estado"))["canais"]] == ["mesa (Campanha)", "mesa (Outra mesa)", "solto"]


def test_vincular_grava_e_avisa_quem_ficou_sem_ficha(cli):
    r = ok(cli(("vincular", {"personagem": "Ana", "jogador": "2"})))
    assert Arquivo(bot.arquivo.pasta, bot.arquivo.arq).vinculos == {"2": "ana"}
    assert "sem ficha" in texto(r) and "Pessoa Um" in texto(r) and "<@" not in texto(r)
    [(status, r)] = cli(("vincular", {"personagem": "Ana", "jogador": "3"}))
    assert status == 400 and "bot" in r["erro"]
    pessoas = ok(cli("/api/sugestoes?tipo=pessoa&q=pes"))
    assert [p["nome"] for p in pessoas] == ["Pessoa Um", "Pessoa Dois"]


def test_link_e_atualizar_trocam_a_ficha_sem_mostrar_o_endereco(cli, site):  # noqa: F811
    site["resposta"] = nova(ouro=50)
    r = cli(("link", {"personagem": "Ana", "endereco": BOM}), "/api/estado", "/api/historico")
    ok(r)
    assert "AbCdEfGh" not in json.dumps(r)
    assert bot.links.de("ana") == BOM and bot.arquivo.fichas["ana"].moedas != {"gp": 7}
    site["resposta"] = nova(ouro=60, quando="2099-01-02T00:00:00.000Z")
    assert "Moedas" in texto(ok(cli(("atualizar", {"personagem": "Ana"}))))
    site["resposta"] = ErroDeLink("O Ice5e não respondeu agora.")
    assert "não respondeu" in texto(ok(cli(("atualizar", {"personagem": "Ana"}))))
    assert site["pedidos"]


def test_enviar_arquivo_guarda_a_ficha(cli):
    r = ok(cli(("enviar", {"arquivo": json.dumps(dados_ficha("Caio"))}), "/api/estado"))
    assert "Caio" in [f["nome"] for f in r["fichas"]]
    assert cli(("enviar", {"arquivo": "{"}))[0][0] == 400


# --- consultas ----------------------------------------------------------------------
def test_regra_monstro_sugestoes_e_historico(cli):
    s = ok(cli("/api/sugestoes?tipo=regra&q=agarrar"))
    assert "garr" in s[0]["nome"].lower()
    r = ok(cli(("regra", {"busca": s[0]["valor"]}, NA_MESA)))
    assert r["mensagens"][0]["campos"] is not None and not cli.discord.canal.send.called
    ok(cli(("regra", {"busca": s[0]["valor"], "publico": True}, NA_MESA)))
    assert cli.discord.canal.send.call_count == 1
    m = ok(cli("/api/sugestoes?tipo=monstro&q=lobo"))
    assert "Lobo" in texto(ok(cli(("monstro", {"nome": m[0]["valor"]}, NA_MESA))))
    assert cli.discord.canal.send.call_count == 1  # monstro nunca vai para a mesa
    ok(cli(("rolar", {"dados": "1d6"})))
    h = ok(cli("/api/historico?tipo=rolagem&quantos=5"))
    assert h[0]["titulo"] == "🎲 1d6" and "usuario" not in h[0]
    assert cli("/api/historico?quantos=abc")[0][0] == 400


SO_NO_SITE = {"link_escrita", "mandar_ice", "owlbear", "sessao_guardar", "sessao_apagar", "item_guardar", "item_apagar", "lembrete_guardar", "lembrete_apagar", "atualizar_todas", "monstro_guardar", "monstro_apagar", "grupo_guardar", "grupo_apagar", "descanso_longo", "monstro_acao", "monstros_atacar", "monstros_testar", "dano_area", "concentracao"}  # áreas novas do painel: ficam só na Mesa do Mestre do site


def test_todo_comando_do_mestre_existe_no_painel():
    """Comando novo no Discord sem lugar no painel faz este teste falhar."""
    from discord import app_commands
    todos = {c.qualified_name for g in (bot.grupo_mestre, bot.grupo_monstro, bot.grupo_ficha) for c in g.commands}
    todos |= {n.name for n in vars(bot).values() if isinstance(n, app_commands.Command) and n.parent is None}
    assert todos == set(painel.ONDE_FICA)
    js = (bot.RAIZ / "painel" / "painel.js").read_text("utf-8")
    for comando in painel.COMANDOS.keys() - SO_NO_SITE:
        assert f'"{comando}"' in js, comando
