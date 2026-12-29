"""O bot no Vercel: o Discord chama um endereço nosso, e o mesmo código do bot.py responde, com um banco no lugar dos arquivos."""
import http.client
import json
import re
import secrets
import threading
import time
from http.server import ThreadingHTTPServer

import pytest
from nacl.signing import SigningKey

import bot
from icebot import nuvem
from icebot.fichas import Arquivo, ErroDeFicha, Ficha
from test_bot import dados_ficha

CHAVE = SigningKey.generate()
PUBLICA = CHAVE.verify_key.encode().hex()
MESA, MESTRE, JOGADORA, OUTRO = 777, 1, 2, 3
TOKEN = "segredo-de-teste"


class BancoFalso:
    """As mesmas regras do banco de verdade, na memória."""
    def __init__(self):
        self.arquivos, self.linhas, self.leituras, self.toques, self.trava, self.quando = {}, [], 0, {}, threading.Lock(), {}

    def mudancas(self, versoes):
        self.leituras += 1
        return [(c, v, t) for c, (v, t) in self.arquivos.items() if versoes.get(c) != v and not c.startswith("fichas/versoes/")]

    def tomar(self, chave, dono, versoes):
        with self.trava:
            de, quando = self.toques.get(chave, (dono, 0))
            meu = de == dono or time.time() - quando > nuvem.TRAVA
            if meu:
                self.toques[chave] = dono, time.time()
        return meu, self.mudancas(versoes)

    def largar(self, chave, dono):
        if self.toques.get(chave, ("",))[0] == dono:
            del self.toques[chave]

    def gravar(self, arquivos, linhas=()):
        """Tudo ou nada, como no banco de verdade."""
        atual = {c: self.arquivos.get(c, (None,))[0] for c, _, _ in arquivos}
        if any(atual[c] != v and not c.startswith("fichas/versoes/") for c, _, v in arquivos):
            return None
        self.arquivos |= {c: ((atual[c] or 0) + 1, t) for c, t, _ in arquivos}
        self.quando |= dict.fromkeys((c for c, _, _ in arquivos), time.time())
        self.linhas += linhas
        return [self.arquivos[c][0] for c, _, _ in arquivos]

    def idade(self, caminho):
        return int(time.time() - self.quando.get(caminho, time.time()))

    def ler_historico(self, quantos, usuario, ficha, tipo):
        return [e for e in reversed(self.linhas) if (usuario is None or str(e["usuario"]) == str(usuario))
                and (not ficha or e["ficha"] == ficha) and (not tipo or e["tipo"] == tipo)][:quantos]

    def importar(self, arquivos, historico):
        novos = {c: t for c, t in arquivos.items() if c not in self.arquivos}
        self.arquivos |= {c: (1, t) for c, t in novos.items()}
        if not self.linhas:
            self.linhas = list(historico)
        return len(novos)

    def tudo(self):
        return {c: t for c, (_, t) in self.arquivos.items()}, self.linhas


def texto_da(ficha):
    return json.dumps(ficha.dados, ensure_ascii=False)


@pytest.fixture
def mesa(monkeypatch, tmp_path):
    f, g = (Ficha.de_bytes(json.dumps(dados_ficha(nome) | {"exportedAt": "2026-12-20T10:00:00Z"}).encode()) for nome in ("Primeira", "Outra Pessoa"))
    n = bot.normalizar
    b = BancoFalso()
    b.importar({"config.json": json.dumps({"guild_id": str(MESA)}),
                "fichas/a.json": texto_da(f), "fichas/b.json": texto_da(g),
                "dados/vinculos.json": json.dumps({str(JOGADORA): n(f.nome), str(OUTRO): n(g.nome)})}, [])
    for nome in ("arquivo", "links", "sessoes", "sala", "combate", "historico", "endereco_do_painel", "codigo_da_sala", "codigo_vale"):
        monkeypatch.setattr(bot, nome, getattr(bot, nome))
    monkeypatch.setattr(Arquivo, "_gravar", staticmethod(Arquivo._gravar))
    m = nuvem.Mesa(b, tmp_path / "mesa", guild_id=0)
    m.enviados = []

    async def rede(rota, *_, payload=None, **__):
        m.enviados.append((rota.path, payload))
        if "/callback" in rota.path:
            return {"interaction": {"id": "9", "type": 2}}
        return {"id": "9", "channel_id": "5", "author": {"id": "8", "username": "b", "discriminator": "0", "avatar": None},
                "content": "", "timestamp": "2026-12-28T00:00:00+00:00", "edited_timestamp": None, "tts": False,
                "mention_everyone": False, "mentions": [], "mention_roles": [], "attachments": [], "embeds": [], "pinned": False, "type": 0}
    monkeypatch.setattr(nuvem.AsyncWebhookAdapter, "request", lambda self, *a, **k: rede(*a, **k))
    m.cliente.http.request = lambda rota, json=None, **_: rede(rota, payload=json)  # o que o bot manda sem ser resposta a um toque
    m.f, m.g = f, g
    yield m
    m.fechar()


