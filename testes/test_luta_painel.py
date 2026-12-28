"""Botões da ficha do monstro: atacar, rolar iniciativa, dano por tipo e condições."""
import json

import pytest

import bot
from icebot.combate import Combate
from test_bot import mesa  # noqa: F401 (mesa é fixture)
from test_painel import cli, ok, texto  # noqa: F401 (cli é fixture)

ABRIR = "/api/monstro?nome="
MESA = {"canal": "77"}


@pytest.fixture
def luta(cli):  # noqa: F811
    ok(cli(("monstro_adicionar", {"quais": "3 bandidos, Vulto = espectro, Capanga +2"})))
    return cli


def test_ficha_traz_botoes_defesas_e_condicoes(luta):
    f = ok(luta(ABRIR + "Vulto"))
    assert f["golpes"][0]["acerto"] and "veneno" in f["defesas"]["Imune a"] and f["condicoes"] == [{}]
    pode = {c["chave"]: c for c in f["lista_condicoes"]}
    assert pode["poisoned"]["imune"] and not pode["blinded"]["imune"] and pode["prone"]["efeito"]
    assert ok(luta(ABRIR + "Capanga"))["golpes"] == []


def test_ataca_e_a_mesa_ve_so_o_resultado(luta, monkeypatch):
    monkeypatch.setattr("random.randint", lambda a, b: max(a, b - 1))  # 1 natural não dá dano
    r = ok(luta(("monstro_atacar", {"qual": "Vulto", "golpe": 0}, MESA)))
    dito = texto(r)
    assert "Ataque:" in dito and "d20" in dito and "Dano:" in dito and r["enviado"]
    e = luta.discord.canal.send.call_args.kwargs["embed"]
    visto = e.title + e.description
    assert "Vulto" in visto and "Ataque" in visto
    assert "spectro" not in visto and "d20" not in visto and ok(luta(ABRIR + "Vulto"))["golpes"][0]["nome"] not in visto
    ultimo = bot.historico.ler(1)[0]
    assert ultimo["secreto"] and "Vulto" in ultimo["titulo"]


def test_ataque_sem_canal_e_critico(luta, monkeypatch):
    monkeypatch.setattr("random.randint", lambda a, b: b)
    r = texto(ok(luta(("monstro_atacar", {"qual": "3 bandidos", "golpe": 0, "quem": 1}))))
    assert "CRÍTICO" in r and "2d6" in r and not luta.discord.canal.send.called
    monkeypatch.setattr("random.randint", lambda a, b: a)
    assert "Dano" not in texto(ok(luta(("monstro_atacar", {"qual": "3 bandidos", "golpe": 0}))))


def test_condicao_do_atacante_conta(luta):
    ok(luta(("monstro_condicao", {"qual": "3 bandidos", "quem": 1, "condicao": "poisoned", "nivel": 1})))
    assert "envenenado" in texto(ok(luta(("monstro_atacar", {"qual": "3 bandidos", "golpe": 0, "quem": 1}))))
    assert "envenenado" not in texto(ok(luta(("monstro_atacar", {"qual": "3 bandidos", "golpe": 0, "quem": 0}))))


def test_condicao_diz_o_efeito_grava_e_respeita_imunidade(luta):
    r = texto(ok(luta(("monstro_condicao", {"qual": "3 bandidos", "quem": 2, "condicao": "prone", "nivel": 1}, MESA))))
    assert "caído" in r and "vantagem" in r and not luta.discord.canal.send.called
    assert Combate(bot.combate.arq).monstros[0]["condicoes"] == [{}, {}, {"prone": 1}]
    assert "caído" in json.dumps(ok(luta("/api/estado"))["combate"], ensure_ascii=False)
    r = texto(ok(luta(("monstro_condicao", {"qual": "Vulto", "condicao": "poisoned", "nivel": 1}))))
    assert "imune" in r and ok(luta(ABRIR + "Vulto"))["condicoes"] == [{}]
    ok(luta(("monstro_condicao", {"qual": "3 bandidos", "quem": 2, "condicao": "prone", "nivel": 0})))
    assert ok(luta(ABRIR + "3 bandidos"))["condicoes"] == [{}, {}, {}]


def test_exaustao_tem_nivel(luta):
    r = texto(ok(luta(("monstro_condicao", {"qual": "3 bandidos", "condicao": "exhaustion", "nivel": 3}))))
    assert "3" in r and ok(luta(ABRIR + "3 bandidos"))["condicoes"][0] == {"exhaustion": 3}
    assert "exaustão" in texto(ok(luta(("monstro_atacar", {"qual": "3 bandidos", "golpe": 0}))))
    assert luta(("monstro_condicao", {"qual": "3 bandidos", "condicao": "exhaustion", "nivel": 7}))[0][0] == 400
    assert luta(("monstro_condicao", {"qual": "3 bandidos", "condicao": "prone", "nivel": 2}))[0][0] == 400


def test_espectro_toma_espadada_e_a_conta_fica_gravada(luta):
    r = ok(luta(("monstro_dano", {"qual": "Vulto", "partes": [{"quanto": "9", "tipo": "corte"}], "origem": "comum"}, MESA)))
    assert "metade" in texto(r) and "22 → **18" in texto(r) and not luta.discord.canal.send.called
    assert Combate(bot.combate.arq).monstros[1]["pv"] == [18]
    ok(luta(("monstro_dano", {"qual": "Vulto", "partes": [{"quanto": "9", "tipo": "corte"}, {"quanto": "5", "tipo": "radiante"}, {"quanto": "30", "tipo": "veneno"}],
                              "origem": "magica"})))
    assert ok(luta(ABRIR + "Vulto"))["pv"] == [4]
    r = ok(luta(("monstro_dano", {"qual": "Vulto", "partes": [{"quanto": "2d6+10", "tipo": ""}], "origem": "comum"})))
    assert "0 PV" in texto(r) and ok(luta(ABRIR + "Vulto"))["pv"] == [0]


