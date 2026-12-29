"""Quem joga: 0 PV sem susto, de onde vem o bônus, subir de nível, ajuda e pausa sem dizer quem pediu."""
import copy
import json
import re

import pytest

import bot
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


# --- subir de nível -----------------------------------------------------------------------
def test_ficha_que_sobe_de_nivel_faz_festa_e_so_conta_se_a_pessoa_quiser(cel, mesa, monkeypatch):  # noqa: F811
    nova = copy.deepcopy(mesa.f.dados)
    nova["character"]["details"]["classes"][0]["level"] += 1
    nova["exportedAt"] = "2030-01-01T00:00:00.000Z"
    subiu = Ficha(nova)

    async def baixar(_url):
        return Ficha(copy.deepcopy(nova))
    monkeypatch.setattr(bot.link, "baixar", baixar)
    cel.abrir().tocar("Ficha").tocar("Link do Ice5e").tocar("Colar").escrever(endereco="https://sheet.ice5e.com/abcdefgh1234.json")
    assert f"chegou ao nível {subiu.nivel}" in cel.texto and not cel.publicos
    cel.tocar("Contar para a mesa")
    assert len(cel.publicos) == 1 and f"chegou ao nível {subiu.nivel}" in tudo_dito(cel) and "Contar para a mesa" not in cel.botoes
    cel.abrir().tocar("Ficha").tocar("Atualizar")
    assert "chegou ao nível" not in cel.texto  # atualizar de novo não repete a festa


def test_toque_duplo_em_atualizar_nao_apaga_a_festa(cel, mesa, monkeypatch):  # noqa: F811
    nova = copy.deepcopy(mesa.f.dados)
    nova["character"]["details"]["classes"][0]["level"] += 1
    nova["exportedAt"] = "2030-01-01T00:00:00.000Z"

    async def baixar(_url):
        return Ficha(copy.deepcopy(nova))
    monkeypatch.setattr(bot.link, "baixar", baixar)
    cel.abrir()
    bot.links.guardar("primeira", "https://sheet.ice5e.com/abcdefgh1234.json")
    nome = cel.tocar("Ficha").botao("Atualizar")["custom_id"]
    cel.clicar(nome)
    assert "Contar para a mesa" in cel.botoes
    cel.clicar(nome)
    assert "Contar para a mesa" in cel.botoes
    assert cel.botao("Atualizar")["custom_id"] != nome  # tocar de novo, na tela nova, ainda busca


# --- ajuda e pausa ---------------------------------------------------------------------------
def test_ajuda_explica_as_palavras_e_abre_a_regra(cel):  # noqa: F811
    cel.abrir().tocar("Ajuda")
    assert "CA" in cel.texto and "CD" in cel.texto
    opcoes = [o["label"] for m in cel.menus for o in m["options"]]
    assert "Concentração" in opcoes and "Reação" in opcoes
    cel.escolher("Reação")
    assert "(Reaction)" in cel.texto


def test_pausa_avisa_a_mesa_sem_dizer_quem(cel, mesa):  # noqa: F811
    historico = len(mesa.banco.linhas)
    cel.abrir().tocar("Pausa")
    assert "neste canal" in cel.texto and not cel.publicos
    cel.tocar("Avisar a mesa")
    dito = tudo_dito(cel)
    assert len(cel.publicos) == 1 and "pausa" in dito.lower() and mesa.f.nome not in dito
    assert len(mesa.banco.linhas) == historico


def test_pausa_vai_direto_ao_canal_e_nunca_como_resposta(cel, mesa):  # noqa: F811
    """A resposta a um toque mostra a mensagem de onde ela saiu: o canal comum não liga o aviso a ninguém."""
    cel.abrir().tocar("Pausa").tocar("Avisar a mesa")
    caminhos = [c for c, p in mesa.enviados if p and "pausa" in json.dumps(p, ensure_ascii=False).lower() and "callback" not in c and "@original" not in c]
    assert caminhos == ["/channels/{channel_id}/messages"], caminhos
