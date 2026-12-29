"""Área Sessão: anotações, itens entregues e lembretes. Só o Mestre vê."""
import json

import pytest

import bot
from icebot.sessoes import Sessoes
from test_bot import mesa  # noqa: F401 (mesa é fixture)
from test_painel import cli, ok  # noqa: F401 (cli é fixture)


@pytest.fixture(autouse=True)
def caderno(tmp_path, monkeypatch):
    monkeypatch.setattr(bot, "sessoes", Sessoes(tmp_path / "sessoes.json"))


def ver(cli):  # noqa: F811
    return ok(cli("/api/sessoes"))


def test_sessao_cria_escreve_e_apaga(cli):  # noqa: F811
    assert ver(cli) == {"sessoes": [], "itens": [], "lembretes": []}
    ok(cli(("sessao_guardar", {"nome": "Sessão 1", "dia": "2026-12-20"})))
    ok(cli(("sessao_guardar", {"nome": "Sessão 2", "dia": "2026-12-27"})))
    um, dois = ver(cli)["sessoes"]
    assert um["nome"] == "Sessão 1" and um["notas"] == "" and um["id"] != dois["id"]
    ok(cli(("sessao_guardar", {"id": um["id"], "notas": "Linha 1\nLinha 2"})))
    assert ver(cli)["sessoes"][0] == um | {"notas": "Linha 1\nLinha 2"}
    ok(cli(("item_guardar", {"o_que": "Corda", "com": "Ana", "sessao": um["id"]})))
    ok(cli(("sessao_apagar", {"id": um["id"]})))
    v = ver(cli)
    assert [s["nome"] for s in v["sessoes"]] == ["Sessão 2"]
    assert v["itens"][0]["o_que"] == "Corda" and v["itens"][0]["sessao"] == 0  # o item continua com o personagem


def test_itens_mudam_de_mao(cli):  # noqa: F811
    ok(cli(("item_guardar", {"o_que": "Chave torta"})))
    i = ver(cli)["itens"][0]
    assert i["com"] == ""
    ok(cli(("item_guardar", {"id": i["id"], "com": "Ana"})))
    assert ver(cli)["itens"][0] == i | {"com": "Ana"}
    ok(cli(("item_apagar", {"id": i["id"]})))
    assert ver(cli)["itens"] == []


def test_lembretes(cli):  # noqa: F811
    ok(cli(("lembrete_guardar", {"o_que": "Trazer dados"})))
    i = ver(cli)["lembretes"][0]
    assert i["feito"] == 0
    ok(cli(("lembrete_guardar", {"id": i["id"], "feito": 1})))
    assert ver(cli)["lembretes"][0]["feito"] == 1 and ver(cli)["lembretes"][0]["o_que"] == "Trazer dados"
    ok(cli(("lembrete_apagar", {"id": i["id"]})))
    assert ver(cli)["lembretes"] == []


@pytest.mark.parametrize("comando, campos", [
    ("sessao_guardar", {"dia": "2026-12-20"}), ("sessao_guardar", {"nome": " ", "dia": "2026-12-20"}), ("sessao_guardar", {"nome": "X", "dia": "ontem"}),
    ("sessao_guardar", {"nome": "X", "dia": "2026-02-31"}), ("sessao_guardar", {"id": 99, "notas": "x"}), ("item_guardar", {"com": "Ana"}),
    ("item_guardar", {"o_que": "Corda", "sessao": 99}), ("lembrete_guardar", {"o_que": ""}), ("item_apagar", {"id": 99}), ("sessao_guardar", {"nome": "X", "dia": "2026-12-20", "notas": "a" * 50001})])
def test_pedido_errado_nao_grava(cli, comando, campos):  # noqa: F811
    codigo, r = cli((comando, campos))[0]
    assert codigo == 400 and r["erro"]
    assert ver(cli) == {"sessoes": [], "itens": [], "lembretes": []}


def test_numero_nunca_se_repete_e_fica_no_arquivo(cli, tmp_path):  # noqa: F811
    for _ in range(2):
        ok(cli(("item_guardar", {"o_que": "Corda"})))
        i = ver(cli)["itens"][-1]["id"]
        ok(cli(("item_apagar", {"id": i})))
    ok(cli(("item_guardar", {"o_que": "Vela"})))
    assert ver(cli)["itens"][0]["id"] > i
    assert Sessoes(tmp_path / "sessoes.json").tudo() == ver(cli)


def test_nada_vai_para_o_historico_nem_para_o_discord(cli):  # noqa: F811
    r = ok(cli(("sessao_guardar", {"nome": "Segredo", "dia": "2026-12-20", "notas": "segredo"})))
    assert "egredo" not in json.dumps(r) and bot.historico.ler(50) == []


@pytest.mark.parametrize("ruim", ["{quebrado", "[]", '{"sessoes": 3}', '{"itens": [{"id": "x"}]}'])
def test_arquivo_estragado_abre_vazio_e_nao_e_apagado(cli, tmp_path, monkeypatch, ruim):  # noqa: F811
    arq = tmp_path / "ruim.json"
    arq.write_text(ruim, "utf-8")
    monkeypatch.setattr(bot, "sessoes", Sessoes(arq))
    codigo, r = cli(("lembrete_guardar", {"o_que": "x"}))[0]
    assert codigo == 400 and "estragado" in r["erro"] and arq.read_text("utf-8") == ruim


def test_historico_completo(cli):  # noqa: F811
    for i in range(1100):
        bot.historico.registrar("rolagem", f"r{i}")
    assert len(ok(cli("/api/historico?quantos=1050"))) == 1050
