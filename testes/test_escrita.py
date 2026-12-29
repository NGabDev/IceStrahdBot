"""Link de escrita do Ice5e: o painel sugere PV e condições, e o jogador aceita na ficha dele. Usa um site de mentira, nunca o Ice5e."""
import asyncio
import copy
import json
from types import SimpleNamespace

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

import bot
from icebot import link
from icebot.fichas import ErroDeFicha, Ficha, NaoGravou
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
        return Ficha(copy.deepcopy(visto["naficha"]))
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
    assert "Nada novo" in manda(cli) and not ice["mandou"]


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
    assert "Nada novo" in manda(cli) and len(ice["mandou"]) == 1


def test_condicao_tirada_depois_de_mandada_tambem_sai_de_la(cli, ice):  # noqa: F811
    ligar(cli)
    ok(cli(("jogador_condicao", {"personagem": "Ana", "condicao": "prone", "nivel": 1})))
    manda(cli)
    ok(cli(("jogador_condicao", {"personagem": "Ana", "condicao": "prone", "nivel": 0})))
    manda(cli)
    assert ice["mandou"][1][1]["removeConditions"] == ["prone"] and "addConditions" not in ice["mandou"][1][1]
    assert "Nada novo" in manda(cli)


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


# --- 5ª passagem do QA ---------------------------------------------------------------------
def condicao(cli, qual, nivel):  # noqa: F811
    ok(cli(("jogador_condicao", {"personagem": "Ana", "condicao": qual, "nivel": nivel})))


def test_quem_ficou_fora_da_luta_nova_nao_perde_nada_la(cli, ice):  # noqa: F811
    ligar(cli)
    condicao(cli, "poisoned", 1)
    condicao(cli, "exhaustion", 2)
    manda(cli)
    ok(cli(("combate_encerrar", {})))
    bot.abrir_combate([])
    assert "fora" in manda(cli) and len(ice["mandou"]) == 1


def test_area_so_com_condicao_nao_manda_pv(cli, ice):  # noqa: F811
    ligar(cli)
    bot.links.guardar("ana", DADOS)
    ice["naficha"] = ana(pv=30)
    ok(cli(("dano_area", {"alvos": [{"quem": "j:ana", "n": 0, "passou": False}], "partes": [], "origem": "magia", "condicao": "prone"})))
    manda(cli)
    assert ice["mandou"][0][1].keys() == {"addConditions", "note"}


def test_pv_ja_mandado_nao_vai_de_novo_por_cima_do_jogador(cli, ice):  # noqa: F811
    ligar(cli)
    bot.links.guardar("ana", DADOS)
    ok(cli(("jogador_editar", {"personagem": "Ana", "pv": 22})))
    ice["naficha"] = ana()
    manda(cli)
    ice["naficha"] = ana(pv=35)  # aceitou, e depois bebeu uma poção
    condicao(cli, "prone", 1)
    manda(cli)
    assert ice["mandou"][1][1].keys() == {"addConditions", "note"}


def test_condicao_aceita_e_a_ficha_atualizada_na_luta_ainda_da_para_tirar(cli, ice):  # noqa: F811
    ligar(cli)
    condicao(cli, "prone", 1)
    condicao(cli, "exhaustion", 2)
    manda(cli)
    bot.links.guardar("ana", DADOS)
    d = ana(condicoes=["prone"])
    d["character"]["combat"]["exhaustion"] = 2
    ice["naficha"] = d | {"exportedAt": "2030-01-01T00:00:00.000Z"}
    assert Ficha(ice["naficha"]).exaustao == 2
    ok(cli(("atualizar_todas", {})))
    assert bot.arquivo.fichas["ana"].exaustao == 2
    assert "Nada novo" in manda(cli)  # ainda vale aqui e lá
    condicao(cli, "prone", 0)
    condicao(cli, "exhaustion", 0)
    manda(cli)
    m = ice["mandou"][1][1]
    assert m["removeConditions"] == ["prone"] and m["exhaustion"] == {"from": 2, "to": 0}


def test_sem_link_de_dados_repetir_nao_manda_de_novo(cli, ice):  # noqa: F811
    ligar(cli)
    ok(cli(("jogador_editar", {"personagem": "Ana", "pv": 22})))
    manda(cli)
    assert "Nada novo" in manda(cli) and len(ice["mandou"]) == 1