def pedido(tipo, dados, quem=JOGADORA, servidor=MESA, **extra):
    return {"type": tipo, "id": str((int(time.time() * 1000 - 1420070400000) << 22) + secrets.randbelow(1 << 22)), "token": "t", "version": 1, "application_id": "8",
            "guild_id": str(servidor), "attachment_size_limit": 1, "channel": {"id": "5", "type": 0, "name": "x", "position": 0},
            "member": {"user": {"id": str(quem), "username": "p", "discriminator": "0", "avatar": None}, "roles": [],
                       "joined_at": "2026-01-01T00:00:00+00:00", "deaf": False, "mute": False, "flags": 0,
                       "permissions": str(32 if quem == MESTRE else 0)}, "data": dados, **extra}


def comando(caminho, foco="", **opcoes):
    tipos = {bool: 5, int: 4, str: 3}
    ops = [{"name": k, "type": tipos[type(v)], "value": v, **({"focused": True} if k == foco else {})} for k, v in opcoes.items()]
    *grupo, nome = caminho.split()
    if grupo:
        ops, nome = [{"name": nome, "type": 1, "options": ops}], grupo[0]
    return {"id": "1", "name": nome, "type": 1, "guild_id": str(MESA), "options": ops}


def usar(m, caminho, quem=JOGADORA, **opcoes):
    return m.atender(pedido(2, comando(caminho, **opcoes), quem))


def clicar(m, qual, tipo=2, valores=(), quem=MESTRE):
    msg = {"id": "9", "channel_id": "5", "author": {"id": "8", "username": "b", "discriminator": "0", "avatar": None}, "content": "",
           "timestamp": "2026-12-28T00:00:00+00:00", "edited_timestamp": None, "tts": False, "mention_everyone": False, "mentions": [],
           "mention_roles": [], "attachments": [], "embeds": [], "pinned": False, "type": 0}
    return m.atender(pedido(3, {"custom_id": qual, "component_type": tipo, "values": list(valores)}, quem, message=msg))


def toque_de(acao, alvo=""):
    """O nome que esse botão do /combate tem agora."""
    texto = json.dumps([bot.tela_combate.Tela(bot).montar(t).to_components() for t in ("ini", "gente", "fim")])
    return re.search(rf'"(c:{acao}:[^"]*{alvo})"', texto)[1]


def janela(m, texto, **extra):
    return m.atender(pedido(5, {"custom_id": "monstros", "components": [
        {"type": 1, "components": [{"type": 4, "custom_id": "quais", "value": texto}]}]}, MESTRE, **extra))


# --- comandos ------------------------------------------------------------------
def test_ping(mesa):
    assert mesa.atender({"type": 1}) == {"type": 1} and mesa.banco.leituras == 0


@pytest.mark.parametrize("nome", ["regra", "regras"])
def test_autofill_da_regra_nao_espera_o_banco(mesa, nome):
    mesa.cliente.guild_id_da_mesa = MESA
    r = mesa.atender(pedido(4, comando(nome, foco="busca", busca="agar")))
    assert r["type"] == 8 and [c["value"] for c in r["data"]["choices"]] == [f"#{i}" for i in bot.regras.buscar("agar", 10)]
    assert mesa.banco.leituras == 0


def test_regra_responde_so_para_quem_pediu_e_entra_no_historico(mesa):
    r = usar(mesa, "regras", busca="agarrar")
    assert r["type"] == 4 and r["data"]["flags"] == 64 and "garrar" in r["data"]["embeds"][0]["title"]
    assert mesa.banco.linhas[-1]["tipo"] == "consulta"


