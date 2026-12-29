"""Link de escrita do Ice5e: o painel sugere PV e condições, e o jogador aceita na ficha dele. Usa um site de mentira, nunca o Ice5e."""
import asyncio
import json

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

import bot
from icebot import link
from icebot.fichas import ErroDeFicha, Ficha
from icebot.link import ErroDeLink
from test_bot import dados_ficha, mesa  # noqa: F401 (mesa é fixture)
from test_painel import cli, ok, texto  # noqa: F401 (cli é fixture)

DADOS, ESCRITA = "https://sheet.ice5e.com/AbCdEfGh12345678.json", "https://sheet.ice5e.com/EsCrItA123456789.json"


@pytest.fixture
def ice(monkeypatch):
    """Guarda o que seria mandado. naficha: o que o Ice5e tem agora (None: não responde)."""
    visto = {"mandou": [], "naficha": None, "erro": None}

    async def mandar(url, mudanca):
        if visto["erro"]:
            raise visto["erro"]
        visto["mandou"].append((url, mudanca))

    async def baixar(url):
        if visto["naficha"] is None:
            raise ErroDeLink("O Ice5e não respondeu agora.")
        return Ficha(visto["naficha"])
    monkeypatch.setattr(link, "mandar", mandar)
    monkeypatch.setattr(link, "baixar", baixar)
    return visto


def ana(pv=38, condicoes=(), **k):
    d = dados_ficha("Ana")
    d["character"]["combat"]["hitPoints"]["current"] = pv
    d["character"]["activeConditions"] = list(condicoes)
    return d


def ligar(cli):  # noqa: F811
    ok(cli(("link_escrita", {"personagem": "Ana", "endereco": ESCRITA}), ("combate_montar", {})))


def manda(cli):  # noqa: F811
    return texto(ok(cli(("mandar_ice", {}))))


# --- o pedido ------------------------------------------------------------------------
def post_em(resposta):
    async def ir():
        app = web.Application()
        app.router.add_post("/x.json", resposta)
        async with TestServer(app) as s:
            await link.mandar(str(s.make_url("/x.json")), {"currentHp": {"from": 31, "to": 22}})
    asyncio.run(ir())


def test_manda_json_e_diz_quem_e():
    visto = []

    async def aceita(r):
        visto.append((r.headers["User-Agent"], r.content_type, await r.json()))
        return web.json_response({}, status=202)
    post_em(aceita)
    assert visto[0][0].startswith("IceStrahdBot/") and visto[0][1:] == ("application/json", {"currentHp": {"from": 31, "to": 22}})


@pytest.mark.parametrize("status, trecho", [(400, "não aceitou"), (403, "recusou"), (404, "desligado"), (405, "só leitura"), (429, "minuto"), (500, "não respondeu")])
def test_erro_do_envio_vira_aviso_claro(status, trecho):
    async def erro(r):
        return web.json_response({"error": "x", "details": "segredo"}, status=status)
    with pytest.raises(ErroDeLink, match=trecho) as e:
        post_em(erro)
    assert "http" not in str(e.value) and "segredo" not in str(e.value)


# --- o que vai -------------------------------------------------------------------------
def test_sem_nada_mudado_nao_manda(cli, ice):  # noqa: F811
    ligar(cli)
    assert "igual" in manda(cli) and not ice["mandou"]


def test_manda_pv_e_condicao_com_o_valor_que_estava_na_ficha(cli, ice):  # noqa: F811
    ligar(cli)
    ok(cli(("jogador_editar", {"personagem": "Ana", "pv": 22}), ("jogador_condicao", {"personagem": "Ana", "condicao": "prone", "nivel": 1}),
           ("jogador_condicao", {"personagem": "Ana", "condicao": "exhaustion", "nivel": 2})))
    dito = manda(cli)
    [(url, m)] = ice["mandou"]
    assert url == ESCRITA and m.pop("note")
    assert m == {"currentHp": {"from": 38, "to": 22}, "exhaustion": {"from": 0, "to": 2}, "addConditions": ["prone"]}
    assert "38 → 22" in dito and "caído" in dito and "Aceitar" in dito and "EsCrItA" not in dito


