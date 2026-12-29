"""Quem joga: 0 PV sem susto, de onde vem o bônus, subir de nível, ajuda e pausa sem dizer quem pediu."""
import json

from icebot import dados
from celular import Celular
from test_nuvem import mesa  # noqa: F401 (fixture)
from test_qa2 import com_magias, trocar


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