def test_ficha_ver_mostra_a_do_jogador(mesa):
    r = usar(mesa, "ficha ver")
    assert mesa.f.nome in r["data"]["embeds"][0]["title"] and r["data"]["flags"] == 64


def test_quem_nao_tem_ficha_recebe_explicacao(mesa):
    r = usar(mesa, "ficha ver", quem=999)
    assert r["data"]["flags"] == 64 and r["data"]["content"] and "errado" not in r["data"]["content"]


@pytest.mark.parametrize("caminho", ["ficha analisar", "inventario", "iniciativa", "morte", "ajuda", "historico"])
def test_comandos_dos_jogadores(mesa, caminho):
    r = usar(mesa, caminho)
    assert r["type"] == 4 and "Algo deu errado" not in (r["data"].get("content") or "")


def test_rolagem_fica_no_historico(mesa):
    assert usar(mesa, "rolar", dados="1d20+5")["type"] == 4
    assert mesa.banco.linhas[-1]["tipo"] == "rolagem" and mesa.banco.linhas[-1]["usuario"] == JOGADORA
    assert "1d20+5" in json.dumps(usar(mesa, "historico"), ensure_ascii=False)


def test_comando_do_mestre_e_so_dele(mesa):
    assert "Só o Mestre" in usar(mesa, "mestre fichas")["data"]["content"]
    assert mesa.f.nome in json.dumps(usar(mesa, "mestre fichas", MESTRE), ensure_ascii=False)


def test_outro_servidor_nao_ve_nada(mesa):
    r = mesa.atender(pedido(2, comando("ficha ver"), servidor=555))
    assert mesa.f.nome not in json.dumps(r or {}, ensure_ascii=False)


def test_autofill_com_a_ficha(mesa):
    r = mesa.atender(pedido(4, comando("ataque", foco="arma", arma="")))
    assert r["type"] == 8 and r["data"]["choices"]


def test_depois_do_esperar_a_resposta_vai_pela_rede(mesa, monkeypatch):
    async def baixar(url):
        return mesa.f
    monkeypatch.setattr(bot.link, "baixar", baixar)
    assert usar(mesa, "ficha link", endereco="https://sheet.ice5e.com/abcdefgh1234.json") is None  # já respondeu: 202
    assert [c.split("/")[1] for c, _ in mesa.enviados] == ["interactions", "webhooks"]
    assert mesa.enviados[0][1]["type"] == 5 and "guardado" in mesa.enviados[1][1]["content"]
    assert "abcdefgh1234" in mesa.banco.arquivos["dados/links.json"][1]
    assert "abcdefgh1234" not in json.dumps([mesa.enviados, mesa.banco.linhas], ensure_ascii=False)


# --- combate -------------------------------------------------------------------
def test_combate_inteiro(mesa):
    r = usar(mesa, "combate", MESTRE)
    assert r["data"]["flags"] == nuvem.TELA_V2 | 64 and r["data"]["components"]
    assert clicar(mesa, "c:mod::ini")["type"] == 9
    assert "Entraram" in json.dumps(janela(mesa, "3 lobos, Capanga +2"), ensure_ascii=False)
    assert len(json.loads(mesa.banco.arquivos["dados/combate.json"][1])["monstros"]) == 2
    r = clicar(mesa, toque_de("rol"))  # atualiza o painel e manda a ordem à mesa
    assert r is None and mesa.enviados[0][1]["type"] == 7 and "Capanga" in json.dumps(mesa.enviados[1][1], ensure_ascii=False)
    assert clicar(mesa, toque_de("tir"), 3, [bot.telas.codigo("Capanga")]) is None
    assert clicar(mesa, toque_de("enc"))["type"] == 7
    assert json.loads(mesa.banco.arquivos["dados/combate.json"][1])["aberto"] is False


def test_combate_continua_noutra_copia(mesa, tmp_path):
    usar(mesa, "combate", MESTRE)
    janela(mesa, "Capanga +2")
    outra = nuvem.Mesa(mesa.banco, tmp_path / "outra", guild_id=0)
    try:
        assert "Capanga" in json.dumps(usar(outra, "combate", MESTRE), ensure_ascii=False)
    finally:
        outra.fechar()