def test_dano_so_em_um_do_grupo(luta):
    ok(luta(("monstro_dano", {"qual": "3 bandidos", "quem": 1, "partes": [{"quanto": "4", "tipo": "corte"}], "origem": "comum"})))
    assert ok(luta(ABRIR + "3 bandidos"))["pv"] == [11, 7, 11]


def test_iniciativa_de_um_monstro(luta):
    r = ok(luta(("monstro_iniciativa", {"qual": "Vulto"}, MESA)))
    assert "Vulto" in texto(r) and not luta.discord.canal.send.called  # a ordem ainda não foi mostrada
    total = bot.combate.monstro("Vulto")["total"]
    assert total is not None and bot.combate.monstro("Capanga")["total"] is None
    ok(luta(("combate_rolar", {}, MESA)))
    assert bot.combate.monstro("Vulto")["total"] == total  # rolar a de todos mantém
    ok(luta(("monstro_iniciativa", {"qual": "Vulto"}, MESA)))
    assert luta.discord.canal.send.call_count == 2 and "Ordem" in luta.discord.canal.send.call_args.kwargs["embed"].title


def test_pedido_errado_nao_muda_nada(luta):
    antes = bot.combate.arq.read_text("utf-8")
    um = [{"quanto": "5", "tipo": "corte"}]
    for passo in (("monstro_atacar", {"qual": "Vulto", "golpe": 99}), ("monstro_atacar", {"qual": "Vulto", "golpe": -1}),
                  ("monstro_atacar", {"qual": "Vulto", "golpe": 0, "quem": 5}), ("monstro_dano", {"qual": "Vulto", "partes": [], "origem": "comum"}),
                  ("monstro_dano", {"qual": "Vulto", "partes": um, "origem": "x"}), ("monstro_dano", {"qual": "Vulto", "partes": [{"quanto": "abc", "tipo": "corte"}], "origem": "comum"}),
                  ("monstro_dano", {"qual": "Vulto", "partes": [{"quanto": "-5", "tipo": "corte"}], "origem": "comum"}),
                  ("monstro_dano", {"qual": "Vulto", "partes": [{"quanto": "5", "tipo": "sorvete"}], "origem": "comum"}), ("monstro_dano", {"qual": "Vulto", "partes": ["5"], "origem": "comum"}),
                  ("monstro_dano", {"qual": "Vulto", "partes": um, "origem": "comum", "quem": 1}), ("monstro_dano", {"qual": "Capanga", "partes": um, "origem": "comum"}),
                  ("monstro_condicao", {"qual": "Vulto", "condicao": "feliz", "nivel": 1}), ("monstro_iniciativa", {"qual": "Ninguém"})):
        status, r = luta(passo)[0]
        assert status == 400 and r["erro"], passo
    assert bot.combate.arq.read_text("utf-8") == antes


def test_condicao_estragada_no_arquivo_nao_trava(luta):
    d = json.loads(bot.combate.arq.read_text("utf-8"))
    for i, ruim in enumerate(([{"x": 1}], "nada", [{"prone": "sim"}])):
        d["monstros"][i]["condicoes"] = ruim
    bot.combate.arq.write_text(json.dumps(d), "utf-8")
    bot.combate = Combate(bot.combate.arq)
    assert ok(luta(ABRIR + "3 bandidos"))["condicoes"] == [{}, {}, {}]


def test_texto_editado_muda_botoes_e_defesas(luta):
    ok(luta(("monstro_editar", {"qual": "Vulto", "texto": "**Resistente a:** fogo\n- **Tapa:** +9 para acertar. Acerto: 1d4 de frio."})))
    f = ok(luta(ABRIR + "Vulto"))
    assert [g["nome"] for g in f["golpes"]] == ["Tapa"] and f["defesas"] == {"Resistente a": "fogo"}
    ok(luta(("monstro_condicao", {"qual": "Vulto", "condicao": "poisoned", "nivel": 1})))
    assert ok(luta(ABRIR + "Vulto"))["condicoes"] == [{"poisoned": 1}]


def test_ataques_multiplos_de_uma_vez(luta, monkeypatch):
    monkeypatch.setattr("random.randint", lambda a, b: max(a, b - 1))
    ok(luta(("monstro_adicionar", {"quais": "Vigia = capanga"})))
    f = ok(luta(ABRIR + "Vigia"))
    assert f["multiplos"].startswith("Faz dois ataques") and f["golpes"][0]["vezes"] == 2
    r = ok(luta(("monstro_atacar", {"qual": "Vigia", "golpe": 0, "vezes": 2}, MESA)))
    assert texto(r).count("**Ataque:") == 2 and "2º ataque" in texto(r)
    assert luta.discord.canal.send.call_args.kwargs["embed"].description.count("Ataque:") == 2
    for ruim in (0, 7, "2", True):
        assert luta(("monstro_atacar", {"qual": "Vigia", "golpe": 0, "vezes": ruim}))[0][0] == 400
