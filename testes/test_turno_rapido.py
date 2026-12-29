"""Turno rápido: o grupo inteiro ataca de uma vez, com sorteio entre os alvos marcados, e um Desfazer só."""
import json
import re

import pytest

import bot
from icebot import luta as ficha
from test_area import dados
from test_bot import mesa  # noqa: F401 (mesa é fixture)
from test_painel import cli, ok, texto  # noqa: F401 (cli é fixture)

MESA = {"canal": "77"}
ANA, BIA, OGRO = {"quem": "j:ana", "n": 0}, {"quem": "j:bia", "n": 0}, {"quem": "m:2 ogros", "n": 0}


@pytest.fixture
def luta(cli):  # noqa: F811
    cli.mesa.vincular(2, "Bia")
    ok(cli(("combate_montar", {}), ("monstro_adicionar", {"quais": "3 lobos, 2 ogros, 2 Vultos = espectro"})))
    return cli


def ataca(cli, *alvos, canal={}, **k):  # noqa: F811, B006
    return cli(("monstros_atacar", {"qual": "3 lobos", "golpe": 0, "alvos": list(alvos)} | k, canal))[0]


def pv(chave="ana"):
    return ok_estado()[chave]


def ok_estado():
    return {k: bot.painel_web.pv_de(bot, f)[0] for k, f in bot.arquivo.fichas.items()}


def visto(cli):  # noqa: F811
    e = cli.discord.canal.send.call_args.kwargs["embed"]
    return e.title + "\n" + e.description


def cai(monkeypatch, *valores):
    """d20 e dados na ordem em que caem. O sorteio com um alvo só não gasta dado."""
    dados(monkeypatch, *valores)


# --- dano médio
def test_media_igual_a_do_livro():
    diferem = set()
    for m in bot.monstros.todos:
        for dita, n, lados, sinal, mais in re.findall(r"(\d+) \((\d+)d(\d+)(?:\s*([+-])\s*(\d+))?\)", re.sub(r"\*\*PV:.*", "", m["texto"])):
            if ficha.media(f"{n}d{lados}{sinal}{mais}") != int(dita):
                diferem.add(m["nome"])
    assert diferem == {"Assassino", "Rato Gigante Doente"}  # nos dois, o próprio livro não fecha a conta


def test_media_no_critico_dobra_so_os_dados():
    assert ficha.media("2d4+2") == 7 and ficha.media("2d4+2", True) == 12 and ficha.media("1d6", True) == 7 and ficha.media("5") == 5 and ficha.media("5", True) == 5
    assert ficha.media("1d4-3") == 0  # dano não fica negativo


def test_corpo_a_corpo_de_perto():
    perto = lambda nome: [g["perto"] for g in ficha.golpes(bot.monstros.achar(nome)["texto"])]  # noqa: E731
    assert perto("Lobo") == [True] and perto("Bandido") == [True, False] and perto("Ogro") == [True, False]


# --- o ataque
def test_tres_atacam_somam_por_alvo_e_um_desfazer_volta_tudo(luta, monkeypatch):
    antes = pv()
    cai(monkeypatch, 15, 2, 3, 2, 14, 1, 1)  # acerta (7), erra, acerta (4)
    r = ok([ataca(luta, ANA)])
    dito = texto(r)
    assert "**Ana:** 2 de 3 acertaram, **11 de perfuração**" in dito and f"PV: {antes} → **{antes - 11}**" in dito
    assert pv() == antes - 11 and bot.combate.desfazer[-1][0] == "ataque de 3 lobos" and len(bot.combate.desfazer) == 1
    assert bot.historico.ler(1)[0]["secreto"] and not luta.discord.canal.send.called
    ok(luta(("combate_desfazer", {})))
    assert pv() == antes and not bot.combate.desfazer


def test_sorteia_entre_os_marcados(luta, monkeypatch):
    antes = ok_estado()
    cai(monkeypatch, 1, 15, 1, 1, 0, 15, 1, 1, 1, 2)  # o 2º alvo, o 1º, o 2º
    dito = texto(ok([ataca(luta, ANA, BIA)]))
    assert "**Ana:** 1 de 1 acertou, **4 de perfuração**" in dito and "**Bia:** 1 de 2 acertou, **4 de perfuração**" in dito
    assert ok_estado() == {k: v - 4 for k, v in antes.items()}
    ok(luta(("combate_desfazer", {})))
    assert ok_estado() == antes


def test_dano_medio_nao_rola_o_dano(luta, monkeypatch):
    antes = pv()
    cai(monkeypatch, 15, 20, 2)  # acerta (7), crítico (2 × 5 + 2), erra
    dito = texto(ok([ataca(luta, ANA, medio=True)]))
    assert "2 de 3 acertaram (1 crítico), **19 de perfuração**" in dito and pv() == antes - 19


def test_quem_erra_tudo_nao_muda_nada(luta, monkeypatch):
    cai(monkeypatch, 1, 1, 1)
    assert "**Ana:** ninguém acertou (0 de 3)" in texto(ok([ataca(luta, ANA)])) and not bot.combate.desfazer