def test_grava_antes_de_mandar(cli, ice, monkeypatch):  # noqa: F811
    """Se não deu para gravar, nada pode sair: senão a tela diz que nada mudou e o cartão já está lá."""
    ligar(cli)
    ok(cli(("jogador_editar", {"personagem": "Ana", "pv": 22})))

    async def cai():
        raise NaoGravou
    monkeypatch.setattr("icebot.lote.confirmar", cai)
    [(status, _)] = cli(("mandar_ice", {}))
    assert status == 400 and not ice["mandou"]


def test_o_link_de_uma_ficha_nao_serve_em_outra(cli, ice):  # noqa: F811
    bot.links.guardar("escrita|bia", ESCRITA)
    bot.arquivo.fichas["bia"] = Ficha(dados_ficha("Bia"))
    [(status, r)] = cli(("link_escrita", {"personagem": "Ana", "endereco": ESCRITA}))
    assert status == 400 and "outra ficha" in r["erro"] and "Bia" not in r["erro"]


def test_o_canal_so_ouve_depois_de_gravar(monkeypatch):
    ouviu = []

    async def cai():
        raise NaoGravou

    async def send(*a, **k):
        ouviu.append(a)
    monkeypatch.setattr("icebot.lote.confirmar", cai)
    with pytest.raises(NaoGravou):
        asyncio.run(bot.painel_web.Pedido(SimpleNamespace(send=send)).publicar("3 lobos atacam"))
    assert not ouviu


# --- dano -----------------------------------------------------------------------------------
def dano(cli, n):  # noqa: F811
    ok(cli(("jogador_dano", {"personagem": "Ana", "partes": [{"quanto": str(n), "tipo": "fogo"}]})))
    return bot.combate.feridos["ana"]


def test_estavel_que_leva_dano_volta_a_testar(cli, ice):  # noqa: F811
    """PDF 198 e 199."""
    ligar(cli)
    ok(cli(("jogador_editar", {"personagem": "Ana", "pv": 0, "morte": [3, 1]})))
    assert dano(cli, 5)["morte"] == [0, 1]


def test_quem_se_curou_nao_cai_com_as_marcas_velhas(cli, ice):  # noqa: F811
    ligar(cli)
    ok(cli(("jogador_editar", {"personagem": "Ana", "pv": 0, "morte": [2, 2]})))
    bot.combate.feridos["ana"]["pv"] = 20  # a cura veio da ficha, e não da Mesa
    assert dano(cli, 25).get("morte", [0, 0]) == [0, 0]


@pytest.mark.parametrize("onde", ["ficha", "mesa"])
def test_petrificado_sofre_metade_na_area(cli, ice, onde):  # noqa: F811
    ligar(cli)
    if onde == "ficha":
        bot.arquivo.fichas["ana"] = Ficha(ana(condicoes=["petrified"]))
    else:
        condicao(cli, "petrified", 1)
    ok(cli(("dano_area", {"alvos": [{"quem": "j:ana", "n": 0, "passou": False}], "partes": [{"quanto": 10, "tipo": "fogo"}], "origem": "magia"})))
    assert bot.combate.feridos["ana"]["pv"] == 33


def test_ficha_trocada_na_luta_por_qualquer_caminho_lembra_o_que_foi(cli, ice):  # noqa: F811
    ligar(cli)
    ok(cli(("jogador_editar", {"personagem": "Ana", "pv": 22})))
    manda(cli)
    assert bot.trocar_ficha(Ficha(ana(pv=30) | {"exportedAt": "2030-01-01T00:00:00.000Z"}))
    assert "Nada novo" in manda(cli)


# --- 6ª passagem do QA ---------------------------------------------------------------------
class Jogador:
    """Quem aceita os cartões no Ice5e de mentira e depois toca em Atualizar."""
    def __init__(self, cli, ice):  # noqa: F811
        self.cli, self.ice, self.n = cli, ice, 0
        ligar(cli)
        bot.links.guardar("ana", DADOS)
        ice["naficha"] = ana()

    def manda(self):
        antes = len(self.ice["mandou"])
        manda(self.cli)
        return self.ice["mandou"][-1][1] if len(self.ice["mandou"]) > antes else None

    def aceita(self, m):
        c = self.ice["naficha"]["character"]
        if "exhaustion" in m:
            c["combat"]["exhaustion"] = m["exhaustion"]["to"]
        if "currentHp" in m:
            c["combat"]["hitPoints"]["current"] = m["currentHp"]["to"]
        c["activeConditions"] = sorted((set(c["activeConditions"]) | set(m.get("addConditions", []))) - set(m.get("removeConditions", [])))

    def atualiza(self):
        self.n += 1
        self.ice["naficha"]["exportedAt"] = f"2030-01-01T00:00:{self.n:02}.000Z"
        ok(self.cli(("atualizar_todas", {})))

    def tudo(self):
        m = self.manda()
        self.aceita(m)
        self.atualiza()
        return m