def test_escolher_jogadores(mesa):
    usar(mesa, "combate", MESTRE)
    chave = bot.normalizar(mesa.f.nome)
    assert clicar(mesa, toque_de("jog"), 3, [bot.telas.codigo(chave)])["type"] == 7
    assert json.loads(mesa.banco.arquivos["dados/combate.json"][1])["jogadores"] == [chave]


def test_painel_do_combate_e_so_do_mestre(mesa):
    usar(mesa, "combate", MESTRE)
    antes = mesa.banco.arquivos["dados/combate.json"]
    r = clicar(mesa, toque_de("enc"), quem=JOGADORA)
    assert "Só o Mestre" in r["data"]["content"] and mesa.banco.arquivos["dados/combate.json"] == antes


def test_botao_que_nao_existe_mais(mesa):
    assert "antigo" in clicar(mesa, "sumiu", 3, ["x"])["data"]["content"]


# --- banco ---------------------------------------------------------------------
def test_vinculo_vai_para_o_banco_e_volta(mesa):
    usar(mesa, "ajuda")
    bot.arquivo.vincular(55, mesa.f.nome)
    assert "55" in mesa.banco.arquivos["dados/vinculos.json"][1]
    assert not any(c.endswith(".bak") for c in mesa.banco.arquivos)
    assert usar(mesa, "ficha ver", 55)["data"]["embeds"]


def test_mudanca_feita_por_outra_copia_aparece(mesa):
    usar(mesa, "ficha ver")
    v, t = mesa.banco.arquivos["dados/vinculos.json"]
    mesa.banco.arquivos["dados/vinculos.json"] = (v + 1, json.dumps({"66": bot.normalizar(mesa.f.nome)}))
    assert usar(mesa, "ficha ver", 66)["data"]["embeds"]


def test_duas_mudancas_ao_mesmo_tempo_nao_se_apagam(mesa):
    usar(mesa, "ajuda")
    v, t = mesa.banco.arquivos["dados/vinculos.json"]
    novo = json.dumps(json.loads(t) | {"66": "x"})
    mesa.banco.arquivos["dados/vinculos.json"] = (v + 1, novo)
    with pytest.raises(ErroDeFicha, match="mesmo instante"):
        bot.arquivo.vincular(55, mesa.f.nome)
    assert mesa.banco.arquivos["dados/vinculos.json"][1] == novo
    usar(mesa, "ajuda")  # o pedido seguinte já parte do que está no banco
    assert "66" in bot.arquivo.vinculos and "55" not in bot.arquivo.vinculos


def test_banco_fora_do_ar_avisa(mesa, monkeypatch):
    monkeypatch.setattr(mesa.banco, "mudancas", lambda v: (_ for _ in ()).throw(OSError("senha-do-banco")))
    r = usar(mesa, "ficha ver")
    assert r["data"]["flags"] == 64 and "senha" not in json.dumps(r)


def test_ficha_nova_guarda_a_versao(mesa):
    usar(mesa, "ajuda")
    bot.arquivo.salvar(mesa.f)
    assert any(c.startswith("fichas/versoes/") for c in mesa.banco.arquivos)


# --- porta de entrada ----------------------------------------------------------
@pytest.fixture
def servidor(monkeypatch, mesa):
    from api.index import handler
    monkeypatch.setenv("DISCORD_PUBLIC_KEY", PUBLICA)
    monkeypatch.setenv("DISCORD_TOKEN", TOKEN)
    monkeypatch.setattr(nuvem, "_mesa", mesa)
    s = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=s.serve_forever, daemon=True).start()

    def chamar(metodo, caminho, corpo=None, **cab):
        c = http.client.HTTPConnection("127.0.0.1", s.server_port, timeout=10)
        c.request(metodo, caminho, corpo, cab)
        r = c.getresponse()
        return r.status, json.loads(r.read() or b"{}"), r.headers
    yield chamar
    s.shutdown()
    s.server_close()


def assinado(corpo: bytes, quando="1700000000", chave=CHAVE):
    return {"X-Signature-Ed25519": chave.sign(quando.encode() + corpo).signature.hex(), "X-Signature-Timestamp": quando}


