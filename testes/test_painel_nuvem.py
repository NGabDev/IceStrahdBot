"""A Mesa do Mestre no Vercel: só entra quem recebeu o link do bot, e os botões usam os mesmos comandos."""
import json
import time
from types import SimpleNamespace

import pytest

import bot
from icebot import nuvem
from test_nuvem import CHAVE, JOGADORA, MESA, MESTRE, TOKEN, assinado, mesa, pedido, comando, servidor, usar  # noqa: F401

SITE = {"Host": "ice.test", "Origin": "https://ice.test", "X-Painel": "1"}


@pytest.fixture
def web(servidor, mesa, monkeypatch):  # noqa: F811
    """O Discord por REST, de mentira: um canal aberto, um fechado e as pessoas da mesa."""
    mesa.rest = []
    gente = [{"user": {"id": str(i), "username": n, "discriminator": "0", "avatar": None}, "roles": [], "joined_at": None,
              "deaf": False, "mute": False, "flags": 0} for i, n in ((JOGADORA, "Pessoa Dois"), (3, "Pessoa Três"))]
    eu = {"id": "8", "username": "b", "discriminator": "0", "avatar": None, "bot": True}

    async def pedir(rota, **k):
        mesa.rest.append((rota.method, rota.path, k))
        c = rota.path
        if c == "/users/@me":
            return eu
        if c.endswith("/channels"):
            return [{"id": "77", "name": "mesa", "type": 0, "position": 0, "permission_overwrites": []},
                    {"id": "78", "name": "fechado", "type": 0, "position": 1,
                     "permission_overwrites": [{"id": str(MESA), "type": 0, "allow": "0", "deny": "2048"}]}]
        if c.endswith("/members/search"):
            return gente + [{**gente[0], "user": eu}]
        if "/members/" in c:
            quem = rota.url.rsplit("/", 1)[1]
            return next((g for g in gente if g["user"]["id"] == quem), {**gente[0], "user": eu})
        if c.endswith("/messages"):
            return {"id": "9", "channel_id": "77", "author": eu, "content": "", "timestamp": "2026-12-28T00:00:00+00:00",
                    "edited_timestamp": None, "tts": False, "mention_everyone": False, "mentions": [], "mention_roles": [],
                    "attachments": [], "embeds": [], "pinned": False, "type": 0}
        return {"id": str(MESA), "name": "x", "owner_id": "1", "roles": [
            {"id": str(MESA), "name": "@everyone", "permissions": "19456", "position": 0, "color": 0, "hoist": False, "managed": False,
             "mentionable": False}], "emojis": [], "features": []}
    monkeypatch.setattr(mesa.cliente.http, "request", pedir)
    mesa.cliente.guild_id_da_mesa = MESA
    biscoito = {}

    def ir(rota, campos=None, comando_=None, **cab):
        corpo = json.dumps({"comando": comando_, "campos": campos or {}} | cab.pop("mais", {})).encode() if comando_ else None
        codigo, r, _ = servidor("POST" if comando_ else "GET", f"/api?rota={rota}", corpo, **{**SITE, **biscoito, **cab})
        return codigo, r
    ir.biscoito, ir.servidor = biscoito, servidor
    return ir


def entrar(web):
    corpo = json.dumps({"chave": nuvem.assinar("entrada", 300)}).encode()
    codigo, _, cab = web.servidor("POST", "/api?entrar", corpo, **SITE)
    assert codigo == 200
    web.biscoito["Cookie"] = cab["Set-Cookie"].split(";")[0]
    return cab["Set-Cookie"]


# --- entrada -------------------------------------------------------------------
def test_sem_entrar_nada_aparece(web, mesa):  # noqa: F811
    for rota in ("sessoes", "estado", "geral", "monstros", "monstro_guardado&nome=Lobo", "ficha&nome=Primeira", "historico", "monstro&nome=x", "sugestoes&tipo=regra&q=a", "owlbear"):
        codigo, r = web(rota)
        assert codigo == 401 and "Primeira" not in json.dumps(r)
    assert web("comando", comando_="combate_montar")[0] == 401
    assert json.loads(mesa.banco.arquivos.get("dados/combate.json", (0, '{"aberto":false}'))[1])["aberto"] is False


def test_entrada_e_sessao(web):
    biscoito = entrar(web)
    for parte in ("HttpOnly", "Secure", "SameSite=Strict", "Path=/"):
        assert parte in biscoito
    codigo, r = web("estado")
    assert codigo == 200 and {f["nome"] for f in r["fichas"]} == {"Primeira", "Outra Pessoa"}


def test_chaves_que_nao_valem(web, monkeypatch):
    certa = nuvem.assinar("entrada", 300)
    vencida, sessao = nuvem.assinar("entrada", -1), nuvem.assinar("sessao", 300)
    ate, mac = certa.split(".")
    ruins = [vencida, sessao, "", "x", f"{int(ate) + 9999}.{mac}", f"{ate}.", f"²{ate}.{mac}", None, 5]
    for ruim in ruins:
        assert web.servidor("POST", "/api?entrar", json.dumps({"chave": ruim}).encode(), **SITE)[0] == 401
    web.biscoito["Cookie"] = f"mesa={certa}"  # a chave do link não serve de sessão
    assert web("estado")[0] == 401
    monkeypatch.setenv("DISCORD_TOKEN", "")
    assert not nuvem.vale("sessao", sessao)


