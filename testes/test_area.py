"""O monstro rola o próprio teste de resistência, e o dano em área vale para vários alvos de uma vez."""
import pytest

import bot
from icebot import luta
from icebot.combate import Combate
from icebot.fichas import normalizar
from test_bot import mesa  # noqa: F401 (mesa é fixture)
from test_painel import cli, ok  # noqa: F401 (cli é fixture)

DRAGAO = "Dragão Vermelho Jovem"
texto_de = lambda nome: bot.monstros.achar(nome)["texto"]  # noqa: E731


@pytest.fixture
def luta_(cli):  # noqa: F811
    ok(cli(("combate_montar", {})))
    ok(cli(("monstro_adicionar", {"quais": f"3 lobos, Vulto = {DRAGAO}, Capanga +2"})))
    return cli


def dados(monkeypatch, *valores):
    fila = list(valores)
    monkeypatch.setattr("icebot.dados.random.randint", lambda a, b: fila.pop(0) if fila else a)


def rola(cli, *alvos, **k):  # noqa: F811
    return ok(cli(("monstros_testar", {"alvos": [{"quem": q, "n": n} for q, n in alvos], "atributo": "dexterity"} | k)))


# --- o que está escrito na ficha
def test_bonus_do_teste_usa_a_linha_de_testes_quando_ela_existe():
    assert luta.bonus_de(texto_de(DRAGAO), "constitution", "salvaguarda") == 9  # e não +5, que é só o atributo
    assert luta.bonus_de(texto_de(DRAGAO), "constitution", "teste") == 5
    assert luta.bonus_de(texto_de("Lobo"), "dexterity", "salvaguarda") == 2
    assert luta.bonus_de("**Clava:** +4 para acertar", "dexterity", "salvaguarda") is None  # ficha escrita à mão, sem atributos


def test_todo_monstro_tem_os_seis_bonus():
    from icebot.fichas import ATRIBUTOS
    for m in bot.monstros.todos:
        for a in ATRIBUTOS:
            assert isinstance(luta.bonus_de(m["texto"], a, "salvaguarda"), int), (m["nome"], a)


def test_sopro_vira_acao_com_dados_e_cd():
    sopro = next(s for s in luta.acoes_com_teste(texto_de(DRAGAO)) if "Sopro" in s["nome"])
    assert (sopro["atributo"], sopro["cd"], sopro["danos"], sopro["metade"]) == ("dexterity", 17, [["16d6", "fogo"]], True)


def test_dois_sopros_na_mesma_linha_sao_duas_acoes():
    acoes = {a["nome"]: a for a in luta.acoes_com_teste(texto_de("Dragão de Latão Adulto"))}
    assert acoes["Sopro de Fogo"]["danos"] == [["13d6", "fogo"]] and acoes["Sopro de Fogo"]["condicao"] == ""
    assert acoes["Sopro do Sono"]["danos"] == [] and acoes["Sopro do Sono"]["condicao"] == "unconscious" and acoes["Sopro do Sono"]["atributo"] == "constitution"


def test_presenca_aterradora_nao_tem_dano_e_diz_o_efeito():
    a = next(a for a in luta.acoes_com_teste(texto_de("Dragão Azul Adulto")) if a["nome"] == "Presença Aterradora")
    assert a["danos"] == [] and a["condicao"] == "frightened" and a["efeito"].startswith("fica amedrontada") and not a["metade"]


def test_asas_dao_dano_e_derrubam_quem_falha():
    a = next(a for a in luta.acoes_com_teste(texto_de("Dragão Azul Adulto")) if a["nome"].startswith("Ataque de Asas"))
    assert a["danos"] == [["2d6 + 7", "concussão"]] and a["condicao"] == "prone" and not a["metade"]


def test_efeito_que_depende_de_quanto_faltou_nao_marca_condicao_sozinho():
    a = next(a for a in luta.acoes_com_teste(texto_de("Medusa")) if a["nome"] == "Olhar Petrificante")
    assert a["condicao"] == "" and a["efeito"].startswith("Se falhar por 5 ou mais") and "fica impedida" in a["efeito"]


def test_metade_escrita_depois_do_efeito_tambem_vale():
    a = next(a for a in luta.acoes_com_teste(texto_de("Otyugh")) if a["danos"])
    assert a["metade"] and a["condicao"] == "stunned" and "metade" not in a["efeito"] and a["danos"] == [["2d6 + 3", "concussão"]]


def test_golpe_que_acerta_nao_aparece_de_novo_como_acao():
    for m in bot.monstros.todos:
        nomes = {g["nome"] for g in luta.golpes(m["texto"])}
        assert not [a for a in luta.acoes_com_teste(m["texto"]) if a["nome"] in nomes], m["nome"]


# --- rolar o teste
def test_um_clique_rola_soma_e_compara(luta_, monkeypatch):
    dados(monkeypatch, 12, 13, 1)
    r = rola(luta_, ("m:3 lobos", 0), ("m:3 lobos", 1), ("m:Vulto", 0), cd=15)
    assert [(t["quem"], t["n"], t["total"], t["passou"]) for t in r["testes"]] == [("m:3 lobos", 0, 14, False), ("m:3 lobos", 1, 15, True), ("m:Vulto", 0, 5, False)]