def test_assinatura():
    corpo = b'{"type":1}'
    cab = assinado(corpo)
    s, q = cab["X-Signature-Ed25519"], cab["X-Signature-Timestamp"]
    assert nuvem.confere(PUBLICA, s, q, corpo)
    assert not nuvem.confere(PUBLICA, s, q, corpo + b" ")
    assert not nuvem.confere(PUBLICA, s, "1700000001", corpo)
    for ruim in ("", "zz", "00" * 64):
        assert not nuvem.confere(PUBLICA, ruim, q, corpo)
    assert not nuvem.confere("", s, q, corpo)


def test_http_discord(servidor):
    corpo = json.dumps({"type": 1}).encode()
    codigo, r, cab = servidor("POST", "/api", corpo, **assinado(corpo))
    assert (codigo, r) == (200, {"type": 1}) and cab["Content-Type"].startswith("application/json")
    assert servidor("POST", "/api", corpo)[0] == 401
    assert servidor("POST", "/api", corpo, **assinado(corpo, chave=SigningKey.generate()))[0] == 401
    assert servidor("POST", "/api", b"nada", **assinado(b"nada"))[0] == 400


def test_http_corpo_enorme(servidor):
    assert servidor("POST", "/api", b"", **{"Content-Length": "99999999"})[0] == 413


def test_http_pagina_nao_mexe_no_historico(servidor, mesa):
    codigo, r, _ = servidor("GET", "/api?busca=agarrar")
    assert codigo == 200 and r["achados"][0]["nome"] and "acordou_agora" in r
    codigo, regra, _ = servidor("GET", f"/api?regra={r['achados'][0]['id']}")
    assert codigo == 200 and regra["texto"] and not mesa.banco.linhas
    for ruim in ("-1", "999999", "abc", "%C2%B2"):
        assert servidor("GET", f"/api?regra={ruim}")[0] == 404


def test_copia_so_com_a_chave_do_mestre(servidor, mesa):
    corpo = json.dumps({"arquivos": {"dados/links.json": "{}"}, "historico": []}).encode()
    for cab in ({}, nuvem.chave_da_copia("outro", corpo), nuvem.chave_da_copia(TOKEN, corpo + b" "),
                nuvem.chave_da_copia(TOKEN, corpo, quando=int(time.time()) - 900)):
        assert servidor("POST", "/api?copia", corpo, **cab)[0] == 401
    assert "dados/links.json" not in mesa.banco.arquivos
    codigo, r, _ = servidor("POST", "/api?copia", corpo, **nuvem.chave_da_copia(TOKEN, corpo))
    assert codigo == 200 and r["novos"] == 1 and r["arquivos"]["dados/links.json"] == "{}"


def test_copia_nunca_passa_por_cima(servidor, mesa):
    antes = mesa.banco.arquivos["dados/vinculos.json"]
    corpo = json.dumps({"arquivos": {"dados/vinculos.json": "{}"}, "historico": []}).encode()
    assert servidor("POST", "/api?copia", corpo, **nuvem.chave_da_copia(TOKEN, corpo))[1]["novos"] == 0
    assert mesa.banco.arquivos["dados/vinculos.json"] == antes


def test_copia_so_aceita_caminhos_da_mesa(servidor, mesa):
    for ruim in ("../fora.json", "/etc/x", "fichas/../../x.json", "dados/x.txt", "C:/x.json"):
        corpo = json.dumps({"arquivos": {ruim: "{}"}, "historico": []}).encode()
        assert servidor("POST", "/api?copia", corpo, **nuvem.chave_da_copia(TOKEN, corpo))[0] == 400


def test_monstros_da_mesa_chegam_pela_copia(servidor, mesa):
    kettle = {"nome": "Chaleira Assombrada", "en": "Haunted Kettle", "nd": "1/4", "tipo": "constructo", "texto": "DES 17 (+3)"}
    corpo = json.dumps({"arquivos": {"dados/monstros_da_mesa.json": json.dumps({"monstros": [kettle]})}, "historico": []}).encode()
    assert servidor("POST", "/api?copia", corpo, **nuvem.chave_da_copia(TOKEN, corpo))[0] == 200
    mesa._rodar(mesa.sincronizar())
    assert bot.monstros.buscar("chaleira")[0]["en"] == "Haunted Kettle"


