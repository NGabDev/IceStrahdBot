"""Quem rola o dado de verdade diz o número, e o Mestre escreve."""
import pytest

import bot
from icebot.combate import Combate
from test_avaliacao import jogador
from test_bot import mesa  # noqa: F401 (mesa é fixture)
from test_painel import cli, ok, texto  # noqa: F401 (cli é fixture)
from test_vez import luta, passar  # noqa: F401 (luta é fixture)


def escreve(cli, total):  # noqa: F811
    return cli(("jogador_editar", {"personagem": "Ana", "iniciativa": total}))


def test_escrever_reordena_e_nao_muda_de_quem_e_a_vez(luta):  # noqa: F811
    assert passar(luta) == ("m:Vulto", 1)
    ok(escreve(luta, 25))
    c = ok(luta("/api/estado"))["combate"]
    assert c["ordem"][0] == "j:ana" and c["vez"] == "m:Vulto" and jogador(luta)["total"] == 25
    assert Combate(bot.combate.arq).rolados["ana"][0] == 25


def test_antes_de_rolar_o_numero_escrito_fica_e_so_os_outros_rolam(luta):  # noqa: F811
    ok(luta(("combate_encerrar", {}), ("combate_montar", {}), ("combate_jogadores", {"quais": ["ana"]}), ("monstro_adicionar", {"quais": "Capanga +2"})))
    ok(escreve(luta, 17))
    r = ok(luta(("combate_rolar", {})))
    assert "Ana: 17" in texto(r).replace("*", "") and "digitado" in texto(r)
    assert jogador(luta)["total"] == 17


def test_apagar_antes_de_rolar_volta_a_deixar_para_a_mesa(luta):  # noqa: F811
    ok(luta(("combate_encerrar", {}), ("combate_montar", {}), ("combate_jogadores", {"quais": ["ana"]})))
    ok(escreve(luta, 17))
    ok(escreve(luta, None))
    assert jogador(luta)["total"] is None


def test_com_a_ordem_na_mesa_nao_da_para_apagar(luta):  # noqa: F811
    [(codigo, r)] = escreve(luta, None)
    assert codigo == 400 and jogador(luta)["total"] == 15


@pytest.mark.parametrize("ruim", [100, -31, 1.5, "17", True, [1]])
def test_numero_absurdo_e_recusado(luta, ruim):  # noqa: F811
    assert escreve(luta, ruim)[0][0] == 400 and jogador(luta)["total"] == 15


def test_quem_nao_esta_no_combate_e_recusado(luta):  # noqa: F811
    ok(luta(("combate_jogadores", {"quais": []})))
    assert escreve(luta, 12)[0][0] == 400 and bot.combate.rolados["ana"][0] == 15
    ok(luta(("combate_encerrar", {})))
    assert escreve(luta, 12)[0][0] == 400