def test_o_valor_de_antes_vem_da_ficha_de_agora_no_ice5e(cli, ice):  # noqa: F811
    ligar(cli)
    bot.links.guardar("ana", DADOS)
    ok(cli(("jogador_editar", {"personagem": "Ana", "pv": 22})))
    ice["naficha"] = ana(pv=30)
    manda(cli)
    assert ice["mandou"][0][1]["currentHp"] == {"from": 30, "to": 22}
    assert bot.arquivo.fichas["ana"].combate["hitPoints"]["current"] == 38  # só leu: a luta daqui não se perde
    ice["naficha"] = ana(pv=22)  # o jogador aceitou
    assert "igual" in manda(cli) and len(ice["mandou"]) == 1


def test_condicao_tirada_depois_de_mandada_tambem_sai_de_la(cli, ice):  # noqa: F811
    ligar(cli)
    ok(cli(("jogador_condicao", {"personagem": "Ana", "condicao": "prone", "nivel": 1})))
    manda(cli)
    ok(cli(("jogador_condicao", {"personagem": "Ana", "condicao": "prone", "nivel": 0})))
    manda(cli)
    assert ice["mandou"][1][1]["removeConditions"] == ["prone"] and "addConditions" not in ice["mandou"][1][1]
    assert "igual" in manda(cli)


def test_condicao_que_so_o_jogador_marcou_fica_como_esta(cli, ice):  # noqa: F811
    ligar(cli)
    bot.links.guardar("ana", DADOS)
    ice["naficha"] = ana(condicoes=["poisoned"])
    ok(cli(("jogador_editar", {"personagem": "Ana", "pv": 20})))
    manda(cli)
    assert "removeConditions" not in ice["mandou"][0][1]


def test_envio_que_falha_pode_ser_tentado_de_novo(cli, ice):  # noqa: F811
    ligar(cli)
    ok(cli(("jogador_editar", {"personagem": "Ana", "pv": 22})))
    ice["erro"] = ErroDeLink("O Ice5e não respondeu agora.")
    assert "não respondeu" in manda(cli)
    ice["erro"] = None
    manda(cli)
    assert len(ice["mandou"]) == 1


# --- o endereço ---------------------------------------------------------------------------
def test_sem_link_diz_o_que_falta(cli, ice):  # noqa: F811
    [(status, r)] = cli(("mandar_ice", {}))
    assert status == 400 and "link de escrita" in r["erro"]


def test_o_endereco_nunca_aparece(cli, ice):  # noqa: F811
    r = cli(("link_escrita", {"personagem": "Ana", "endereco": ESCRITA}), "/api/estado", "/api/historico")
    ok(r)
    assert "EsCrItA" not in json.dumps(r) and bot.links.escrita("ana") == ESCRITA and bot.links.de("ana") is None
    assert next(f for f in r[1][1]["fichas"] if f["nome"] == "Ana")["escrita"] is True


def test_nao_confunde_os_dois_links(cli, ice):  # noqa: F811
    bot.links.guardar("ana", DADOS)
    [(status, r)] = cli(("link_escrita", {"personagem": "Ana", "endereco": DADOS}))
    assert status == 400 and "link de dados" in r["erro"] and bot.links.escrita("ana") is None
    with pytest.raises(ErroDeFicha):
        link.limpar("https://golpe.com/x.json")


def test_so_a_condicao_mudou_entao_os_pv_nao_vao(cli, ice):  # noqa: F811
    """O jogador mexeu nos PV lá depois da última busca: a Mesa não pode mandar os de antes."""
    ligar(cli)
    bot.links.guardar("ana", DADOS)
    ice["naficha"] = ana(pv=30)
    ok(cli(("jogador_condicao", {"personagem": "Ana", "condicao": "prone", "nivel": 1})))
    manda(cli)
    assert ice["mandou"][0][1].keys() == {"addConditions", "note"}


def test_link_de_escrita_colado_no_lugar_do_de_dados(monkeypatch):
    async def ir():
        app = web.Application()
        app.router.add_post("/x.json", lambda r: web.json_response({}))
        async with TestServer(app) as s:
            await link.baixar(str(s.make_url("/x.json")))
    with pytest.raises(ErroDeLink, match="de escrita"):
        asyncio.run(ir())