def test_exaustao_tirada_nao_volta_no_envio_seguinte(cli, ice):  # noqa: F811
    j = Jogador(cli, ice)
    condicao(cli, "exhaustion", 2)
    j.tudo()
    condicao(cli, "exhaustion", 0)
    m = j.manda()
    assert m["exhaustion"] == {"from": 2, "to": 0} and j.manda() is None
    j.aceita(m)
    assert j.manda() is None


def test_exaustao_em_dois_passos_volta_ao_zero(cli, ice):  # noqa: F811
    j = Jogador(cli, ice)
    condicao(cli, "exhaustion", 1)
    j.tudo()
    condicao(cli, "exhaustion", 2)
    j.aceita(j.manda())
    condicao(cli, "exhaustion", 0)
    assert j.manda()["exhaustion"] == {"from": 2, "to": 0}


def test_condicao_tirada_e_posta_de_novo_vai(cli, ice):  # noqa: F811
    j = Jogador(cli, ice)
    condicao(cli, "poisoned", 1)
    j.tudo()
    condicao(cli, "poisoned", 0)
    j.aceita(j.manda())
    condicao(cli, "poisoned", 1)
    assert j.manda()["addConditions"] == ["poisoned"]


def test_condicao_do_jogador_nunca_sai(cli, ice):  # noqa: F811
    j = Jogador(cli, ice)
    ice["naficha"]["character"]["activeConditions"] = ["prone"]
    j.atualiza()
    condicao(cli, "poisoned", 1)
    j.tudo()
    condicao(cli, "prone", 1)
    condicao(cli, "prone", 0)
    assert j.manda() is None


def test_ficha_nova_de_quem_esta_fora_da_luta_vale(cli, ice):  # noqa: F811
    j = Jogador(cli, ice)
    ok(cli(("jogador_editar", {"personagem": "Ana", "pv": 22})))
    j.manda()
    ok(cli(("combate_encerrar", {})))
    bot.abrir_combate([])
    ice["naficha"] = ana(pv=35)
    j.atualiza()
    ok(cli(("combate_jogadores", {"quais": ["ana"]})))
    assert bot.painel_web.pv_de(bot, bot.arquivo.fichas["ana"])[0] == 35 and j.manda() is None


def test_sem_link_de_dados_o_valor_de_antes_e_o_ultimo_mandado(cli, ice):  # noqa: F811
    ligar(cli)
    ok(cli(("jogador_editar", {"personagem": "Ana", "pv": 22})))
    manda(cli)
    ok(cli(("jogador_editar", {"personagem": "Ana", "pv": 10})))
    manda(cli)
    assert ice["mandou"][1][1]["currentHp"] == {"from": 22, "to": 10}


def test_cair_de_novo_pela_mao_do_mestre_zera_as_marcas(cli, ice):  # noqa: F811
    ligar(cli)
    ok(cli(("jogador_editar", {"personagem": "Ana", "pv": 0, "morte": [2, 2]})))
    bot.combate.feridos["ana"]["pv"] = 20
    ok(cli(("jogador_editar", {"personagem": "Ana", "pv": 0})))
    assert bot.combate.feridos["ana"].get("morte", [0, 0]) == [0, 0]


def test_desfazer_nao_traz_de_volta_a_ficha_antiga(cli, ice):  # noqa: F811
    """Saiu da luta, atualizou a ficha e voltou: os passos de antes, e os prazos, eram da ficha velha."""
    j = Jogador(cli, ice)
    ok(cli(("combate_jogadores", {"quais": ["ana", "bia"]}), ("jogador_editar", {"personagem": "Ana", "pv": 22})))
    ok(cli(("jogador_condicao", {"personagem": "Ana", "condicao": "prone", "nivel": 1, "rodadas": 3})))
    ok(cli(("dano_area", {"alvos": [{"quem": "j:ana", "n": 0, "passou": False}], "partes": [{"quanto": 1, "tipo": "fogo"}], "origem": "magia"})))
    ok(cli(("combate_jogadores", {"quais": []})))
    ice["naficha"] = ana(pv=30)
    j.atualiza()
    ok(cli(("combate_jogadores", {"quais": ["ana"]})))
    while cli(("combate_desfazer", {}))[0][0] == 200:
        assert "ana" not in bot.combate.feridos
    assert not any("j:ana" in k for k in bot.combate.prazos)