def test_so_quem_esta_de_pe_e_pode_agir_ataca(luta, monkeypatch):
    ok(luta(("monstro_editar", {"qual": "3 lobos", "pv": [0, 11, 11]}), ("monstro_condicao", {"qual": "3 lobos", "quem": 1, "condicao": "stunned", "nivel": 1})))
    cai(monkeypatch, 2)
    dito = texto(ok([ataca(luta, ANA)]))
    assert "0 de 1" in dito and "2º está atordoado: não atacou" in dito and "1º" not in dito
    ok(luta(("monstro_condicao", {"qual": "3 lobos", "quem": 2, "condicao": "paralyzed", "nivel": 1})))
    codigo, r = ataca(luta, ANA)
    assert codigo == 400 and "Ninguém" in r["erro"]


def test_so_os_escolhidos_atacam(luta, monkeypatch):
    cai(monkeypatch, 2, 2)
    dito = texto(ok([ataca(luta, ANA, quais=[0, 2])]))
    assert "0 de 2" in dito and "2º" not in dito


def test_condicoes_dos_dois_lados(luta, monkeypatch):
    ok(luta(("monstro_condicao", {"qual": "3 lobos", "quem": 0, "condicao": "poisoned", "nivel": 1}), ("jogador_condicao", {"personagem": "Bia", "condicao": "restrained", "nivel": 1})))
    monkeypatch.setattr("random.randint", lambda a, b: a)
    linhas = [l for l in texto(ok([ataca(luta, ANA)])).split("\n") if l.startswith("-# ") and "º em " in l]
    assert ["desvantagem" in l for l in linhas] == [True, False, False]
    linhas = [l for l in texto(ok([ataca(luta, BIA)])).split("\n") if l.startswith("-# ") and "º em " in l]
    assert ["com vantagem" in l for l in linhas] == [False, True, True]  # no 1º, as duas se anulam


def test_caido_e_paralisado_contam_de_perto(luta, monkeypatch):
    ok(luta(("jogador_condicao", {"personagem": "Ana", "condicao": "paralyzed", "nivel": 1})))
    monkeypatch.setattr("random.randint", lambda a, b: min(b, 15))
    assert "3 de 3 acertaram (3 críticos)" in texto(ok([ataca(luta, ANA)]))  # PDF 292: a até 1,5 m, todo acerto é crítico
    ok(luta(("combate_desfazer", {}), ("jogador_condicao", {"personagem": "Ana", "condicao": "prone", "nivel": 1}), ("jogador_condicao", {"personagem": "Ana", "condicao": "paralyzed", "nivel": 0})))
    assert "com vantagem" in texto(ok([ataca(luta, ANA)]))
    r = texto(ok(luta(("monstros_atacar", {"qual": "2 ogros", "golpe": 1, "alvos": [ANA]}))))  # azagaia: de perto ou de longe, só o Mestre sabe
    assert "com vantagem" not in r and "caído" in r and "distância" in r


def test_resistencia_do_monstro_e_por_golpe(luta, monkeypatch):
    cai(monkeypatch, 15, 2, 3, 15, 2, 3, 2)
    alvo = {"quem": "m:2 Vultos", "n": 1}
    dito = texto(ok([ataca(luta, alvo, canal=MESA)]))
    antes = ok(luta("/api/monstro?nome=2 Vultos"))["pv_maximo"]
    assert "14 de perfuração" in dito and "entram **6**" in dito and "resistente" in dito  # 7 vira 3, duas vezes
    assert ok(luta("/api/monstro?nome=2 Vultos"))["pv"] == [antes, antes - 6]
    assert "resist" not in visto(luta) and "**6**" not in visto(luta) and "14 de perfuração" in visto(luta)
    cai(monkeypatch, 15, 2, 3, 2, 2)
    assert "entram" not in texto(ok([ataca(luta, alvo, origem="magica")]))


def test_quem_cai_sai_do_sorteio(luta, monkeypatch):
    ok(luta(("jogador_editar", {"personagem": "Ana", "pv": 3})))
    monkeypatch.setattr("random.randint", lambda a, b: 0 if a == 0 else min(b, 15))  # sempre o primeiro da lista
    dito = texto(ok([ataca(luta, ANA)]))
    assert "1 de 1 acertou" in dito and "caiu" in dito and "2 não atacaram: os alvos já caíram" in dito and pv() == 0
    ok(luta(("combate_desfazer", {})))
    dito = texto(ok([ataca(luta, ANA, BIA)]))
    assert "**Bia:** 2 de 2" in dito
    codigo, r = ataca(luta, ANA)
    assert codigo == 400 and "0 PV" in r["erro"]


def test_concentracao_pede_um_teste_por_golpe(luta, monkeypatch):
    f = bot.achar("Ana")
    bot.combate.concentrar("ana", f.versao, "Ana", "Bênção")
    cai(monkeypatch, 15, 1, 1, 15, 1, 1, 2)
    assert "Concentração em **Bênção**" in texto(ok([ataca(luta, ANA)]))
    assert bot.combate.concentra_de("ana", f.versao)["cds"] == [10, 10]
    ok(luta(("combate_desfazer", {})))
    assert bot.combate.concentra_de("ana", f.versao)["cds"] == []


