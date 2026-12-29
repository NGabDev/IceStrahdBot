"""Link de dados do Ice5e: endereço aceito, falhas do site e limite. Usa um site de mentira neste PC, nunca o Ice5e."""
import asyncio
import json

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from icebot import link
from icebot.fichas import MAX_BYTES, ErroDeFicha
from icebot.link import ErroDeLink, Links, limpar
from test_bot import dados_ficha

BOM = "https://sheet.ice5e.com/AbCdEfGh12345678.json"


@pytest.mark.parametrize("texto", [BOM, f"  {BOM}\n", f"<{BOM}>", BOM.replace("https", "HTTPS").replace("sheet.ice5e.com", "Sheet.Ice5e.com")])
def test_endereco_certo(texto):
    assert limpar(texto) == BOM


@pytest.mark.parametrize("texto", [
    "", "oi", "http://sheet.ice5e.com/AbCdEfGh12345678.json", "https://ice5e.com/app/character/0c003c7c-0d67-85d5-9c10-5aa5db3ce3cf",
    "https://sheet.ice5e.com.golpe.com/AbCdEfGh12345678.json", "https://golpe.com/https://sheet.ice5e.com/AbCdEfGh12345678.json",
    "https://eu@sheet.ice5e.com/AbCdEfGh12345678.json", "https://sheet.ice5e.com@golpe.com/AbCdEfGh12345678.json",
    "https://sheet.ice5e.com:8080/AbCdEfGh12345678.json", "https://sheet.ice5e.com/../AbCdEfGh12345678.json",
    "https://sheet.ice5e.com/AbCdEfGh12345678.json?x=1", "https://sheet.ice5e.com/AbCdEfGh12345678", "http://127.0.0.1/AbCdEfGh12345678.json",
    f"{BOM} {BOM}", "https://sheet.ice5e.com/" + "a" * 500 + ".json",
])
def test_endereco_errado_e_recusado_sem_ser_repetido(texto):
    with pytest.raises(ErroDeFicha) as e:
        limpar(texto)
    assert "Data link" in str(e.value) and (not texto or texto not in str(e.value))


def baixar_de(resposta, vezes=1):
    """Liga um site de mentira que responde sempre `resposta` e baixa a ficha dele."""
    async def outro(r):
        return web.json_response(dados_ficha("Ana"))

    async def ir():
        app = web.Application()
        app.router.add_get("/x.json", resposta)
        app.router.add_get("/outro.json", outro)
        async with TestServer(app) as s:
            for _ in range(vezes):
                f = await link.baixar(str(s.make_url("/x.json")))
            return f
    return asyncio.run(ir())


def test_baixa_a_ficha():
    async def ok(r):
        return web.json_response(dados_ficha("Ana") | {"calculated": {}})
    assert baixar_de(ok).nome == "Ana"


def test_o_bot_diz_quem_e():
    visto = []

    async def ok(r):
        visto.append(r.headers["User-Agent"])
        return web.json_response(dados_ficha("Ana"))
    baixar_de(ok)
    assert visto[0].startswith("IceStrahdBot/") and "Mozilla" not in visto[0]


@pytest.mark.parametrize("status, trecho", [(404, "desligado"), (410, "desligado"), (401, "recusou"), (403, "recusou"), (429, "minuto"), (500, "não respondeu"), (503, "não respondeu")])
def test_erro_do_site_vira_aviso_claro(status, trecho):
    async def erro(r):
        return web.json_response({"error": "x"}, status=status)
    with pytest.raises(ErroDeLink, match=trecho) as e:
        baixar_de(erro)
    assert "http" not in str(e.value)


def test_nao_segue_desvio_para_outro_lugar():
    async def desvio(r):
        raise web.HTTPFound("/outro.json")
    with pytest.raises(ErroDeLink):
        baixar_de(desvio)


def test_site_lento_ou_fora_do_ar(monkeypatch):
    monkeypatch.setattr(link, "ESPERA", 0.2)

    async def lento(r):
        await asyncio.sleep(1)
        return web.json_response({})
    with pytest.raises(ErroDeLink, match="não respondeu"):
        baixar_de(lento)
    with pytest.raises(ErroDeLink, match="não respondeu") as e:
        asyncio.run(link.baixar("http://127.0.0.1:9/segredo.json"))
    assert "segredo" not in str(e.value) and e.value.__cause__ is None


@pytest.mark.parametrize("corpo", [b"", b"<html>manutencao</html>", b"[]", b"{}", b'{"character": {}}', json.dumps(dados_ficha("Ana")).encode()[:-40], b" " * (MAX_BYTES + 1)])
def test_corpo_estranho_nao_vira_ficha(corpo):
    async def ruim(r):
        return web.Response(body=corpo, content_type="application/json")
    with pytest.raises(ErroDeFicha):
        baixar_de(ruim)


def test_respeita_o_limite_de_consultas_do_ice5e():
    pedidos = []

    async def ok(r):
        pedidos.append(1)
        return web.json_response(dados_ficha("Ana"))
    with pytest.raises(ErroDeLink, match="minuto"):
        baixar_de(ok, vezes=30)
    assert len(pedidos) <= 9  # o site aceita 10 por minuto


def test_links_guardados_sobrevivem_a_reiniciar_e_a_arquivo_estragado(tmp_path):
    a = Links(tmp_path / "links.json")
    a.guardar("ana", BOM)
    assert Links(a.arq).de("ana") == BOM and a.de("bia") is None
    a.arq.write_text("{estrag", "utf-8")
    assert Links(a.arq).de("ana") == BOM


def test_link_alterado_a_mao_no_arquivo_nao_e_usado(tmp_path):
    p = tmp_path / "links.json"
    p.write_text(json.dumps({"ana": "https://golpe.com/a.json", "bia": BOM}), "utf-8")
    assert Links(p).de("ana") is None and Links(p).de("bia") == BOM


def test_o_passo_a_passo_usa_o_nome_de_hoje_da_aba():
    """Visto no Ice5e em 29/12/2026: Compartilhar > Ferramentas. Antes era Avançado."""
    from pathlib import Path
    raiz = Path(__file__).parent.parent
    for p in [raiz / "bot.py", raiz / "LEIA-ME.md", *(raiz / "icebot").glob("*.py"), *(raiz / "web" / "src").rglob("*.jsx")]:
        assert "Avançado" not in p.read_text("utf8"), p.name
