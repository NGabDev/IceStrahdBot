"""Somar depois o dado que a pessoa esqueceu (Orientação, Bênção), sem rolar o d20 de novo, e o crítico dourado."""
import json
import re

import pytest

import bot
from icebot import dados, telas
from celular import Celular
from test_nuvem import MESTRE, mesa, usar  # noqa: F401 (mesa é fixture)
from test_telas import cel  # noqa: F401 (fixture)


def cai(monkeypatch, valor):
    monkeypatch.setattr(dados.random, "randint", lambda a, b: min(valor, b))


def titulo(cel):  # noqa: F811
    return cel.publicos[-1]["embeds"][0]


def test_teste_oferece_orientacao_e_soma_so_uma_vez(cel, monkeypatch):  # noqa: F811
    cai(monkeypatch, 9)
    cel.abrir().tocar("Testar").escolher("Furtividade")
    antes = int(re.search(r"# (\d+)", titulo(cel)["description"])[1])
    assert not [b for b in cel.botoes if "Bênção" in b]
    cai(monkeypatch, 3)
    nome = cel.botao("Somar Orientação")["custom_id"]
    cel.tocar("Somar Orientação")
    dito = titulo(cel)
    assert f"# {antes + 3}" in dito["description"] and str(antes) in dito["description"] and "Orientação" in dito["title"] and "Furtividade" in dito["title"]
    assert not [b for b in cel.botoes if "Orientação" in b] and len(cel.publicos) == 2
    cel.clicar(nome)
    assert len(cel.publicos) == 2


@pytest.mark.parametrize("caminho", ["resistir", "atacar"])
def test_ataque_e_resistencia_oferecem_bencao(cel, monkeypatch, caminho):  # noqa: F811
    cai(monkeypatch, 9)
    cel.abrir().tocar("Resistir").tocar("Destreza") if caminho == "resistir" else cel.abrir().tocar("Atacar").atacar("Rapieira")
    assert not [b for b in cel.botoes if "Somar Orientação" in b]
    cel.tocar("Somar Bênção")
    assert "Bênção" in titulo(cel)["title"] and len(cel.publicos) == 2


def test_quem_ja_somou_nao_ve_a_oferta(cel):  # noqa: F811
    cel.abrir().tocar("Testar").escolher("Orientação").escolher("Furtividade")
    assert not [b for b in cel.botoes if "Somar Orientação" in b]


@pytest.mark.parametrize("natural", [1, 20])
def test_no_20_e_no_1_do_ataque_a_bencao_nao_muda_nada(cel, monkeypatch, natural):  # noqa: F811
    cai(monkeypatch, natural)
    cel.abrir().tocar("Atacar").atacar("Rapieira")
    assert not [b for b in cel.botoes if "Somar Bênção" in b]


def test_jogada_secreta_continua_secreta(cel):  # noqa: F811
    cel.abrir().tocar("Testar").tocar("em segredo").escolher("Furtividade")
    cel.tocar("Somar Orientação")
    assert not cel.publicos and "Orientação" in cel.texto


def test_sair_da_tela_esconde_a_oferta(cel):  # noqa: F811
    cel.abrir().tocar("Testar").escolher("Furtividade")
    cel.tocar("Voltar").tocar("Testar")
    assert not [b for b in cel.botoes if "Somar Orientação" in b]


def test_os_nomes_cabem_e_nome_estragado_nao_rola(cel, mesa):  # noqa: F811
    cel.abrir()
    for ruim in ("", "tes", "tes.x.0.a", "tes.99999.0.a", "atk.12.7.zz", "zzz.3.0.a", "tes.٣.0.a"):
        cel.clicar(f"f:mai:n0....:{ruim}")
    assert not cel.publicos and "Algo deu errado" not in cel.dito()


def test_critico_no_ataque_e_dourado_e_o_comum_nao(cel, monkeypatch):  # noqa: F811
    cai(monkeypatch, 20)
    cel.abrir().tocar("Atacar").atacar("Rapieira")
    assert titulo(cel)["color"] == bot.DOURADO and "Conte para a mesa" in titulo(cel)["description"]
    cai(monkeypatch, 12)
    cel.abrir().tocar("Atacar").atacar("Rapieira")
    assert titulo(cel)["color"] != bot.DOURADO and "Conte" not in titulo(cel)["description"]


def test_20_em_pericia_nao_promete_nada(cel, monkeypatch):  # noqa: F811
    cai(monkeypatch, 20)
    cel.abrir().tocar("Testar").escolher("Furtividade")
    assert titulo(cel)["color"] != bot.DOURADO and "CRÍTICO" not in json.dumps(titulo(cel), ensure_ascii=False)
