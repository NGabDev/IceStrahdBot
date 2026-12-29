"""GET /api?sala=<código>: a ordem do combate para a janelinha do Owlbear. Só leitura, com o cache que poupa o banco."""
import json
import time

import pytest

import bot
from icebot import nuvem
from icebot.banco import Banco
from test_nuvem import JOGADORA, MESTRE, clicar, toque_de, janela, mesa, servidor, usar  # noqa: F401 (mesa e servidor são fixtures)

NAO_ACHEI = {"erro": "Sala não encontrada."}


@pytest.fixture
def ver(servidor, mesa):  # noqa: F811
    """Um combate feito pelo Discord, com um monstro disfarçado, e o código da sala."""
    usar(mesa, "combate", MESTRE)
    janela(mesa, "Vulto = espectro, Capanga +2")
    codigo = {"certo": nuvem.codigo_da_sala()}

    def ir(sala=None):
        return servidor("GET", f"/api?sala={codigo['certo'] if sala is None else sala}")
    ir.codigo = codigo
    return ir


def test_do_discord_ate_a_janelinha(ver, mesa):  # noqa: F811
    assert ver()[:2] == (200, {"aberto": False})  # montado, mas sem iniciativa: não conta quem vai entrar
    clicar(mesa, toque_de("rol"))
    codigo, r, _ = ver()
    assert codigo == 200 and set(r["ordem"]) == {"Vulto", "Capanga", mesa.f.nome, mesa.g.nome} and r["vez"] is None
    clicar(mesa, toque_de("vez"))
    r = ver()[1]
    assert (r["vez"], r["depois"], r["rodada"]) == (0, 1, 1)
    assert "spectro" in mesa.banco.arquivos["dados/combate.json"][1] and "spectro" not in json.dumps(r)
    clicar(mesa, toque_de("enc"))
    assert ver()[1] == {"aberto": False}


def test_cache_de_quatro_segundos_so_no_vercel(ver):
    cab = ver()[2]
    assert cab.get_all("Cache-Control") == ["max-age=0"] and cab.get_all("Vercel-CDN-Cache-Control") == ["max-age=4"]
    assert "Set-Cookie" not in cab and "Vary" not in cab


def test_diz_ha_quanto_tempo_o_combate_mudou(ver, mesa):  # noqa: F811
    clicar(mesa, toque_de("rol"))
    assert ver()[1]["mudou_ha"] <= 5
    mesa.banco.quando["dados/combate.json"] -= 700
    assert 700 <= ver()[1]["mudou_ha"] <= 705


def test_codigo_falso_nem_chega_ao_banco(ver, monkeypatch):
    def tocou():
        raise AssertionError("montou a mesa por um código falso")
    certo = ver.codigo["certo"]
    ate, selo = certo.split(".")
    falsos = ("", "x", ate, f"{ate}.", f"{int(ate) + 9}.{selo}", f"{ate}.{'0' * 64}", certo + "0", "%C2%B2", nuvem.assinar("sala", -5),
              nuvem.assinar("sessao", 300), nuvem.assinar("entrada", 300))
    monkeypatch.setattr(nuvem, "mesa", tocou)
    for falso in falsos:
        codigo, r, cab = ver(falso)
        assert (codigo, r) == (404, NAO_ACHEI), falso
        assert cab.get_all("Cache-Control") == ["no-store"] and "Vercel-CDN-Cache-Control" not in cab


def test_codigo_trocado_tem_a_mesma_resposta_do_falso(ver):
    velho = ver.codigo["certo"]
    novo = nuvem.codigo_da_sala(True)
    assert ver(velho)[:2] == (404, NAO_ACHEI) and ver(novo)[0] == 200


def test_sem_codigo_guardado_nenhum_vale(servidor, mesa):  # noqa: F811
    assert servidor("GET", f"/api?sala={nuvem.assinar('sala', 300)}")[:2] == (404, NAO_ACHEI)


def test_banco_fora_do_ar_nao_fica_no_cache(ver, mesa, monkeypatch):  # noqa: F811
    clicar(mesa, toque_de("rol"))

    def cai(*_):
        raise OSError("senha-do-banco")
    for leitura in ("mudancas", "idade"):
        with monkeypatch.context() as m:
            m.setattr(mesa.banco, leitura, cai)
            codigo, r, cab = ver()
        assert codigo == 503 and "senha" not in json.dumps(r) and cab.get_all("Cache-Control") == ["no-store"], leitura
    assert ver()[0] == 200


def test_ler_nao_grava_nada(ver, mesa, servidor):  # noqa: F811
    clicar(mesa, toque_de("rol"))
    antes, linhas = dict(mesa.banco.arquivos), len(mesa.banco.linhas)
    for _ in range(3):
        ver()
    assert servidor("POST", f"/api?sala={ver.codigo['certo']}", b"{}")[0] == 401  # não existe rota de escrita: cai na conferência do Discord
    assert mesa.banco.arquivos == antes and len(mesa.banco.linhas) == linhas


def test_idade_no_banco_de_verdade(monkeypatch):
    b, pedidos = Banco(""), []
    monkeypatch.setattr(b, "_usar", lambda sql, dados=(), repetir=False: pedidos.append((sql, dados, repetir)) or [(42,)])
    assert b.idade("dados/combate.json") == 42
    [(sql, dados, repetir)] = pedidos
    assert "quando" in sql and sql.startswith("SELECT") and dados == ("dados/combate.json",) and repetir
    monkeypatch.setattr(b, "_usar", lambda *_, **__: [])
    assert b.idade("dados/combate.json") == 0
