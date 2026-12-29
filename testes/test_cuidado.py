"""Quem joga: 0 PV sem susto, de onde vem o bônus, subir de nível, ajuda e pausa sem dizer quem pediu."""
import copy
import json
import re

import pytest

from icebot import conta, dados
from icebot.fichas import ATRIBUTOS, PERICIAS, Ficha
from celular import Celular
from test_bot import dados_ficha
from test_nuvem import mesa  # noqa: F401 (fixture)
from test_qa2 import com_magias, trocar
from test_telas import cel  # noqa: F401 (fixture)


def tudo_dito(cel):  # noqa: F811
    return json.dumps(cel.publicos, ensure_ascii=False)


# --- 0 PV -----------------------------------------------------------------------------
def test_com_zero_pv_so_o_teste_fica_em_destaque(mesa):  # noqa: F811
    trocar(mesa, com_magias(pv=0))
    c = Celular(mesa).abrir()
    destaque = [n for n, p in c.botoes.items() if p["style"] != 2]
    assert destaque == ["Contra a morte"], destaque
    assert "0 de 3" in c.texto and "contagem zera" in c.texto
    c.tocar("Como funciona")
    assert "contra a morte" in c.texto.lower() and not c.publicos


def test_terceira_falha_nao_anuncia_a_morte(mesa, monkeypatch):  # noqa: F811
    monkeypatch.setattr(dados.random, "randint", lambda a, b: 5)
    trocar(mesa, com_magias(pv=0))
    c = Celular(mesa)
    for _ in range(3):
        c.abrir().tocar("Contra a morte")
    assert "Morreu" not in tudo_dito(c) + c.texto and "Mestre" in json.dumps(c.publicos[-1], ensure_ascii=False)


# --- de onde vem o bônus -------------------------------------------------------------------
def fichas():
    comum = dados_ficha()
    esperta = copy.deepcopy(comum)
    for k in ("stealth", "perception"):
        esperta["character"]["skills"][k] = {"proficiency": True, "expertise": k == "stealth", "bonus": 3}
    esperta["character"]["traits"]["class"] = [{"name": "Jack of All Trades"}]
    esperta["character"]["combat"]["initiative"] = 2
    return [Ficha(comum), Ficha(esperta)]


@pytest.mark.parametrize("f", fichas())
def test_a_soma_das_partes_e_sempre_o_total(f):
    casos = [(conta.pericia(f, k), f.pericia(k)) for k in PERICIAS] + [(conta.atributo(f, a), f.teste_atributo(a)) for a in ATRIBUTOS]
    casos += [(conta.salvaguarda(f, a), f.salvaguarda(a)) for a in ATRIBUTOS] + [(conta.arma(f, a), f.ataque(a)[0]) for a in f.armas]
    for partes, total in casos:
        assert sum(v for v, _ in partes) == total and all(v and nome for v, nome in partes)


def test_a_conta_aparece_so_na_tela_de_quem_rolou(cel, monkeypatch):  # noqa: F811
    monkeypatch.setattr(dados.random, "randint", lambda a, b: min(9, b))
    cel.abrir().tocar("Atacar").atacar("Rapieira")
    assert re.search(r"O \+\d+ do ataque é .*Destreza.* proficiência", cel.texto), cel.texto
    cel.abrir().tocar("Testar").escolher("Furtividade")
    assert re.search(r"O [+-]\d+ é .*Destreza", cel.texto)
    cel.abrir().tocar("Resistir").tocar("Destreza")
    assert re.search(r"O [+-]\d+ é .*Destreza", cel.texto)
    assert " é +" not in tudo_dito(cel)
