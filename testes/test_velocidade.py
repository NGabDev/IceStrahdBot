"""O que deixa o bot rápido, sobretudo logo depois de acordar no Vercel. Aqui se conta trabalho feito, não segundos: relógio em teste falha à toa."""
import asyncio

import bot
from icebot.regras import normalizar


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