def test_trocar_o_token_do_bot_encerra_as_sessoes(web, monkeypatch):
    entrar(web)
    monkeypatch.setenv("DISCORD_TOKEN", "outro")
    assert web("estado")[0] == 401


def test_outro_site_nao_manda_comandos(web):
    entrar(web)
    for cab in ({"Origin": "https://ruim.test"}, {"Origin": "null"}, {"X-Painel": "0"}):
        assert web("comando", comando_="combate_montar", **cab)[0] == 403
    assert not bot.combate.aberto


def test_sair(web):
    entrar(web)
    codigo, _, cab = web.servidor("POST", "/api?sair", b"{}", **SITE)
    assert codigo == 200 and "Max-Age=0" in cab["Set-Cookie"]


def test_link_sai_so_para_o_mestre(mesa, monkeypatch):  # noqa: F811
    monkeypatch.setenv("DISCORD_TOKEN", TOKEN)
    assert "chave=" not in json.dumps(usar(mesa, "mestre painel", JOGADORA))
    r = usar(mesa, "mestre painel", MESTRE)
    assert r["data"]["flags"] == 64
    chave = r["data"]["content"].split("/mesa.html#chave=")[1].split(">")[0].split(")")[0]
    assert nuvem.vale("entrada", chave) and int(chave.split(".")[0]) - time.time() < 301
    assert chave not in json.dumps(mesa.banco.linhas)


# --- uso -----------------------------------------------------------------------
def test_estado_traz_canais_e_nomes(web):
    entrar(web)
    _, r = web("estado")
    assert r["ligado"] and [c["nome"] for c in r["canais"]] == ["mesa"]
    assert {f["jogador"] for f in r["fichas"]} == {"Pessoa Dois", "Pessoa Três"}


def test_rolagem_vai_para_o_canal(web, mesa):  # noqa: F811
    entrar(web)
    codigo, r = web("comando", {"dados": "1d6"}, "rolar", mais={"canal": "77"})
    assert codigo == 200 and r["enviado"] and mesa.rest[-1][1].endswith("/messages")
    assert mesa.banco.linhas[-1]["titulo"] == "🎲 1d6"
    assert web("comando", {"dados": "1d6"}, "rolar", mais={"canal": "78"})[0] == 400


def test_combate_pelo_painel_aparece_no_discord(web, mesa):  # noqa: F811
    entrar(web)
    assert web("comando", comando_="combate_montar")[0] == 200
    assert web("comando", {"quais": "Capanga +2"}, "monstro_adicionar")[0] == 200
    assert "Capanga" in json.dumps(usar(mesa, "combate", MESTRE), ensure_ascii=False)
    assert web("monstro&nome=Capanga")[1]["nome"] == "Capanga"


def test_vincular_pelo_nome(web, mesa):  # noqa: F811
    entrar(web)
    pessoas = web("sugestoes&tipo=pessoa&q=pes")[1]
    assert {p["nome"] for p in pessoas} == {"Pessoa Dois", "Pessoa Três"}
    assert web("comando", {"personagem": "Outra Pessoa", "jogador": str(JOGADORA)}, "vincular")[0] == 200
    assert json.loads(mesa.banco.arquivos["dados/vinculos.json"][1])[str(JOGADORA)] == "outra pessoa"


def test_discord_fora_do_ar_nao_fecha_a_mesa(web, mesa, monkeypatch):  # noqa: F811
    async def falha(*_, **__):
        raise OSError
    monkeypatch.setattr(mesa.cliente.http, "request", falha)
    entrar(web)
    codigo, r = web("estado")
    assert codigo == 200 and not r["ligado"] and r["canais"] == [] and len(r["fichas"]) == 2


def test_rota_que_nao_existe(web):
    entrar(web)
    for ruim in ("", "../.env", "painel.js", "estado/../ficha"):
        assert web(ruim)[0] == 404


def test_banco_fora_do_ar(web, mesa, monkeypatch):  # noqa: F811
    entrar(web)
    monkeypatch.setattr(mesa.banco, "mudancas", lambda v: (_ for _ in ()).throw(OSError("senha")))
    codigo, r = web("estado")
    assert codigo == 503 and "senha" not in json.dumps(r)


def test_no_pc_o_comando_mostra_o_endereco_local():
    assert "127.0.0.1" in bot.endereco_do_painel()


def test_todo_comando_tem_lugar_na_tela_em_react():
    from icebot import painel
    telas = "\n".join(a.read_text("utf-8") for a in (bot.RAIZ / "web/src/mesa").glob("*.jsx"))
    assert [c for c in painel.COMANDOS if f'"{c}"' not in telas] == []
    assert "dangerouslySetInnerHTML" not in telas and "localStorage.setItem(\"chave" not in telas


def test_tela_esquecida_aberta_para_de_consultar():
    """Consulta sem parar manteria o banco grátis acordado o mês inteiro."""
    app = (bot.RAIZ / "web/src/mesa/App.jsx").read_text("utf-8")
    assert "document.hidden || Date.now() - mexeu > DESCANSO" in app
