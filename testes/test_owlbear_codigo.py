"""O código da sala do Owlbear: criar, conferir, trocar, e o que ele não abre."""
import json
import re
import time

import pytest

import bot
from icebot import nuvem, sala
from icebot.fichas import ErroDeFicha
from test_nuvem import JOGADORA, MESTRE, TOKEN, mesa, servidor, usar  # noqa: F401
from test_painel_nuvem import SITE, entrar, web  # noqa: F401 (web é fixture)

FORMATO = re.compile(r"\d{10}\.[0-9a-f]{64}")


@pytest.fixture(autouse=True)
def com_token(monkeypatch):
    monkeypatch.setenv("DISCORD_TOKEN", TOKEN)


def pedir_codigo(m, **k):
    r = usar(m, "mestre owlbear", MESTRE, **k)
    assert r["data"]["flags"] == 64  # só o Mestre vê
    return FORMATO.search(r["data"]["content"])[0]


# --- criar e trocar --------------------------------------------------------------
def test_o_mestre_ve_sempre_o_mesmo_codigo(mesa):  # noqa: F811
    codigo = pedir_codigo(mesa)
    assert pedir_codigo(mesa) == codigo and json.loads(mesa.banco.arquivos["dados/sala.json"][1]) == {"codigo": codigo}
    dias = (int(codigo.split(".")[0]) - time.time()) / 86400
    assert 179 < dias <= 180


def test_trocar_faz_outro_mesmo_no_mesmo_segundo(mesa, monkeypatch):  # noqa: F811
    monkeypatch.setattr(nuvem.time, "time", lambda agora=time.time(): agora)
    codigos = [pedir_codigo(mesa), pedir_codigo(mesa, trocar=True), pedir_codigo(mesa, trocar=True)]
    assert len(set(codigos)) == 3 and pedir_codigo(mesa) == codigos[-1]


def test_vencido_ganha_outro_ao_pedir(mesa):  # noqa: F811
    usar(mesa, "ajuda")
    bot.sala.guardar(nuvem.assinar("sala", -5))
    assert nuvem.vale("sala", pedir_codigo(mesa))


def test_arquivo_estragado_nao_derruba(tmp_path):
    for ruim in ("", "{", "[]", '{"codigo": 5}', '{"outro": "x"}'):
        (tmp_path / "s.json").write_text(ruim, "utf-8")
        assert sala.Sala(tmp_path / "s.json").codigo == ""
    assert sala.Sala(tmp_path / "nao_existe.json").codigo == ""


def test_jogador_nao_ve_nem_troca(mesa):  # noqa: F811
    codigo = pedir_codigo(mesa)
    r = json.dumps(usar(mesa, "mestre owlbear", JOGADORA, trocar=True), ensure_ascii=False)
    assert "Só o Mestre" in r and codigo not in r and pedir_codigo(mesa) == codigo


def test_o_codigo_nao_fica_no_historico(mesa):  # noqa: F811
    codigos = [pedir_codigo(mesa), pedir_codigo(mesa, trocar=True)]
    assert "Owlbear" in mesa.banco.linhas[-1]["titulo"]
    assert not [c for c in codigos if c in json.dumps(mesa.banco.linhas)]


def test_no_bot_do_pc_explica_em_vez_de_dar_um_codigo_que_nao_serve():
    with pytest.raises(ErroDeFicha, match="internet"):
        bot.codigo_da_sala()


# --- o que ele não abre -----------------------------------------------------------
def test_o_codigo_da_sala_nao_abre_a_mesa(web, mesa):  # noqa: F811
    codigo = pedir_codigo(mesa)
    assert web.servidor("POST", "/api?entrar", json.dumps({"chave": codigo}).encode(), **SITE)[0] == 401
    web.biscoito["Cookie"] = f"mesa={codigo}"
    for rota in sorted(nuvem.LEITURAS):
        assert web(rota)[0] == 401, rota
    assert web("comando", comando_="combate_montar")[0] == 401 and not bot.combate.aberto


def test_nenhum_passe_vale_pelo_outro():
    tipos = ("sala", "entrada", "sessao")
    assert [(a, b) for a in tipos for b in tipos if nuvem.vale(a, nuvem.assinar(b, 300))] == [(t, t) for t in tipos]


# --- na Mesa ----------------------------------------------------------------------
def test_a_mesa_mostra_e_troca(web, mesa):  # noqa: F811
    assert web("owlbear")[0] == 401
    entrar(web)
    assert web("owlbear") == (200, {"codigo": "", "ate": ""})  # abrir a tela não cria nada
    assert "dados/sala.json" not in mesa.banco.arquivos
    assert web("comando", comando_="owlbear")[0] == 200
    codigo, r = web("owlbear")
    assert FORMATO.fullmatch(r["codigo"]) and re.fullmatch(r"\d\d/\d\d/\d{4}", r["ate"]) and r["codigo"] == pedir_codigo(mesa)
    assert web("comando", {"trocar": True}, "owlbear")[0] == 200
    assert web("owlbear")[1]["codigo"] == pedir_codigo(mesa) != r["codigo"]


def test_a_mesa_nao_mostra_codigo_vencido(web, mesa):  # noqa: F811
    entrar(web)
    web("estado")
    bot.sala.guardar(nuvem.assinar("sala", -5))
    assert web("owlbear")[1] == {"codigo": "", "ate": ""}


# --- guardado e copiado -------------------------------------------------------------
def test_vai_na_copia_de_seguranca_e_nunca_para_o_github(tmp_path):
    from ferramentas.copiar_mesa import juntar
    (tmp_path / "dados").mkdir()
    (tmp_path / "dados/sala.json").write_text('{"codigo": "x"}', "utf-8")
    assert juntar(tmp_path, "777")["arquivos"]["dados/sala.json"] == '{"codigo": "x"}'
    assert nuvem.CAMINHO.fullmatch("dados/sala.json")
    assert "dados/sala.json" in (bot.RAIZ / ".gitignore").read_text("utf-8").split()
    assert "dados/sala*" in (bot.RAIZ / ".vercelignore").read_text("utf-8").split()
