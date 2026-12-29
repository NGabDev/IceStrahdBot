"""O que a avaliação de usabilidade de 28/12 achou: cada teste é um problema que não pode voltar."""
import json

import pytest

import bot
from icebot.combate import Combate
from test_bot import mesa  # noqa: F401 (mesa é fixture)
from test_painel import cli, ok, texto  # noqa: F401 (cli é fixture)
from test_vez import luta  # noqa: F401 (luta é fixture)


def jogador(cli):  # noqa: F811
    return next(j for j in ok(cli("/api/estado"))["combate"]["jogadores"] if j["chave"] == "ana")


def dano(quanto, tipo=""):
    return {"personagem": "Ana", "partes": [{"quanto": quanto, "tipo": tipo}]}


# --- 1: vida e condição de quem joga
def test_jogador_perde_pv_no_combate_e_a_ficha_nao_muda(luta):  # noqa: F811
    assert jogador(luta)["pv"] == [38, 38]
    r = ok(luta(("jogador_dano", dano("6"))))
    assert "38 → **32 PV**" in texto(r) and jogador(luta)["pv"] == [32, 38]
    assert ok(luta("/api/estado"))["fichas"][0]["pv"] == [38, 38]
    assert Combate(bot.combate.arq).feridos["ana"]["pv"] == 32
    assert "teste contra a morte" in texto(ok(luta(("jogador_dano", dano("40"))))) and jogador(luta)["pv"] == [0, 38]
    ok(luta(("jogador_editar", {"personagem": "Ana", "pv": 12})))
    assert jogador(luta)["pv"] == [12, 38]
    ok(luta(("combate_encerrar", {})))
    assert jogador(luta)["pv"] == [12, 38]  # não cura sozinho: ver test_entre_lutas.py


@pytest.mark.parametrize("campos", [dano("-5"), dano("banana"), dano("5") | {"personagem": "ninguém"}])
def test_dano_errado_no_jogador_nao_muda_nada(luta, campos):  # noqa: F811
    assert luta(("jogador_dano", campos))[0][0] == 400 and jogador(luta)["pv"] == [38, 38]


def test_quem_nao_esta_no_combate_nao_sofre(luta):  # noqa: F811
    ok(luta(("combate_jogadores", {"quais": []})))
    [(status, corpo)] = luta(("jogador_dano", dano("5")))
    assert status == 400 and "combate" in corpo["erro"]


def test_condicao_do_jogador_vale_nas_rolagens_dele(luta):  # noqa: F811
    ok(luta(("jogador_condicao", {"personagem": "Ana", "condicao": "poisoned", "nivel": 1})))
    assert jogador(luta)["condicoes"] == {"poisoned": 1}
    ataque = ("ataque", {"personagem": "Ana", "arma": "Rapier"})
    assert "envenenado" in texto(ok(luta(ataque)))
    ok(luta(("jogador_condicao", {"personagem": "Ana", "condicao": "poisoned", "nivel": 0})))
    assert "envenenado" not in texto(ok(luta(ataque)))


# --- 2: dano sem tipo
def test_dano_sem_tipo_avisa_que_ha_resistencia(luta):  # noqa: F811
    golpe = lambda qual, tipo: texto(ok(luta(("monstro_dano", {"qual": qual, "origem": "comum", "partes": [{"quanto": "4", "tipo": tipo}]}))))  # noqa: E731
    assert "sem tipo" in golpe("Vulto", "").lower() and "resist" in golpe("Vulto", "").lower()
    assert "⚠️" not in golpe("Vulto", "corte") and "⚠️" not in golpe("2 lobos", "")


# --- 5: desfazer
def test_desfazer_volta_um_passo_de_cada_vez(luta):  # noqa: F811
    lobo = {"qual": "2 lobos", "quem": 1}
    ok(luta(("monstro_dano", lobo | {"origem": "comum", "partes": [{"quanto": "3", "tipo": "corte"}]})))
    ok(luta(("monstro_condicao", lobo | {"condicao": "prone", "nivel": 1})))
    ok(luta(("jogador_dano", dano("6"))))
    assert "Ana" in ok(luta("/api/estado"))["combate"]["desfazer"]
    ok(luta(("combate_desfazer", {})))
    assert jogador(luta)["pv"] == [38, 38] and bot.combate.monstro("2 lobos")["condicoes"][1] == {"prone": 1}
    ok(luta(("monstro_editar", {"qual": "2 lobos", "nome": "2 cães"})))
    ok(luta(("combate_desfazer", {})))
    assert bot.combate.monstro("2 cães").get("condicoes") in (None, [{}, {}]) and bot.combate.monstro("2 cães")["pv"][1] == 8
    ok(luta(("combate_desfazer", {})))
    assert bot.combate.monstro("2 cães").get("pv") in (None, [11, 11])
    assert ok(luta("/api/estado"))["combate"]["desfazer"] == "" and luta(("combate_desfazer", {}))[0][0] == 400