def test_sem_token_ninguem_copia(servidor, monkeypatch):
    monkeypatch.setenv("DISCORD_TOKEN", "")
    assert servidor("POST", "/api?copia", b"{}", **nuvem.chave_da_copia("", b"{}"))[0] == 401


def test_o_que_o_pc_manda(tmp_path):
    from ferramentas.copiar_mesa import juntar
    (tmp_path / "fichas/versoes/a").mkdir(parents=True)
    (tmp_path / "dados").mkdir()
    for c in ("fichas/a.json", "fichas/versoes/a/1.json", "dados/links.json", "dados/monstros_da_mesa.json", "dados/sessoes.json", "dados/links.bak", "dados/regras.json"):
        (tmp_path / c).write_text("{}", "utf-8")
    (tmp_path / "dados/historico.jsonl").write_text('{"tipo":"rolagem"}\nestragada\n', "utf-8")
    r = juntar(tmp_path, "777")
    assert set(r["arquivos"]) == {"fichas/a.json", "fichas/versoes/a/1.json", "dados/links.json", "dados/monstros_da_mesa.json", "dados/sessoes.json", "config.json"}
    assert r["historico"] == [{"tipo": "rolagem"}]


# --- banco dormindo ------------------------------------------------------------
@pytest.fixture
def lento(mesa, monkeypatch):
    """O banco leva um tempo para acordar, mais do que dá para esperar calado."""
    ler = mesa.banco.mudancas

    def devagar(versoes):
        time.sleep(0.3)
        return ler(versoes)
    monkeypatch.setattr(mesa.banco, "mudancas", devagar)
    monkeypatch.setattr(nuvem, "PACIENCIA", 0.05)
    return mesa


def passos(m):
    return [c.split("/")[-1] for c, _ in m.enviados]


def test_banco_lento_avisa_o_discord_e_responde_depois(lento):
    assert usar(lento, "ficha ver") is None
    assert passos(lento) == ["callback", "@original"]
    assert lento.enviados[0][1] == {"type": 5, "data": {"flags": 64}}
    assert lento.f.nome in lento.enviados[1][1]["embeds"][0]["title"]


def test_banco_lento_nao_esconde_a_rolagem_da_mesa(lento):
    usar(lento, "rolar", dados="1d20")
    assert passos(lento) == ["callback", "@original", "{webhook_token}"]  # tira o "pensando", que é só de quem pediu, e publica
    assert lento.enviados[1][1] is None and "1d20" in lento.enviados[2][1]["embeds"][0]["title"]
    assert not lento.enviados[2][1].get("flags")


def test_banco_lento_no_painel_do_combate(lento, monkeypatch):
    monkeypatch.setattr(nuvem, "PACIENCIA", 9)
    usar(lento, "combate", MESTRE)
    monkeypatch.setattr(nuvem, "PACIENCIA", 0.05)
    lento.enviados.clear()
    clicar(lento, toque_de("enc"))
    assert lento.enviados[0][1]["type"] == 6 and passos(lento) == ["callback", "@original"]
    lento.enviados.clear()
    leituras = lento.banco.leituras
    assert clicar(lento, "c:mod::ini")["type"] == 9 and lento.banco.leituras == leituras  # a janela abre antes do banco: não abriria depois da espera
    assert clicar(lento, "c:mod::ini", quem=JOGADORA) is None or "Só o Mestre" in json.dumps(lento.enviados[-1], ensure_ascii=False)


def test_banco_lento_com_comando_que_ja_espera(lento, monkeypatch):
    async def baixar(url):
        return lento.f
    monkeypatch.setattr(bot.link, "baixar", baixar)
    usar(lento, "ficha link", endereco="https://sheet.ice5e.com/abcdefgh1234.json")
    assert [p["type"] for _, p in lento.enviados if p and "type" in p] == [5]  # avisa uma vez só
    assert "guardado" in lento.enviados[-1][1]["content"]


def test_banco_fora_do_ar_depois_do_aviso(lento, monkeypatch):
    def cai(_):
        time.sleep(0.3)
        raise OSError("senha-do-banco")
    monkeypatch.setattr(lento.banco, "mudancas", cai)
    assert usar(lento, "ficha ver") is None
    assert passos(lento)[-1] == "@original" and "Não consegui abrir" in lento.enviados[-1][1]["content"]