def test_o_teste_do_monstro_nunca_vai_para_a_mesa(luta_, monkeypatch):
    dados(monkeypatch, 10)
    r = luta_(("monstros_testar", {"alvos": [{"quem": "m:Vulto", "n": 0}], "atributo": "dexterity", "cd": 15}))[0]
    assert r[0] == 200 and not r[1]["enviado"]
    assert bot.historico.ler(1)[0]["secreto"]


def test_condicoes_entram_no_teste(luta_, monkeypatch):
    ok(luta_(("monstro_condicao", {"qual": "3 lobos", "quem": 0, "condicao": "paralyzed", "nivel": 1})))
    ok(luta_(("monstro_condicao", {"qual": "3 lobos", "quem": 1, "condicao": "restrained", "nivel": 1})))
    dados(monkeypatch, 20, 20, 3)
    r = rola(luta_, ("m:3 lobos", 0), ("m:3 lobos", 1), cd=10)["testes"]
    assert r[0]["passou"] is False and "falha automaticamente" in r[0]["nota"]  # paralisado não passa nem com 20 no dado
    assert r[1]["total"] == 5 and r[1]["passou"] is False  # impedido: desvantagem em Destreza


def test_resistencia_a_magia_so_vale_contra_magia(luta_, monkeypatch):
    ok(luta_(("monstro_adicionar", {"quais": "Mago = arquimago"})))
    dados(monkeypatch, 3, 18)
    assert rola(luta_, ("m:Mago", 0), cd=15, magia=True)["testes"][0]["total"] == 20
    dados(monkeypatch, 3, 18)
    assert rola(luta_, ("m:Mago", 0), cd=15)["testes"][0]["total"] == 5


def test_resistencia_lendaria_e_lembrada_so_quando_falha(luta_, monkeypatch):
    ok(luta_(("monstro_adicionar", {"quais": "Velho = Dragão Azul Adulto"})))
    dados(monkeypatch, 2)
    assert "Resistência Lendária" in rola(luta_, ("m:Velho", 0), cd=20)["testes"][0]["nota"]
    dados(monkeypatch, 20)
    assert "Lendária" not in rola(luta_, ("m:Velho", 0), cd=10)["testes"][0]["nota"]


def test_sem_atributos_na_ficha_explica(luta_):
    r = rola(luta_, ("m:Capanga", 0), cd=12)["testes"][0]
    assert r["total"] is None and r["passou"] is None and "atributos" in r["nota"]


@pytest.mark.parametrize("alvos", ([], [{"quem": "m:ninguém", "n": 0}], [{"quem": "m:3 lobos", "n": 7}], [{"quem": "j:ana", "n": 0}], [{"quem": 3, "n": 0}], [{"quem": "m:3 lobos"}], "m:3 lobos"))
def test_alvo_que_nao_serve_e_recusado(luta_, alvos):
    assert luta_(("monstros_testar", {"alvos": alvos, "atributo": "dexterity"}))[0][0] == 400


# --- usar a ação
def test_sopro_rola_uma_vez_e_chega_ao_quadro(luta_, monkeypatch):
    dados(monkeypatch, *[4] * 16)
    n = next(i for i, a in enumerate(ok(luta_("/api/monstro?nome=Vulto"))["acoes"]) if "Sopro" in a["nome"])
    r = ok(luta_(("monstro_acao", {"qual": "Vulto", "acao": n})))
    g, = r["golpes"]
    assert g["salva"] == "Destreza" and g["cd"] == 17 and g["metade"] and g["danos"] == [[64, "fogo"]]


def test_a_mesa_ve_o_dano_mas_nao_o_nome_nem_a_cd(luta_):
    r = ok(luta_(("monstro_acao", {"qual": "Vulto", "acao": 0}, {"canal": "77"})))
    e = luta_.discord.canal.send.call_args.kwargs["embed"]
    visto = e.title + e.description
    assert r["enviado"] and "Sopro" not in visto and "CD" not in visto and "ragão" not in visto and "Destreza" in visto and "de fogo" in visto


def test_acao_so_com_efeito_tambem_chega_ao_quadro(luta_):
    ok(luta_(("monstro_adicionar", {"quais": "Velho = Dragão Azul Adulto"})))
    acoes = ok(luta_("/api/monstro?nome=Velho"))["acoes"]
    n = next(i for i, a in enumerate(acoes) if a["nome"] == "Presença Aterradora")
    g, = ok(luta_(("monstro_acao", {"qual": "Velho", "acao": n})))["golpes"]
    assert g["danos"] == [] and g["salva"] == "Sabedoria" and g["condicao"] == "frightened" and "amedrontada" in g["efeito"]


# --- dano em área
def area(cli, *alvos, partes=((28, "fogo"),), **k):  # noqa: F811
    return cli(("dano_area", {"alvos": [{"quem": q, "n": n, "passou": p} for q, n, p in alvos], "partes": [{"quanto": q, "tipo": t} for q, t in partes],
                              "origem": "magia", "metade": True} | k))


