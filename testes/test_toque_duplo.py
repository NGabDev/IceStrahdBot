"""O dedo que bate duas vezes: os dois toques podem cair em cópias diferentes do bot, que só têm o banco em comum."""
import json
import random
import threading
import time
from types import SimpleNamespace

import discord
import pytest

import bot
from celular import Celular, tudo
from icebot import dados, nuvem, telas
from test_nuvem import MESTRE, mesa, pedido  # noqa: F401 (mesa é fixture)
from test_telas import maga, trocar


@pytest.fixture
def cel(mesa):  # noqa: F811
    trocar(mesa, maga)
    return Celular(mesa).abrir()


def outra_copia():
    """A outra cópia não sabe o que esta tem na memória."""
    telas.recentes.clear()


def test_ataque_nao_rola_duas_vezes_em_duas_copias(cel, mesa):  # noqa: F811
    nome = next(p for p in tudo(cel.tocar("Atacar").pecas) if p["type"] == 9)["accessory"]["custom_id"]
    linhas = len(mesa.banco.linhas)
    cel.clicar(nome)
    outra_copia()
    tela = cel.texto
    r = mesa.atender(pedido(3, {"custom_id": nome, "component_type": 2}, message=cel.mensagem))
    assert r == {"type": 6}  # o Discord não mostra nada, e a tela do primeiro toque continua
    assert len(cel.publicos) == 1 and len(mesa.banco.linhas) == linhas + 1 and ("Dano" in tela or "erra" in tela)


def test_contra_a_morte_marca_uma_vez_so(mesa):  # noqa: F811
    trocar(mesa, lambda c: c["combat"]["hitPoints"].update(current=0))
    c = Celular(mesa).abrir()
    nome = c.botao("Contra a morte")["custom_id"]
    random.seed(1)
    c.clicar(nome)
    antes = json.loads(mesa.banco.arquivos.get("dados/combate.json", (0, "{}"))[1])
    outra_copia()
    c.clicar(nome)
    assert json.loads(mesa.banco.arquivos.get("dados/combate.json", (0, "{}"))[1]) == antes and len(c.publicos) == 1


def test_dois_toques_juntos_so_um_pega(cel, mesa):  # noqa: F811
    nome = cel.tocar("Resistir").botao("Força")["custom_id"]
    fios = [threading.Thread(target=cel.clicar, args=(nome,)) for _ in range(6)]
    [f.start() for f in fios], [f.join() for f in fios]
    assert len([p for c, p in mesa.enviados if p and p.get("embeds")]) == 1


def test_o_botao_da_tela_nova_vale_na_hora(cel, mesa):  # noqa: F811
    cel.tocar("Resistir")
    for _ in range(4):
        cel.tocar("Força")
    assert len(cel.publicos) == 4


def test_depois_de_um_erro_o_mesmo_botao_vale(cel, mesa):  # noqa: F811
    cel.tocar("Magias").escolher(bot.nome_da_magia("Magic Missile"))
    velho = cel.botao("1º")["custom_id"]
    cel.tocar("1º").clicar(velho)  # tela antiga: avisa e não rola
    trava = cel.botao("1º")["custom_id"]
    assert trava != velho
    cel.tocar("1º")
    assert len(cel.publicos) == 2


def test_toda_jogada_troca_o_nome_dos_botoes(cel, mesa):  # noqa: F811
    """Devolver, gastar e devolver de novo: o botão volta igual, e precisa valer."""
    magia = bot.nome_da_magia("Magic Missile")
    for _ in range(3):
        cel.tocar("Magias").escolher(magia).tocar("1º").tocar("Magias").tocar("Recuperar").tocar("Devolver")
        assert "2 de 2" in cel.texto or "voltou" in cel.texto
        cel.tocar("Voltar")
    assert len(cel.publicos) == 3


def test_escolher_a_mesma_ferramenta_de_novo(mesa):  # noqa: F811
    trocar(mesa, lambda c: c.update(proficiencies={"tools": [{"display": "Smith's Tools"}]}))
    c = Celular(mesa).abrir().tocar("Testar")
    nome = next(o["label"] for m in c.menus for o in m["options"] if o["value"].startswith("f-"))
    for _ in range(3):
        c.escolher(nome)
        assert "Qual atributo" in c.texto
        c.tocar("Voltar")


def test_trocar_de_personagem_nao_repete_o_nome_do_botao(mesa):  # noqa: F811
    c = Celular(mesa, MESTRE).abrir()
    for _ in range(3):
        c.escolher(mesa.f.nome).tocar("Resistir").tocar("Força").tocar("Voltar").tocar("Trocar")
    assert len(c.publicos) == 3


def test_opcao_diferente_no_mesmo_menu_nao_e_toque_repetido(cel, mesa):  # noqa: F811
    menu = cel.tocar("Testar").menus[1]
    um, outro = [o["value"] for o in menu["options"][:2]]
    for valor in (um, um, outro):
        outra_copia()
        cel.clicar(menu["custom_id"], [valor])
    assert len(cel.publicos) == 2


