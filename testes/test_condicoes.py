"""Condições marcadas na ficha (activeConditions) e o que cada uma muda nas rolagens. Regras: Livro do Jogador, PDF 291 a 293."""
import asyncio
import re

import pytest

import bot
from icebot.condicoes import CONDICOES, situacao
from test_bot import interacao, mesa  # noqa: F401 (mesa é fixture)


def com(mesa, *condicoes, exaustao=0):
    f = mesa.fichas["ana"]
    f.c["activeConditions"] = list(condicoes)
    f.combate["exhaustion"] = exaustao
    return f


def quadro(comando, *a, **k):
    it = interacao()
    asyncio.run(comando.callback(it, *a, **k))
    return it.response.send_message.call_args.kwargs["embed"].description


def dois(texto):
    """Dois d20 na mesa: vantagem ou desvantagem."""
    return bool(re.search(r"d20 com (?:des)?vantagem \[\d+, \d+\]", texto))


@pytest.mark.parametrize("formato", ["poisoned", "Poisoned", {"name": "Poisoned"}, {"id": "poisoned"}, {"condition": "Poisoned"}, {"id": "x1", "name": "Poisoned"}])
def test_le_a_condicao_em_varios_formatos(mesa, formato):
    assert com(mesa, formato).condicoes == ["poisoned"]


def test_formato_real_do_ice5e(mesa):
    """Visto no Data link em 27/12/2026, com Envenenado, Contido e Exaustão 1 marcados."""
    f = com(mesa, {"condition": "poisoned"}, {"condition": "restrained"}, exaustao=1)
    assert f.condicoes == ["poisoned", "restrained"]
    assert situacao(f, "teste").desvantagens == ["exaustão", "envenenado"]
    assert situacao(f, "salvaguarda", "dexterity").desvantagens == ["impedido"]


@pytest.mark.parametrize("lixo", [None, 5, "x", {"a": 1}, [None, 3, {}, {"name": 5}, "inventada", []], {"poisoned": True}])
def test_formato_estranho_nao_quebra(mesa, lixo):
    f = mesa.fichas["ana"]
    f.c["activeConditions"] = lixo
    assert f.condicoes in ([], ["poisoned"])
    quadro(bot.cmd_ataque, "Rapier")


# condição: (teste de atributo, ataque, salvaguarda de Força, de Destreza, de Sabedoria); -1 desvantagem, 1 vantagem, "falha" automática
TABELA = {
    "poisoned": (-1, -1, 0, 0, 0), "prone": (0, -1, 0, 0, 0), "restrained": (0, -1, 0, -1, 0), "blinded": (0, -1, 0, 0, 0),
    "invisible": (0, 1, 0, 0, 0), "paralyzed": (0, 0, "falha", "falha", 0), "stunned": (0, 0, "falha", "falha", 0),
    "petrified": (0, 0, "falha", "falha", 0), "unconscious": (0, -1, "falha", "falha", 0), "incapacitated": (0, 0, 0, 0, 0),
    "charmed": (0, 0, 0, 0, 0), "deafened": (0, 0, 0, 0, 0), "grappled": (0, 0, 0, 0, 0), "frightened": (0, 0, 0, 0, 0),
}


@pytest.mark.parametrize("condicao", TABELA)
def test_cada_condicao_segue_o_livro(mesa, condicao):
    f = com(mesa, condicao)
    saiu = []
    for acao, atributo in (("teste", ""), ("ataque", ""), ("salvaguarda", "strength"), ("salvaguarda", "dexterity"), ("salvaguarda", "wisdom")):
        s = situacao(f, acao, atributo)
        saiu.append("falha" if any("nesta salvaguarda" in a for a in s.avisos) else bool(s.vantagens) - bool(s.desvantagens))
    assert tuple(saiu) == TABELA[condicao]


def test_todas_as_condicoes_do_livro_tem_nome_em_portugues():
    assert set(CONDICOES) == set(TABELA)


def test_envenenado_rola_com_desvantagem_e_explica(mesa):
    com(mesa, "poisoned")
    for q in (quadro(bot.cmd_teste, "p:arcana"), quadro(bot.cmd_iniciativa), quadro(bot.cmd_ataque, "Rapier")):
        assert "envenenad" in q.lower() and "desvantagem" in q.lower() and dois(q)
    assert "envenenad" not in quadro(bot.cmd_salvaguarda, "constitution").lower()


def test_vantagem_e_desvantagem_de_origens_diferentes_se_anulam(mesa):
    com(mesa, "invisible", "poisoned")
    assert not dois(quadro(bot.cmd_ataque, "Rapier"))
    com(mesa, "invisible")
    assert dois(quadro(bot.cmd_ataque, "Rapier")) and not dois(quadro(bot.cmd_ataque, "Rapier", -1))
    com(mesa, "poisoned", exaustao=3)  # duas desvantagens valem por uma, e a vantagem anula
    assert not dois(quadro(bot.cmd_ataque, "Rapier", 1))


def test_amedrontado_so_avisa_porque_depende_de_ver_a_fonte(mesa):
    com(mesa, "frightened")
    q = quadro(bot.cmd_teste, "p:arcana")
    assert "amedrontad" in q.lower() and not dois(q)


def test_paralisado_avisa_falha_automatica_e_que_nao_age(mesa):
    com(mesa, "paralyzed")
    assert "falha automaticamente" in quadro(bot.cmd_salvaguarda, "dexterity")
    assert "não pode agir" in quadro(bot.cmd_ataque, "Rapier")


def test_condicoes_aparecem_na_ficha(mesa):
    f = com(mesa, "poisoned", "prone")
    texto = str(bot.painel_ficha(f).to_dict())
    assert "envenenado" in texto.lower() and "caído" in texto.lower()