def pvs(cli):  # noqa: F811
    c = ok(cli("/api/estado"))["combate"]
    return {m["nome"]: m["pv"] for m in c["monstros"]} | {j["nome"]: j["pv"][0] for j in c["jogadores"]}


def test_um_aplicar_fere_todos_com_a_resistencia_de_cada_um(luta_):
    antes = pvs(luta_)
    jogador = ok(luta_("/api/estado"))["combate"]["jogadores"][0]
    r = ok(area(luta_, ("m:3 lobos", 0, False), ("m:3 lobos", 1, True), ("m:Vulto", 0, False), ("j:" + jogador["chave"], 0, True), partes=((9, "fogo"),)))
    depois = pvs(luta_)
    assert depois["3 lobos"] == [2, 7, 11]  # 9; metade para baixo, 4; e o terceiro ficou de fora
    assert depois["Vulto"] == antes["Vulto"]  # imune a fogo
    assert depois[jogador["nome"]] == antes[jogador["nome"]] - 4
    assert "imune" in r["mensagens"][0]["texto"] and not r["enviado"]


def test_sem_metade_quem_passou_nao_sofre_nada(luta_):
    ok(area(luta_, ("m:3 lobos", 0, True), ("m:3 lobos", 1, False), partes=((5, "concussão"),), metade=False, condicao="prone"))
    f = ok(luta_("/api/monstro?nome=3 lobos"))
    assert f["pv"] == [11, 6, 11] and f["condicoes"] == [{}, {"prone": 1}, {}]


def test_um_desfazer_volta_todos(luta_):
    antes = ok(luta_("/api/estado"))["combate"]
    chave = antes["jogadores"][0]["chave"]
    ok(area(luta_, ("m:3 lobos", 0, False), ("m:3 lobos", 2, False), ("j:" + chave, 0, False), condicao="prone"))
    assert ok(luta_("/api/estado"))["combate"]["jogadores"][0]["condicoes"] == {"prone": 1}
    ok(luta_(("combate_desfazer", {})))
    agora = ok(luta_("/api/estado"))["combate"]
    assert [m["pv"] for m in agora["monstros"]] == [m["pv"] for m in antes["monstros"]] and agora["jogadores"] == antes["jogadores"]
    assert not agora["desfazer"]


def test_area_grava_uma_vez_so_e_sobrevive_a_queda(luta_, monkeypatch):
    vezes, de_verdade = [], Combate.gravar
    monkeypatch.setattr(Combate, "gravar", lambda self: (vezes.append(1), de_verdade(self))[1])
    ok(area(luta_, ("m:3 lobos", 0, False), ("m:3 lobos", 1, False), ("m:3 lobos", 2, False)))
    assert len(vezes) == 1 and Combate(bot.combate.arq).monstros[0]["pv"] == [0, 0, 0]


def test_imune_a_condicao_nao_recebe(luta_):
    ok(luta_(("monstro_adicionar", {"quais": "2 esqueletos"})))
    r = ok(area(luta_, ("m:2 esqueletos", 0, False), partes=((1, "veneno"),), condicao="poisoned"))
    assert ok(luta_("/api/monstro?nome=2 esqueletos"))["condicoes"][0] == {} and "imune" in r["mensagens"][0]["texto"]


def test_jogador_caido_marca_uma_falha(luta_):
    j = ok(luta_("/api/estado"))["combate"]["jogadores"][0]
    ok(luta_(("jogador_editar", {"personagem": j["nome"], "pv": 0})))
    ok(area(luta_, ("j:" + j["chave"], 0, True)))  # passou, mas a metade também é dano
    assert bot.combate.morte_de(j["chave"], "") == [0, 1]


def test_o_mesmo_alvo_duas_vezes_ou_nenhum_e_recusado_sem_mudar_nada(luta_):
    antes = pvs(luta_)
    for alvos in ([("m:3 lobos", 0, False)] * 2, [], [("m:3 lobos", 0, False), ("m:sumiu", 0, False)], [("m:Capanga", 0, False)]):
        assert area(luta_, *alvos)[0][0] == 400
    assert pvs(luta_) == antes


@pytest.mark.parametrize("partes", ([], [{"quanto": -3, "tipo": "fogo"}], [{"quanto": "8d6", "tipo": "fogo"}], [{"quanto": 3, "tipo": "sombra"}]))
def test_dano_que_nao_serve_e_recusado(luta_, partes):
    assert luta_(("dano_area", {"alvos": [{"quem": "m:3 lobos", "n": 0, "passou": False}], "partes": partes, "origem": "magia", "metade": True}))[0][0] == 400


def test_area_so_com_condicao(luta_):
    ok(area(luta_, ("m:3 lobos", 0, False), ("m:3 lobos", 1, True), partes=(), condicao="frightened", metade=False))
    assert ok(luta_("/api/monstro?nome=3 lobos"))["condicoes"] == [{"frightened": 1}, {}, {}]
