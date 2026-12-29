"""De quem é a vez: rodada, próximo, voltar, empate e quem cai ou sai no meio."""
import json

import pytest

import bot
from icebot.combate import Combate
from test_bot import mesa  # noqa: F401 (mesa é fixture)
from test_combate import grupo, usar  # noqa: F401 (grupo é fixture)
from test_painel import cli, ok, texto  # noqa: F401 (cli é fixture)

ORDEM = ["m:Vulto", "j:ana", "m:2 lobos", "m:Capanga"]


@pytest.fixture
def luta(cli):  # noqa: F811
    """Vulto 20, Ana 15, 2 lobos 10, Capanga 10."""
    ok(cli(("monstro_adicionar", {"quais": "Capanga +2, 2 lobos, Vulto = espectro"})))
    c = bot.combate
    c.jogadores, c.rolados = ["ana"], {"ana": [15, "d20"]}
    for nome, total in (("Capanga", 10), ("2 lobos", 10), ("Vulto", 20)):
        c.monstro(nome)["total"] = total
    c.rolado, c.frente = True, ["m:2 lobos"]
    c.gravar()
    return cli


def estado(cli):  # noqa: F811
    return ok(cli("/api/estado"))["combate"]


def passar(cli, passo=1, **k):  # noqa: F811
    ok(cli(("combate_vez", {"passo": passo}, k)) if k else cli(("combate_vez", {"passo": passo})))
    return bot.combate.vez, bot.combate.rodada


def test_antes_de_comecar_ninguem_tem_a_vez(luta):
    e = estado(luta)
    assert (e["vez"], e["rodada"], e["ordem"]) == (None, 0, ORDEM)


def test_uma_volta_inteira_e_a_rodada_seguinte(luta):
    assert [passar(luta) for _ in range(5)] == [(q, 1) for q in ORDEM] + [(ORDEM[0], 2)]
    assert passar(luta, -1) == (ORDEM[3], 1)
    assert Combate(bot.combate.arq).vez == ORDEM[3] and Combate(bot.combate.arq).rodada == 1


def test_nao_volta_antes_do_comeco(luta):
    passar(luta)
    [(status, corpo)] = luta(("combate_vez", {"passo": -1}))
    assert status == 400 and "começo" in json.dumps(corpo, ensure_ascii=False)


def test_quem_caiu_perde_a_vez_mas_o_grupo_so_quando_todos_caem(luta):
    bot.combate.editar("Capanga", {"pv_maximo": 9, "pv": [0]}, None)
    bot.combate.editar("2 lobos", {"pv_maximo": 9, "pv": [0, 4]}, None)
    assert [passar(luta)[0] for _ in range(4)] == ["m:Vulto", "j:ana", "m:2 lobos", "m:Vulto"]


def test_sair_na_propria_vez_passa_para_o_seguinte(luta):
    for _ in range(3):
        passar(luta)
    ok(luta(("monstro_remover", {"qual": "2 lobos"})))
    assert (bot.combate.vez, bot.combate.rodada) == ("m:Capanga", 1)
    ok(luta(("monstro_remover", {"qual": "Capanga"})))  # era o último da rodada
    assert (bot.combate.vez, bot.combate.rodada) == ("m:Vulto", 2)
    passar(luta)
    ok(luta(("combate_jogadores", {"quais": []})))
    assert bot.combate.vez == "m:Vulto"


def test_trocar_o_nome_nao_perde_a_vez_nem_o_desempate(luta):
    passar(luta)
    ok(luta(("monstro_editar", {"qual": "Vulto", "nome": "Sombra"})))
    ok(luta(("monstro_editar", {"qual": "2 lobos", "nome": "2 cães"})))
    e = estado(luta)
    assert e["vez"] == "m:Sombra" and e["ordem"][2] == "m:2 cães"


def test_escolher_de_quem_e_a_vez(luta):
    passar(luta)
    ok(luta(("combate_vez", {"para": "m:Capanga"})))
    assert (bot.combate.vez, bot.combate.rodada) == ("m:Capanga", 1)
    assert luta(("combate_vez", {"para": "m:ninguém"}))[0][0] == 400
    assert luta(("combate_vez", {}))[0][0] == 400


def test_desempate_so_entre_iguais(luta):
    ok(luta(("combate_empate", {"quem": "m:Capanga"})))
    assert estado(luta)["ordem"] == ["m:Vulto", "j:ana", "m:Capanga", "m:2 lobos"]
    ok(luta(("combate_empate", {"quem": "m:2 lobos"})))
    assert estado(luta)["ordem"] == ORDEM


def test_quem_entra_no_meio_nao_muda_a_vez(luta):
    passar(luta), passar(luta)
    ok(luta(("monstro_adicionar", {"quais": "Reforço +1"})))
    assert bot.combate.vez == "j:ana" and "m:Reforço" in estado(luta)["ordem"]


def test_a_mesa_so_ve_a_vez_no_canal_escolhido(luta):
    passar(luta)
    assert not luta.discord.canal.send.called
    passar(luta, canal="77")
    e = luta.discord.canal.send.call_args.kwargs["embed"]
    assert "Ana" in e.title and "Rodada 1" in e.description and "2 lobos" in e.description
    ok(luta(("combate_vez", {"para": "j:ana"}, {"canal": "77"})))
    visto = e.title + e.description
    assert "espectro" not in visto and "15" not in visto


def test_sem_iniciativa_nao_ha_vez(cli):  # noqa: F811
    ok(cli(("monstro_adicionar", {"quais": "Capanga +2"})))
    [(status, corpo)] = cli(("combate_vez", {"passo": 1}))
    assert status == 400 and "iniciativa" in json.dumps(corpo, ensure_ascii=False)


def test_encerrar_zera(luta):
    passar(luta)
    ok(luta(("combate_encerrar", {})))
    assert (bot.combate.vez, bot.combate.rodada, bot.combate.frente) == (None, 0, [])


def test_arquivo_estragado_nao_derruba(tmp_path):
    arq = tmp_path / "c.json"
    arq.write_text(json.dumps({"aberto": True, "vez": 3, "rodada": "x", "frente": [1, "m:a"]}), "utf-8")
    c = Combate(arq)
    assert (c.vez, c.rodada, c.frente) == (None, 0, ["m:a"])


def test_botao_do_discord(luta):
    it = usar("vez")
    assert "Vulto" in it.followup.send.call_args.kwargs["embed"].title
    assert "Vez de Vulto" in str(it.response.edit_message.call_args.kwargs["view"].to_components())
