"""O que a avaliação de quem nunca viu o projeto achou (29/12): cada teste é um engano que não pode voltar."""
import json

import pytest

import bot
from icebot import dados
from celular import Celular
from test_esqueci import com_raio_guia
from test_habilidades import abrir, paladina, recurso  # noqa: F401
from test_nuvem import JOGADORA, MESTRE, OUTRO, mesa, usar  # noqa: F401 (fixtures)
from test_qa2 import com_magias
from test_sua_vez import luta  # noqa: F401 (fixture)
from test_telas import cel, trocar  # noqa: F401 (cel é fixture)


def guardado(m):
    return json.loads(m.banco.arquivos["dados/combate.json"][1])


def cair(m, chave="primeira", **mais):
    """0 PV no meio da luta, direto no banco."""
    versao, texto = m.banco.arquivos["dados/combate.json"]
    d = json.loads(texto)
    d["feridos"][chave] = {"pv": 0, "condicoes": {}, "versao": "x"} | mais
    m.banco.arquivos["dados/combate.json"] = (versao + 1, json.dumps(d))


def comecar(m, chave="primeira", rodada=1):
    versao, texto = m.banco.arquivos["dados/combate.json"]
    d = json.loads(texto) | {"vez": f"j:{chave}", "rodada": rodada}
    m.banco.arquivos["dados/combate.json"] = (versao + 1, json.dumps(d))


# --- um teste contra a morte por turno
def test_um_teste_contra_a_morte_por_rodada(luta, monkeypatch):  # noqa: F811
    m = luta
    monkeypatch.setattr(dados.random, "randint", lambda a, b: min(12, b))
    comecar(m)
    cair(m)
    c = Celular(m).abrir()
    nome = c.botao("Contra a morte")["custom_id"]
    c.tocar("Contra a morte")
    assert guardado(m)["feridos"]["primeira"]["morte"] == [1, 0]
    assert c.botao("Contra a morte")["disabled"] and "já fez o teste" in c.texto and not [b for b in c.botoes if "Repetir" in b]
    c.clicar(nome)
    Celular(m).abrir().clicar(nome)
    assert "já fez o teste" in json.dumps(usar(m, "morte"), ensure_ascii=False)
    assert guardado(m)["feridos"]["primeira"]["morte"] == [1, 0]
    comecar(m, rodada=2)
    Celular(m).abrir().tocar("Contra a morte")
    assert guardado(m)["feridos"]["primeira"]["morte"] == [2, 0]


def test_fora_da_luta_o_teste_nao_tem_limite(cel, mesa, monkeypatch):  # noqa: F811
    monkeypatch.setattr(dados.random, "randint", lambda a, b: min(12, b))
    trocar(mesa, com_magias(pv=0))
    for _ in range(2):
        cel.abrir().tocar("Contra a morte")
    assert guardado(mesa)["feridos"]["primeira"]["morte"] == [2, 0]


# --- a concentração aparece para quem joga
def test_ficha_diz_que_esta_concentrando_e_que_falta_o_teste(cel, mesa):  # noqa: F811
    trocar(mesa, com_raio_guia)
    cel.abrir()
    v = bot.arquivo.fichas["primeira"].versao if "primeira" in bot.arquivo.fichas else ""
    assert v
    cheio = {"gastos": {}, "feridos": {"primeira": {"pv": 20, "condicoes": {}, "versao": v, "concentra": {"magia": "Bênção", "cds": []}}}}
    mesa.banco.arquivos["dados/combate.json"] = (99, json.dumps(cheio))
    assert "Concentrando em **Bênção**" in cel.abrir().texto and "CD" not in cel.texto
    cheio["feridos"]["primeira"]["concentra"]["cds"] = [12]
    mesa.banco.arquivos["dados/combate.json"] = (100, json.dumps(cheio))
    texto = cel.abrir().texto
    assert "Resistir" in texto and "Constituição" in texto and "CD 12" in texto


# --- com 0 PV
@pytest.mark.parametrize("tela", ["Atacar", "Testar", "Magias", "Habilidades"])
def test_zero_pv_avisa_antes_de_agir(cel, mesa, tela):  # noqa: F811
    trocar(mesa, com_magias(pv=0))
    assert "0 PV" in cel.abrir().tocar(tela).texto and "inconsciente" in cel.texto


def test_descanso_nao_sai_no_meio_da_luta(luta, mesa):  # noqa: F811
    trocar(mesa, paladina)
    comecar(mesa)
    c = Celular(mesa).abrir().tocar("Habilidades").tocar("Descanso")
    assert c.botao("Descanso longo")["disabled"] and "luta" in c.texto
    antes = guardado(mesa)
    c.clicar(c.botao("Descanso longo")["custom_id"])
    assert guardado(mesa).get("gastos") == antes.get("gastos")


def test_descanso_longo_pede_ao_menos_1_pv(cel, mesa):  # noqa: F811
    def caida(c):
        paladina(c)
        c["combat"]["hitPoints"]["current"] = 0
    c = abrir(cel, mesa, caida).tocar("Descanso")
    assert c.botao("Descanso longo")["disabled"] and "1 PV" in c.texto


# --- números que enganam
def test_bencao_nao_rola_o_dado_ao_ser_lancada(cel, mesa):  # noqa: F811
    def clerigo(c):
        com_raio_guia(c)
        c["magic"]["spells"] = [{"name": "Bless", "level": 1, "prepared": True, "concentration": True}]
    trocar(mesa, clerigo)
    cel.abrir().tocar("Magias").escolher("Bênção").tocar("1º")
    dito = cel.publicos[-1]["embeds"][0]["description"]
    assert "\n# " not in f"\n{dito}" and "1d4" in dito and "na hora" in dito and "Concentração" in dito


def test_cura_diz_o_que_fazer_depois(cel, mesa):  # noqa: F811
    trocar(mesa, com_raio_guia)
    cel.abrir().tocar("Magias").escolher("Curar Ferimentos").tocar("1º")
    assert "Diga ao Mestre" in cel.publicos[-1]["embeds"][0]["description"]
    abrir(cel, mesa, paladina).tocar("Cura pelas Mãos")
    cel.escrever(pontos="5")
    assert "5 PV" in cel.publicos[-1]["embeds"][0]["description"] and "Diga ao Mestre" in cel.publicos[-1]["embeds"][0]["description"]


# --- /combate: o Desfazer diz o que desfaz
def test_desfazer_do_combate_diz_o_alvo_ao_lado_do_botao(luta, mesa):  # noqa: F811
    versao, texto = mesa.banco.arquivos["dados/combate.json"]
    d = json.loads(texto) | {"desfazer": [["caído em Vulto", "m:Vulto", None]]}
    mesa.banco.arquivos["dados/combate.json"] = (versao + 1, json.dumps(d))
    c = Celular(mesa, MESTRE)
    c.abrir("combate")
    assert [b for b in c.botoes if b.startswith("Desfazer: caído")]
