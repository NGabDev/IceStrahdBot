"""Condição por N rodadas: conta sozinha, avisa no fim e nunca tira sem o Mestre."""
import json

import pytest

import bot
from icebot.combate import Combate
from test_avaliacao import jogador
from test_bot import mesa  # noqa: F401 (mesa é fixture)
from test_painel import cli, ok, texto  # noqa: F401 (cli é fixture)
from test_vez import luta, passar  # noqa: F401 (luta é fixture)

DESFAZER = ("combate_desfazer", {})


def lobo(cli, condicao="paralyzed", nivel=1, **k):  # noqa: F811
    return cli(("monstro_condicao", {"qual": "2 lobos", "quem": 1, "condicao": condicao, "nivel": nivel} | k))


def ana(cli, condicao="paralyzed", nivel=1, **k):  # noqa: F811
    return cli(("jogador_condicao", {"personagem": "Ana", "condicao": condicao, "nivel": nivel} | k))


def lobos(cli):  # noqa: F811
    return next(m for m in ok(cli("/api/estado"))["combate"]["monstros"] if m["nome"] == "2 lobos")


def vencidas(cli):  # noqa: F811
    return ok(cli("/api/estado"))["combate"]["vencidas"]


def volta(cli, vezes=1):  # noqa: F811
    for _ in range(4 * vezes):
        passar(cli)


def test_conta_as_rodadas_e_avisa_no_fim_sem_tirar(luta):  # noqa: F811
    passar(luta), passar(luta)  # vez da Ana, rodada 1
    ok(lobo(luta, rodadas=2))
    assert "2 rodadas" in lobos(luta)["marcas"][1] and vencidas(luta) == []
    volta(luta)
    assert "1 rodada" in lobos(luta)["marcas"][1] and "rodadas" not in lobos(luta)["marcas"][1]
    passar(luta), passar(luta), passar(luta)  # rodada 3, vez do Vulto: a Ana ainda não jogou
    assert bot.combate.rodada == 3 and vencidas(luta) == []
    passar(luta)  # a mesma vez em que começou
    assert vencidas(luta) == [{"quem": "m:2 lobos", "nome": "2 lobos (2º)", "n": 1, "condicao": "paralyzed", "dita": "paralisado"}]
    assert "acabou?" in lobos(luta)["marcas"][1] and bot.combate.monstro("2 lobos")["condicoes"][1] == {"paralyzed": 1}


def test_vale_para_jogador_tambem(luta):  # noqa: F811
    passar(luta)
    ok(ana(luta, "poisoned", rodadas=10))
    volta(luta)
    assert jogador(luta)["prazos"] == {"poisoned": 9} and jogador(luta)["condicoes"] == {"poisoned": 1}
    volta(luta, 9)
    assert jogador(luta)["prazos"] == {"poisoned": 0} and [v["nome"] for v in vencidas(luta)] == ["Ana"]


def test_voltar_o_turno_volta_a_conta(luta):  # noqa: F811
    passar(luta)
    ok(ana(luta, rodadas=1))
    volta(luta)
    assert len(vencidas(luta)) == 1
    passar(luta, -1)
    assert vencidas(luta) == [] and jogador(luta)["prazos"] == {"paralyzed": 1}


def test_sem_rodadas_nao_conta_e_por_de_novo_limpa(luta):  # noqa: F811
    passar(luta)
    ok(ana(luta))
    assert jogador(luta)["prazos"] == {}
    ok(ana(luta, rodadas=1))
    volta(luta)
    ok(ana(luta))  # Manter: continua sem prazo
    assert vencidas(luta) == [] and jogador(luta)["condicoes"] == {"paralyzed": 1} and jogador(luta)["prazos"] == {}


def test_tirar_encerra_e_desfazer_devolve_com_o_prazo(luta):  # noqa: F811
    passar(luta)
    ok(ana(luta, rodadas=3))
    ok(ana(luta, nivel=0))
    assert jogador(luta)["prazos"] == {} and vencidas(luta) == []
    ok(luta(DESFAZER))
    assert jogador(luta)["prazos"] == {"paralyzed": 3}


def test_antes_de_comecar_conta_a_partir_da_primeira_rodada(luta):  # noqa: F811
    ok(ana(luta, rodadas=1))
    assert jogador(luta)["prazos"] == {"paralyzed": 1}
    volta(luta)
    assert vencidas(luta) == []
    passar(luta)
    assert bot.combate.rodada == 2 and len(vencidas(luta)) == 1


def test_quem_dava_a_vez_saiu_vence_no_comeco_da_rodada(luta):  # noqa: F811
    passar(luta)  # vez do Vulto
    ok(ana(luta, rodadas=1))
    ok(luta(("monstro_remover", {"qual": "Vulto"})))
    while bot.combate.rodada < 2:
        assert vencidas(luta) == []
        passar(luta)
    assert len(vencidas(luta)) == 1


def test_area_com_condicao_e_prazo(luta):  # noqa: F811
    passar(luta)
    alvos = [{"quem": "m:2 lobos", "n": 0, "passou": False}, {"quem": "m:2 lobos", "n": 1, "passou": True}, {"quem": "j:ana", "n": 0, "passou": False}]
    ok(luta(("dano_area", {"alvos": alvos, "partes": [], "origem": "magia", "condicao": "restrained", "rodadas": 10})))
    assert "10 rodadas" in lobos(luta)["marcas"][0] and not lobos(luta)["marcas"][1] and jogador(luta)["prazos"] == {"restrained": 10}


def test_mudar_o_nome_do_monstro_leva_o_prazo(luta):  # noqa: F811
    passar(luta)
    ok(lobo(luta, rodadas=4))
    ok(luta(("monstro_editar", {"qual": "2 lobos", "nome": "Feras"})))
    m = next(m for m in ok(luta("/api/estado"))["combate"]["monstros"] if m["nome"] == "Feras")
    assert "4 rodadas" in m["marcas"][1]


def test_sobrevive_a_desligar_e_acaba_com_a_luta(luta):  # noqa: F811
    passar(luta)
    ok(ana(luta, rodadas=5))
    assert Combate(bot.combate.arq).prazos == bot.combate.prazos != {}
    ok(luta(("combate_encerrar", {})))
    assert bot.combate.prazos == {} and jogador(luta)["condicoes"] == {"paralyzed": 1}
    ok(luta(DESFAZER))
    assert jogador(luta)["prazos"] == {"paralyzed": 5}


@pytest.mark.parametrize("ruim", [-1, 100, 1.5, "3", True])
def test_prazo_absurdo_e_recusado(luta, ruim):  # noqa: F811
    assert ana(luta, rodadas=ruim)[0][0] == 400 and jogador(luta)["condicoes"] == {}


def test_fora_da_luta_nao_ha_rodada(luta):  # noqa: F811
    ok(luta(("combate_encerrar", {})))
    ok(ana(luta, rodadas=3))
    assert jogador(luta)["prazos"] == {} and jogador(luta)["condicoes"] == {"paralyzed": 1}


@pytest.mark.parametrize("ruim", [5, [], {"j:ana|0|paralyzed": 3}, {"j:ana|0|paralyzed": ["1", None]}, {"j:ana|0|paralyzed": [2, 7]}, {"x": [1, None]}])
def test_arquivo_estragado_nao_derruba(luta, ruim):  # noqa: F811
    d = json.loads(bot.combate.arq.read_text("utf-8")) | {"prazos": ruim}
    bot.combate.arq.write_text(json.dumps(d), "utf-8")
    assert Combate(bot.combate.arq).aberto
    bot.combate.__init__(bot.combate.arq)
    assert vencidas(luta) == []
