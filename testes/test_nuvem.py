"""O /regras no Vercel: o Discord chama um endereço nosso, e o mesmo comando do bot responde."""
import http.client
import json
import threading
import time
from http.server import ThreadingHTTPServer

import pytest
from nacl.signing import SigningKey

import bot
from icebot import nuvem

CHAVE = SigningKey.generate()
PUBLICA = CHAVE.verify_key.encode().hex()


def agora_id(atraso_ms=0):
    return str(int(time.time() * 1000 - 1420070400000 - atraso_ms) << 22)


def pedido(tipo, nome="regras", busca="agarrar", **extra):
    return {"type": tipo, "id": agora_id(), "data": {"name": nome, "options": [
        {"name": "busca", "type": 3, "value": busca, "focused": tipo == 4},
        *({"name": k, "type": 5, "value": v} for k, v in extra.items())]}}


@pytest.fixture
def servidor(monkeypatch):
    from api.index import handler
    monkeypatch.setenv("DISCORD_PUBLIC_KEY", PUBLICA)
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


def test_ping():
    assert nuvem.atender({"type": 1}) == {"type": 1}


@pytest.mark.parametrize("nome", ["regra", "regras"])
def test_autofill_traz_o_mesmo_que_o_bot(nome):
    r = nuvem.atender(pedido(4, nome, "agar"))
    assert r["type"] == 8
    assert [c["value"] for c in r["data"]["choices"]] == [f"#{i}" for i in bot.regras.buscar("agar", 10)]
    assert all(0 < len(c["name"]) <= 100 for c in r["data"]["choices"])


def test_autofill_vazio_traz_os_assuntos_comuns():
    assert len(nuvem.atender(pedido(4, busca=""))["data"]["choices"]) >= 5


def test_comando_responde_so_para_quem_pediu():
    r = nuvem.atender(pedido(2, busca="agarrar"))
    assert r["type"] == 4 and r["data"]["flags"] == 64
    assert "garrar" in r["data"]["embeds"][0]["title"]


def test_comando_publico():
    assert not nuvem.atender(pedido(2, publico=True))["data"].get("flags")


def test_nada_encontrado():
    r = nuvem.atender(pedido(2, busca="zzqqxxyyww"))
    assert "Não encontrei" in r["data"]["content"] and r["data"]["flags"] == 64


def test_ninguem_pode_ser_marcado():
    assert nuvem.atender(pedido(2, busca="@everyone zzqq", publico=True))["data"]["allowed_mentions"] == {"parse": []}


def test_comando_desconhecido_avisa():
    assert nuvem.atender(pedido(2, nome="ficha"))["data"]["flags"] == 64


def test_tempo_desde_o_envio():
    assert 1900 <= nuvem.demora({"id": agora_id(2000)}) <= 2500


def test_resposta_mostra_o_tempo_e_o_da_ultima_lista():
    nuvem.atender(pedido(4))
    rodape = nuvem.atender(pedido(2))["data"]["embeds"][0]["footer"]["text"]
    assert "ms" in rodape and "lista" in rodape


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
    ruim = b"nada"
    assert servidor("POST", "/api", ruim, **assinado(ruim))[0] == 400


def test_http_corpo_enorme(servidor):
    assert servidor("POST", "/api", b"", **{"Content-Length": "99999999"})[0] == 413


def test_http_pagina(servidor):
    codigo, r, _ = servidor("GET", "/api?busca=agarrar")
    assert codigo == 200 and r["achados"][0]["nome"] and "acordou_agora" in r
    codigo, regra, _ = servidor("GET", f"/api?regra={r['achados'][0]['id']}")
    assert codigo == 200 and regra["texto"]
    for ruim in ("-1", "999999", "abc", "%C2%B2"):
        assert servidor("GET", f"/api?regra={ruim}")[0] == 404


def test_comandos_a_registrar():
    comandos = nuvem.comandos()
    assert [c["name"] for c in comandos] == ["regra", "regras"]
    assert comandos[0]["options"][0]["autocomplete"] is True


def test_registrar_sem_token_explica(servidor, monkeypatch):
    monkeypatch.delenv("DISCORD_TOKEN", raising=False)
    codigo, r, _ = servidor("POST", "/api?registrar")
    assert codigo == 400 and "DISCORD_TOKEN" in r["erro"]


def test_registrar_nunca_mostra_o_token(servidor, monkeypatch):
    monkeypatch.setenv("DISCORD_TOKEN", "segredo-de-teste")
    monkeypatch.setattr(nuvem, "_discord", lambda *a: (_ for _ in ()).throw(OSError("falhou com segredo-de-teste")))
    codigo, r, _ = servidor("POST", "/api?registrar")
    assert codigo == 502 and "segredo" not in json.dumps(r)