def test_a_mesa_ve_o_resumo_e_nenhum_segredo(luta, monkeypatch):
    cai(monkeypatch, 15, 15)
    golpe = ok(luta("/api/monstro?nome=2 Vultos"))["golpes"][0]
    r = ok(luta(("monstros_atacar", {"qual": "2 Vultos", "golpe": 0, "alvos": [ANA], "medio": True}, MESA)))
    dito = visto(luta)
    assert r["enviado"] and luta.discord.canal.send.call_count == 1 and "2 Vultos atacam" in dito and "**Ana:** 2 de 2 acertaram" in dito
    assert "PV" not in dito and "CA" not in dito and "d20" not in dito and golpe["nome"] not in dito and "spectro" not in json.dumps(dito, ensure_ascii=False).lower()
    assert golpe["efeito"] and golpe["efeito"] not in dito and golpe["efeito"] in texto(r)


@pytest.mark.parametrize("campos", [
    {"alvos": []}, {"alvos": [{"quem": "m:3 lobos", "n": 1}]}, {"alvos": [{"quem": "j:ninguém", "n": 0}]}, {"alvos": [{"quem": "m:2 ogros", "n": 5}]}, {"golpe": 9}, {"opcao": 5},
    {"quais": []}, {"quais": [0, 0]}, {"quais": ["0"]}, {"quais": [7]}, {"origem": "fogo"}, {"medio": 1}])
def test_pedido_errado_nao_rola_nem_muda(luta, monkeypatch, campos):
    monkeypatch.setattr("random.randint", lambda a, b: pytest.fail("rolou"))
    antes = json.dumps(bot.combate.monstros), ok_estado()
    codigo, r = ataca(luta, **({"alvos": [ANA]} | campos))
    assert codigo == 400 and r["erro"] and (json.dumps(bot.combate.monstros), ok_estado()) == antes


def test_alvo_sem_ca_ou_pv_e_dito_antes_de_rolar(luta, monkeypatch):
    ok(luta(("monstro_adicionar", {"quais": "Capanga +2"})))
    monkeypatch.setattr("random.randint", lambda a, b: pytest.fail("rolou"))
    codigo, r = ataca(luta, ANA, {"quem": "m:Capanga", "n": 0})
    assert codigo == 400 and "Capanga" in r["erro"]
    ok(luta(("monstro_editar", {"qual": "Capanga", "pv_maximo": 9})))
    codigo, r = ataca(luta, {"quem": "m:Capanga", "n": 0})
    assert codigo == 400 and "CA" in r["erro"] and "Capanga" in r["erro"]


def test_o_jeito_de_sempre_continua_igual(luta, monkeypatch):
    cai(monkeypatch, 15, 2, 3)
    r = ok(luta(("monstro_atacar", {"qual": "3 lobos", "golpe": 0, "quem": 1})))
    assert r["golpes"][0]["danos"] == [[7, "perfuração"]] and not bot.combate.desfazer


def com_temporarios(cli, n):  # noqa: F811
    f = bot.achar("Ana")
    f.c["combat"]["hitPoints"]["temporary"] = n


def test_pv_temporarios_caem_primeiro_e_nao_voltam(luta, monkeypatch):
    com_temporarios(luta, 10)
    antes = pv()
    cai(monkeypatch, 15, 15, 2)  # 7 e 7: os temporários seguram 10
    dito = texto(ok([ataca(luta, ANA, medio=True)]))
    assert pv() == antes - 4 and "PV temporários: 10 → **3**" in dito and "PV temporários: 3 → **0**" in dito
    cai(monkeypatch, 15, 2, 2)
    ok([ataca(luta, ANA, medio=True)])
    assert pv() == antes - 11  # gastos: não seguram de novo
    ok(luta(("combate_desfazer", {}), ("combate_desfazer", {})))
    assert pv() == antes and bot.painel_web.temporarios_de(bot, bot.achar("Ana")) == 10


def test_golpe_que_os_temporarios_seguram_e_gravado(luta, monkeypatch):
    com_temporarios(luta, 30)
    antes = pv()
    cai(monkeypatch, 15, 2, 2)
    ok([ataca(luta, ANA, medio=True)])
    assert pv() == antes and bot.painel_web.temporarios_de(bot, bot.achar("Ana")) == 23


def test_morte_na_hora_marca_as_tres_falhas(luta, monkeypatch):
    f = bot.achar("Ana")
    ok(luta(("jogador_editar", {"personagem": "Ana", "pv": 1})))
    ok(luta(("monstro_editar", {"qual": "3 lobos", "texto": f"**Mordida:** *Ataque corpo a corpo com arma:* +4 para acertar, alcance 5 pés (1,5 m), um alvo. Acerto: {f.pv_maximo + 1} de perfuração."})))
    cai(monkeypatch, 15, 2, 2)
    assert "morre na hora" in texto(ok([ataca(luta, ANA)])) and bot.combate.morte_de("ana", f.versao) == [0, 3]