def test_desfazer_segue_a_ordem_do_que_aconteceu(luta):  # noqa: F811
    ok(luta(("jogador_dano", dano("6"))))
    ok(luta(("monstro_dano", {"qual": "Vulto", "origem": "comum", "partes": [{"quanto": "3", "tipo": "corte"}]})))
    ok(luta(("monstro_remover", {"qual": "Vulto"})))
    ditos = [texto(ok(luta(("combate_desfazer", {})))) for _ in range(3)]
    assert "saída de Vulto" in ditos[0] and "em Vulto" in ditos[1] and jogador(luta)["pv"] == [38, 38]


# --- 6, 13, 15: o resultado se explica
def test_resultado_do_ataque_nao_parece_veredito(luta):  # noqa: F811
    r = texto(ok(luta(("monstro_atacar", {"qual": "Vulto", "golpe": 0, "vantagem": 1}))))
    assert "Ataque: " in r and "Acerto: " not in r and "com vantagem [" in r
    r = texto(ok(luta(("ataque", {"personagem": "Ana", "arma": "Rapier", "vantagem": -1}))))
    assert "Ataque: " in r and "com desvantagem [" in r


def test_dano_de_dois_tipos_traz_o_total(luta, monkeypatch):  # noqa: F811
    monkeypatch.setattr("random.randint", lambda a, b: max(a, b - 1))
    ok(luta(("monstro_editar", {"qual": "Capanga", "texto": "- **Garra:** +4 para acertar. Acerto: 1d6+2 de corte mais 1d4 de fogo."})))
    assert "7 de corte + 3 de fogo = 10" in texto(ok(luta(("monstro_atacar", {"qual": "Capanga", "golpe": 0}))))


# --- 9: regeneração
def test_lembra_da_regeneracao(luta):  # noqa: F811
    ok(luta(("monstro_adicionar", {"quais": "Conde = vampiro"})))
    m = {m["nome"]: m for m in ok(luta("/api/estado"))["combate"]["monstros"]}
    assert "20" in m["Conde"]["lembrete"] and m["Vulto"]["lembrete"] == ""


# --- 10, 17: limite dito, nunca silencioso
@pytest.mark.parametrize("quais, dito", [("99 lobos", "20"), ("N" * 80 + " +2", "60"), ("Fulano Inexistente", "bônus de iniciativa")])
def test_limite_e_avisado(cli, quais, dito):  # noqa: F811
    [(status, corpo)] = cli(("monstro_adicionar", {"quais": quais}))
    assert status == 400 and dito in corpo["erro"] and not bot.combate.monstros


# --- 14 e 16
def test_ataque_do_jogador_mostra_os_numeros(cli):  # noqa: F811
    f = ok(cli("/api/ficha?nome=ana"))
    assert f["armas"][0]["acerto"] and "d" in f["armas"][0]["dano"]
    assert "explique ao Mestre" not in json.dumps(f["analise"], ensure_ascii=False)


def test_empate_decidido_para_de_ser_cobrado(luta):  # noqa: F811
    bot.combate.frente = []
    assert ok(luta("/api/estado"))["combate"]["empates"] == [["Capanga", "2 lobos"]]
    ok(luta(("combate_empate", {"quem": "m:Capanga"})))
    assert ok(luta("/api/estado"))["combate"]["empates"] == []
    assert "Empate" not in texto(ok(luta(("combate_rolar", {}))))


# --- morte instantânea (PDF 198): sobra dano igual ou maior que o PV máximo
def test_dano_que_mata_na_hora_nao_manda_testar(luta):  # noqa: F811
    dito = texto(ok(luta(("jogador_dano", dano("76")))))  # 38 de 38: sobram 38
    assert "morre na hora" in dito and "teste contra a morte" not in dito


def test_um_de_dano_a_menos_nao_mata(luta):  # noqa: F811
    dito = texto(ok(luta(("jogador_dano", dano("75")))))
    assert "morre na hora" not in dito and "teste contra a morte" in dito
