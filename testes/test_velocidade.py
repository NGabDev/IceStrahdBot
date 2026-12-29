"""O que deixa o bot rápido, sobretudo logo depois de acordar no Vercel. Aqui se conta trabalho feito, não segundos: relógio em teste falha à toa."""
import asyncio
from pathlib import Path

import bot
from icebot.regras import normalizar, raiz


# --- a lista que aparece ao abrir o /regra -----------------------------------
def test_abrir_o_regra_nao_faz_busca_nenhuma(monkeypatch):
    def buscou(q):
        raise AssertionError(f"buscou {q!r} com o jogador esperando")
    monkeypatch.setattr(bot.regras, "_guardadas", buscou)
    assert len(asyncio.run(bot.completar_regra(None, ""))) == len(bot.ASSUNTOS_COMUNS)


def test_lista_pronta_nao_ficou_velha():
    """Refaz a busca de verdade. Falhou? Mudou a base, um sinônimo ou a lista do bot.py: acerte PRIMEIRAS em icebot/regras.py."""
    pagina = lambda i: bot.regras.entradas[i]["nome"]  # noqa: E731
    calculadas = {normalizar(a): pagina(bot.regras._buscar(normalizar(a))[0]) for a in bot.ASSUNTOS_COMUNS}
    assert {a: pagina(i) for a, i in bot.regras._primeiras.items()} == calculadas


def test_quem_busca_um_assunto_comum_ainda_ve_a_lista_inteira():
    assert bot.regras.buscar("agarrar", 6) == bot.regras._buscar("agarrar")[:6] and len(bot.regras.buscar("agarrar", 6)) == 6
    assert bot.regras.buscar("agarrar", 1) == bot.regras._buscar("agarrar")[:1]


# --- busca ---------------------------------------------------------------------
def test_pagina_que_nao_cita_a_consulta_e_descartada_de_uma_vez():
    pagina = {"origem": "banco", "tipo": "Regra", "_exato_junto": "cobertura\ncover"}  # sem a lista de nomes: olhar um por um daria erro
    assert bot.regras._nota(pagina, "agarrar", "_exato") == 0


def test_palavra_repetida_nao_e_refeita():
    assert raiz.cache_info().maxsize  # com limite: o bot do PC fica ligado dias, e os jogadores digitam de tudo
    antes = raiz.cache_info().hits
    assert raiz("envenenados") == raiz("envenenado") == raiz("envenenados")
    assert raiz.cache_info().hits > antes


def test_o_atalho_nao_muda_nenhum_resultado(monkeypatch):
    """A mesma busca com e sem o atalho, em perguntas da mesa, títulos e palavras pela metade."""
    perguntas = [li.split(" = ")[0] for li in (Path(__file__).parent / "perguntas.txt").read_text("utf-8").splitlines() if " = " in li and li[0] != "#"]
    consultas = {normalizar(q) for q in perguntas[::9] + [e["nome"] for e in bot.regras.entradas[::35]]
                 + [p[:n] for i, p in enumerate(perguntas[::9]) for n in [(1, 2, 3, 5, 8)[i % 5]]]} - {""}
    com = {q: bot.regras._buscar(q) for q in consultas}

    class CitaTudo(str):
        def __contains__(self, _):
            return True
    for e in bot.regras.entradas:
        for campo in ("_exato_junto", "_raiz_junto"):
            monkeypatch.setitem(e, campo, CitaTudo(e[campo]))
    assert len(consultas) > 90 and {q: bot.regras._buscar(q) for q in consultas} == com