def test_navegar_nao_gasta_a_trava(cel, mesa):  # noqa: F811
    nome = cel.botao("Atacar")["custom_id"]
    cel.clicar(nome).clicar(nome)
    assert not mesa.banco.toques


def test_trava_so_pelo_tempo_de_um_toque_repetido(cel, mesa):  # noqa: F811
    nome = cel.tocar("Resistir").botao("Força")["custom_id"]
    cel.clicar(nome)
    outra_copia()
    mesa.banco.toques = {k: (d, q - nuvem.TRAVA - 1) for k, (d, q) in mesa.banco.toques.items()}
    cel.clicar(nome)  # um aviso perdido não pode deixar o botão morto para sempre
    assert len(cel.publicos) == 2


def test_nova_tentativa_depois_do_conflito_usa_os_mesmos_dados(cel, mesa):  # noqa: F811
    cel.tocar("Magias").escolher(bot.nome_da_magia("Burning Hands"))
    gravar, rolados, vezes = mesa.banco.gravar, [], []
    sorteio = random.randint

    def anota(a, b):
        rolados.append((a, b))
        return sorteio(a, b)

    def intruso(arquivos, linhas=()):
        if arquivos and len(vezes) < 2:  # outra cópia grava antes, duas vezes seguidas
            vezes.append(linhas[0]["texto"])
            v, t = mesa.banco.arquivos.get("dados/combate.json", (0, '{"gastos": {}}'))
            mesa.banco.arquivos["dados/combate.json"] = (v + 1, t)
        return gravar(arquivos, linhas)
    mesa.banco.gravar, random.randint = intruso, anota
    try:
        cel.tocar("1º")
    finally:
        random.randint = sorteio
    assert len(vezes) == 2 and vezes[0] == vezes[1] == mesa.banco.linhas[-1]["texto"] and len(rolados) == 3  # 3d6, uma vez só
    assert len(cel.publicos) == 1 and vezes[0].endswith(cel.publicos[0]["embeds"][0]["description"][-20:])


def test_conflito_que_nao_acaba_explica_na_tela_e_o_botao_continua_valendo(cel, mesa):  # noqa: F811
    cel.tocar("Magias").escolher(bot.nome_da_magia("Magic Missile"))
    gravar = mesa.banco.gravar
    mesa.banco.gravar = lambda a, li=(): None if a else gravar(a, li)
    cel.tocar("1º")
    assert "mesmo instante" in cel.texto and not cel.publicos and not cel.particulares
    mesa.banco.gravar = gravar
    cel.tocar("1º")
    assert len(cel.publicos) == 1


def test_o_discord_ja_desistiu_antes_de_ler_nada_rola_e_o_toque_seguinte_vale(cel, mesa, monkeypatch):  # noqa: F811
    nome, ler, rede = cel.tocar("Resistir").botao("Força")["custom_id"], mesa.banco.tomar, nuvem.AsyncWebhookAdapter.request
    linhas = len(mesa.banco.linhas)

    def devagar(*a):
        time.sleep(0.3)
        return ler(*a)

    async def recusa(*a, **k):
        raise discord.NotFound(SimpleNamespace(status=404, reason="x"), {"code": 10062, "message": "Unknown interaction"})
    monkeypatch.setattr(mesa.banco, "tomar", devagar)
    monkeypatch.setattr(nuvem, "PACIENCIA", 0.05)
    monkeypatch.setattr(nuvem.AsyncWebhookAdapter, "request", recusa)
    cel.clicar(nome)
    assert not cel.publicos and len(mesa.banco.linhas) == linhas
    monkeypatch.setattr(nuvem.AsyncWebhookAdapter, "request", rede)
    monkeypatch.setattr(nuvem, "PACIENCIA", 2)
    outra_copia()
    cel.clicar(nome)
    assert len(cel.publicos) == 1


def test_fita_repete_os_dados_e_continua_sorteando():
    fita = dados.Fita()
    primeiros = [fita.randint(1, 20) for _ in range(5)]
    fita.de_novo()
    assert [fita.randint(1, 20) for _ in range(5)] == primeiros and 1 <= fita.randint(1, 6) <= 6
    fita.de_novo()
    assert 1 <= fita.randint(1, 4) <= 4 and fita.cairam[0][1] <= 4  # a conta mudou: a partir daí, dado novo


def test_nome_da_trava():
    assert telas.toque({"data": {"custom_id": "f:ir:n0....:atk"}, "message": {"id": "9"}}) is None
    assert telas.toque({"data": {"custom_id": "rolar"}, "message": {"id": "9"}}) is None
    um = telas.toque({"data": {"custom_id": "f:tes:n0....:p", "values": ["a"]}, "message": {"id": "9"}})
    assert um and um != telas.toque({"data": {"custom_id": "f:tes:n0....:p", "values": ["b"]}, "message": {"id": "9"}})
