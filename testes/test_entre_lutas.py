"""A vida entre uma luta e outra: ninguém cura sozinho porque o Mestre encerrou o combate."""
import json

import pytest

import bot
from icebot.combate import Combate
from test_avaliacao import dano, jogador
from test_bot import mesa  # noqa: F401 (mesa é fixture)
from test_painel import cli, ok, texto  # noqa: F401 (cli é fixture)
from test_vez import luta  # noqa: F401 (luta é fixture)

ENCERRAR, MONTAR, DESFAZER = ("combate_encerrar", {}), ("combate_montar", {}), ("combate_desfazer", {})


def ferida(cli, pv=12, condicao=""):  # noqa: F811
    ok(cli(("jogador_editar", {"personagem": "Ana", "pv": pv})))
    if condicao:
        ok(cli(("jogador_condicao", {"personagem": "Ana", "condicao": condicao, "nivel": 1})))


def test_pv_e_condicao_continuam_depois_de_encerrar_e_na_luta_seguinte(luta):  # noqa: F811
    ferida(luta, 12, "poisoned")
    ok(luta(ENCERRAR))
    assert jogador(luta)["pv"] == [12, 38] and jogador(luta)["condicoes"] == {"poisoned": 1}
    assert "envenenado" in texto(ok(luta(("ataque", {"personagem": "Ana", "arma": "Rapier"}))))
    assert Combate(bot.combate.arq).feridos == bot.combate.feridos  # sobrevive a desligar
    ok(luta(MONTAR))
    assert jogador(luta)["pv"] == [12, 38] and jogador(luta)["condicoes"] == {"poisoned": 1}


def test_ficha_nova_do_ice5e_volta_a_mandar(luta):  # noqa: F811
    ferida(luta)
    ok(luta(ENCERRAR))
    bot.achar("ana").versao = "2030-01-01T10:00:00Z"
    assert jogador(luta)["pv"] == [38, 38]
    ok(luta(MONTAR))  # e o ferimento velho não volta escondido na luta seguinte
    assert jogador(luta)["pv"] == [38, 38]


def test_ficha_atualizada_no_meio_da_luta_nao_cura(luta):  # noqa: F811
    ferida(luta)
    bot.achar("ana").versao = "2030-01-01T10:00:00Z"
    assert jogador(luta)["pv"] == [12, 38]
    ok(luta(ENCERRAR))
    assert jogador(luta)["pv"] == [12, 38]


def test_da_para_curar_e_ferir_fora_do_combate(luta):  # noqa: F811
    ferida(luta)
    ok(luta(ENCERRAR))
    ok(luta(("jogador_editar", {"personagem": "Ana", "pv": 20})))
    assert jogador(luta)["pv"] == [20, 38]
    ok(luta(("jogador_dano", dano("5"))))
    assert jogador(luta)["pv"] == [15, 38]
    ok(luta(DESFAZER))
    assert jogador(luta)["pv"] == [20, 38]


def test_encerrar_pode_ser_desfeito(luta):  # noqa: F811
    ferida(luta)
    ok(luta(("combate_vez", {"passo": 1})))
    antes = ok(luta("/api/estado"))["combate"]
    ok(luta(ENCERRAR))
    assert "fim do combate" in ok(luta("/api/estado"))["combate"]["desfazer"]
    ok(luta(DESFAZER))
    depois = ok(luta("/api/estado"))["combate"]
    for k in ("aberto", "rolado", "vez", "rodada", "ordem", "monstros", "jogadores"):
        assert depois[k] == antes[k], k
    assert Combate(bot.combate.arq).monstros == bot.combate.monstros


def test_cura_depois_do_fim_nao_se_perde_ao_desfazer_so_ela(luta):  # noqa: F811
    ferida(luta)
    ok(luta(ENCERRAR))
    ferida(luta, 30)
    ok(luta(DESFAZER))
    assert jogador(luta)["pv"] == [12, 38] and not bot.combate.aberto


def test_encerrar_sem_combate_nao_cria_passo_para_desfazer(cli):  # noqa: F811
    ok(cli(ENCERRAR))
    assert bot.combate.desfazer == []


# --- arquivo antigo ou estragado
@pytest.mark.parametrize("ruim", [{"combate": "x"}, {"combate": {"monstros": 3, "vez": 4}}])
def test_passo_de_desfazer_estragado_nao_derruba(tmp_path, ruim):
    arq = tmp_path / "c.json"
    arq.write_text(json.dumps({"desfazer": [["algo", "*", ruim]], "feridos": {"ana": {"pv": 5, "condicoes": {}, "versao": 7}}}), "utf-8")
    c = Combate(arq)
    try:
        c.voltar_atras()
    except bot.ErroDeFicha:
        pass
    assert isinstance(c.monstros, list) and isinstance(c.feridos, dict) and isinstance(c.gastos, dict)
