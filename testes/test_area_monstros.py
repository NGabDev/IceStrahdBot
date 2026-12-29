"""Área Monstros: lista, ficha, criar, editar, apagar e grupos prontos."""
import json

import pytest

import bot
from icebot.monstros import Monstros
from test_bot import mesa  # noqa: F401 (mesa é fixture)
from test_monstros_da_mesa import CHALEIRA, TEXTO
from test_painel import cli, ok, texto  # noqa: F401 (cli é fixture)

ABRIR = "/api/monstro_guardado?nome="


@pytest.fixture
def lugar(cli, tmp_path):  # noqa: F811
    arq = tmp_path / "monstros_da_mesa.json"
    arq.write_text(json.dumps({"monstros": [CHALEIRA], "apelidos": {"Goblin": ["duende verde"]}}), "utf-8")
    bot.monstros.usar(arq)
    cli.arq = arq
    return cli


def guardar(cli, **k):  # noqa: F811
    return cli(("monstro_guardar", {"antes": "", "nome": "Colher Voadora", "texto": TEXTO, "apelidos": "talher, colherzinha"} | k))[0]


def lista(cli):  # noqa: F811
    return {m["nome"]: m for m in ok(cli("/api/monstros"))["monstros"]}


def test_lista_todos_sem_o_texto(lugar):
    todos = lista(lugar)
    assert len(todos) == 335 and not any("texto" in m for m in todos.values())
    assert todos["Chaleira Assombrada"]["da_mesa"] and not todos["Lobo"]["da_mesa"]
    assert todos["Lobo"]["ca"] == 13 and todos["Lobo"]["pv"] == 11 and todos["Lobo"]["nd"] == "1/4"
    assert "duende verde" in todos["Goblin"]["apelidos"]


def test_abre_a_ficha(lugar):
    f = ok(lugar(ABRIR + "Lobo"))
    assert "Mordida" in f["texto"] and not f["da_mesa"] and not f["troca_o_original"]
    assert lugar(ABRIR + "não existe")[0][0] == 400


def test_cria_e_ja_entra_no_combate_pelo_apelido(lugar):
    assert guardar(lugar)[0] == 200
    m = lista(lugar)["Colher Voadora"]
    assert m["da_mesa"] and m["tipo"] == "constructo" and m["nd"] == "1/4" and m["pv"] == 9
    ok(lugar(("monstro_adicionar", {"quais": "2 colherzinha"})))
    assert bot.combate.monstros[-1]["de"] == "Colher Voadora" and bot.combate.monstros[-1]["bonus"] == 3
    assert "Colher Voadora" in {m["nome"] for m in Monstros(bot.RAIZ / "dados/monstros.json", lugar.arq).todos}  # ficou no arquivo
    assert json.loads(lugar.arq.read_text("utf-8"))["apelidos"] == {"Goblin": ["duende verde"]}


@pytest.mark.parametrize("campos, trecho", [
    ({"nome": "  "}, "nome"), ({"texto": "só uma frase"}, "Primeira linha"), ({"texto": TEXTO.replace("DES 17 (+3)", "")}, "DES"),
    ({"texto": TEXTO.replace("**CA:** 13", "")}, "CA"), ({"texto": TEXTO.replace("**PV:** 9 (2d6+2)", "")}, "PV"),
    ({"texto": TEXTO.replace("**ND:** 1/4", "")}, "ND"), ({"nome": "Chaleira Assombrada"}, "Já existe"), ({"nome": "Lobo = x"}, "nome"), ({"nome": "Lobo"}, "Já existe")])
def test_ficha_errada_diz_o_que_falta(lugar, campos, trecho):
    codigo, r = guardar(lugar, **campos)
    assert codigo == 400 and trecho in r["erro"], r
    assert len(bot.monstros.todos) == 335


def test_edita_o_do_livro_como_copia_da_mesa_e_volta(lugar):
    original = ok(lugar(ABRIR + "Lobo"))["texto"]
    assert guardar(lugar, antes="Lobo", nome="Lobo", texto=original.replace("CA:** 13", "CA:** 15"), apelidos="")[0] == 200
    f = ok(lugar(ABRIR + "Lobo"))
    assert "CA:** 15" in f["texto"] and f["troca_o_original"] and len(bot.monstros.todos) == 335
    ok(lugar(("monstro_apagar", {"nome": "Lobo"})))
    assert ok(lugar(ABRIR + "Lobo"))["texto"] == original


def test_renomear_leva_junto_quem_esta_na_luta(lugar):
    ok(lugar(("monstro_adicionar", {"quais": "Vapor = chaleira"})))
    assert guardar(lugar, antes="Chaleira Assombrada", nome="Bule Assombrado")[0] == 200
    assert bot.combate.monstro("Vapor")["de"] == "Bule Assombrado" and "Chaleira Assombrada" not in lista(lugar)
    assert ok(lugar("/api/monstro?nome=Vapor"))["ca"] == 13


def test_editar_guarda_o_que_a_tela_nao_mostra(lugar):
    guardar(lugar, antes="Chaleira Assombrada", nome="Chaleira Assombrada")
    m = next(m for m in bot.monstros.todos if m["nome"] == "Chaleira Assombrada")
    assert m["fonte"] == "Caderno do Mestre" and m["en"] == "Haunted Kettle" and m["apelidos"] == ["talher", "colherzinha"]


def test_apagar_so_os_da_mesa_e_nunca_no_meio_da_luta(lugar):
    assert lugar(("monstro_apagar", {"nome": "Goblin"}))[0][0] == 400
    ok(lugar(("monstro_adicionar", {"quais": "chaleira"})))
    codigo, r = lugar(("monstro_apagar", {"nome": "Chaleira Assombrada"}))[0]
    assert codigo == 400 and "combate" in r["erro"]
    ok(lugar(("combate_encerrar", {})))
    ok(lugar(("monstro_apagar", {"nome": "Chaleira Assombrada"})))
    assert "Chaleira Assombrada" not in lista(lugar)


def test_grupos(lugar):
    ok(lugar(("grupo_guardar", {"nome": "Cozinha", "quais": "2 chaleira, Capanga +2"})))
    ok(lugar(("grupo_guardar", {"nome": "cozinha", "quais": "3 lobos"})))  # mesmo nome: troca
    assert ok(lugar("/api/monstros"))["grupos"] == [{"nome": "cozinha", "quais": "3 lobos"}]
    codigo, r = lugar(("grupo_guardar", {"nome": "Outro", "quais": "bicho que não existe"}))[0]
    assert codigo == 400 and "Não achei" in r["erro"]
    guardar(lugar)  # guardar um monstro não apaga os grupos
    assert len(ok(lugar("/api/monstros"))["grupos"]) == 1
    ok(lugar(("grupo_apagar", {"nome": "Cozinha"})))
    assert ok(lugar("/api/monstros"))["grupos"] == []


def test_arquivo_estragado_nao_e_apagado_por_cima(lugar):
    lugar.arq.write_text("{quebrado", "utf-8")
    bot.monstros.usar(lugar.arq)
    codigo, r = guardar(lugar)
    assert codigo == 400 and "estragado" in r["erro"] and lugar.arq.read_text("utf-8") == "{quebrado"
