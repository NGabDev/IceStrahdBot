"""Área Fichas: buscar todas as fichas com link de uma vez, sem que o erro de uma pare as outras."""
import copy

import bot
from icebot import link
from icebot.fichas import Ficha
from test_bot import dados_ficha, mesa  # noqa: F401 (mesa é fixture)
from test_painel import cli, ok, texto  # noqa: F401 (cli é fixture)

URL = "https://sheet.ice5e.com/{}.json"


def preparar(monkeypatch, tmp_path, respostas):
    """respostas: {nome: Ficha ou erro}. Cada uma ganha um link."""
    monkeypatch.setattr(bot, "links", link.Links(tmp_path / "links.json"))
    por = {}
    for i, (nome, r) in enumerate(respostas.items()):
        if nome.lower() not in bot.arquivo.fichas:
            bot.arquivo.salvar(Ficha(dados_ficha(nome) | {"exportedAt": "2026-01-01T00:00:00Z"}))
        url = URL.format(f"inventado{i}")
        bot.links.guardar(nome.lower(), url)
        por[url] = r

    async def baixar(url):
        if isinstance(por[url], Exception):
            raise por[url]
        return por[url]
    monkeypatch.setattr(link, "baixar", baixar)


def nova(nome, ouro=77):
    d = copy.deepcopy(dados_ficha(nome)) | {"exportedAt": "2030-01-01T00:00:00Z"}
    d["character"]["equipment"]["currency"] = {"gold": ouro}
    return Ficha(d)


def test_atualiza_todas_e_conta_o_que_mudou(cli, monkeypatch, tmp_path):  # noqa: F811
    preparar(monkeypatch, tmp_path, {"Ana": nova("Ana"), "Bia": nova("Bia", 5)})
    r = texto(ok(cli(("atualizar_todas", {}))))
    assert "**Ana**" in r and "**Bia**" in r and "77" in r
    assert bot.achar("ana").moedas["po"] == 77 and bot.achar("bia").moedas["po"] == 5
    assert "sheet.ice5e" not in r


def test_erro_em_uma_nao_para_as_outras(cli, monkeypatch, tmp_path):  # noqa: F811
    preparar(monkeypatch, tmp_path, {"Ana": link.ErroDeLink("O link foi desligado."), "Bia": nova("Bia")})
    r = texto(ok(cli(("atualizar_todas", {}))))
    assert "desligado" in r and bot.achar("bia").moedas["po"] == 77


def test_falha_inesperada_tambem_nao_para(cli, monkeypatch, tmp_path):  # noqa: F811
    preparar(monkeypatch, tmp_path, {"Ana": RuntimeError("segredo interno"), "Bia": nova("Bia")})
    r = texto(ok(cli(("atualizar_todas", {}))))
    assert "segredo" not in r and bot.achar("bia").moedas["po"] == 77


def test_diz_quem_ficou_sem_link(cli, monkeypatch, tmp_path):  # noqa: F811
    preparar(monkeypatch, tmp_path, {"Bia": nova("Bia")})
    assert "Sem link" in (r := texto(ok(cli(("atualizar_todas", {}))))) and "Ana" in r


def test_sem_nenhum_link_explica(cli, monkeypatch, tmp_path):  # noqa: F811
    monkeypatch.setattr(bot, "links", link.Links(tmp_path / "links.json"))
    codigo, r = cli(("atualizar_todas", {}))[0]
    assert codigo == 400 and "link" in r["erro"]
