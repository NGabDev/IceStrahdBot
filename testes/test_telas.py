"""A tela da /ficha, tocada como um jogador tocaria, pelo caminho do Vercel (o do PC está no fim)."""
import copy
import json
import random
import re
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock

import aiohttp
import discord
import pytest
from discord import app_commands

import bot
from celular import V2, Celular, tudo
from icebot import nuvem, regras, telas, traducao
from icebot.fichas import Ficha, normalizar
from test_cliques import intrometer, no_pc, pc  # noqa: F401 (pc é fixture)
from test_nuvem import JOGADORA, MESA, MESTRE, OUTRO, clicar, mesa, usar  # noqa: F401 (mesa é fixture)


def trocar(m, muda, chave="fichas/a.json", quando="2026-12-21T10:00:00Z"):
    """Muda a ficha inventada direto no banco."""
    versao, texto = m.banco.arquivos[chave]
    d = json.loads(texto)
    d["exportedAt"] = quando
    muda(d["character"])
    m.banco.arquivos[chave] = (versao + 1, json.dumps(d))
    return Ficha(copy.deepcopy(d))


def maga(c):
    """Conjuradora de 1º nível, com truque de ataque, magias e dois espaços."""
    c["details"]["classes"] = [{"name": "Wizard", "level": 1, "hitDie": "d6", "isStartingClass": True}]
    c["magic"] = {"spellcastingAbility": "intelligence", "spellSlots": {"level1": {"max": 2, "remaining": 2}}, "spells": [
        {"name": "Fire Bolt", "level": 0}, {"name": "Magic Missile", "level": 1, "prepared": True},
        {"name": "Burning Hands", "level": 1, "prepared": True}, {"name": "Sleep", "level": 1}]}


def so_resultado(corpo):
    e = corpo["embeds"][0]
    return e["title"], e["description"]


@pytest.fixture
def cel(mesa):  # noqa: F811
    return Celular(mesa)


# --- início --------------------------------------------------------------------
def test_inicio_mostra_o_essencial_e_so_para_quem_pediu(cel, mesa):  # noqa: F811
    r = cel._mandar(2, {"id": "1", "name": "ficha", "type": 1, "guild_id": str(MESA), "options": []})
    assert r["data"]["flags"] & 64 and mesa.f.nome in cel.texto
    for dito in ("38/38", "CA 15", "+4", "Ladino 5"):
        assert dito in cel.texto, dito
    assert not cel.publicos and "Magias" not in "".join(cel.botoes)
    assert {"Atacar", "Testar", "Resistir", "Itens", "Regras", "Ficha", "Iniciativa"} <= set(cel.botoes)


def test_toda_tela_tem_voltar(cel, mesa):  # noqa: F811
    trocar(mesa, maga)
    for nome in ("Atacar", "Testar", "Resistir", "Magias", "Itens", "Regras", "Ficha"):
        cel.abrir().tocar(nome)
        cel.tocar("Voltar")
        assert "Resistir" in cel.botoes, nome


# --- jogadas: iguais às do comando antigo ----------------------------------------
@pytest.mark.parametrize("vantagem", [0, 1, -1])
@pytest.mark.parametrize("arma,texto,mais", [("Rapier", "Rapieira", {}), ("Quarterstaff", "duas mãos", {"duas_maos": True})])
def test_ataque_igual_ao_comando(cel, mesa, vantagem, arma, texto, mais):  # noqa: F811
    random.seed(vantagem + 5)
    antigo = usar(mesa, "ataque", arma=arma, vantagem=vantagem, **mais)["data"]
    cel.abrir().tocar("Atacar")
    if vantagem:
        cel.tocar("Vantagem" if vantagem > 0 else "Desvantagem")
    random.seed(vantagem + 5)
    cel.atacar(texto)
    assert so_resultado(cel.publicos[-1]) == so_resultado(antigo) and len(cel.publicos) == 1


def test_teste_salvaguarda_morte_e_iniciativa_iguais_ao_comando(cel, mesa):  # noqa: F811
    cel.abrir().tocar("Testar")
    primeiro = cel.menus[-2]["options"][0]
    assert "Furtividade" in primeiro["label"] and "+10" in primeiro["label"]  # a melhor vem primeiro, com o bônus
    random.seed(3)
    antigo = usar(mesa, "teste", qual="p:stealth")["data"]
    random.seed(3)
    cel.escolher("Furtividade")
    assert so_resultado(cel.publicos[-1]) == so_resultado(antigo)
    for comando, opcoes, ir in (("salvaguarda", {"atributo": "wisdom"}, lambda: cel.tocar("Sabedoria")), ("morte", {}, lambda: cel.tocar("morte"))):
        random.seed(8)
        antigo = usar(mesa, comando, **opcoes)["data"]
        cel.abrir().tocar("Resistir")
        random.seed(8)
        ir()
        assert so_resultado(cel.publicos[-1]) == so_resultado(antigo)
    random.seed(9)
    antigo = usar(mesa, "iniciativa")["data"]
    cel.abrir()
    random.seed(9)
    cel.tocar("Iniciativa")
    assert so_resultado(cel.publicos[-1]) == so_resultado(antigo)


def test_todas_as_pericias_e_atributos_estao_no_menu(cel):
    cel.abrir().tocar("Testar")
    opcoes = {o["value"] for m in cel.menus for o in m["options"]}
    assert {k.replace(":", "-") for k in bot.TESTES} <= opcoes


def test_condicao_e_exaustao_valem_na_tela(cel, mesa):  # noqa: F811
    trocar(mesa, lambda c: c.update(activeConditions=["Poisoned"]))
    cel.abrir()
    assert "envenenado" in cel.texto
    cel.tocar("Atacar").atacar("Rapieira")
    assert "Desvantagem por envenenado" in cel.publicos[-1]["embeds"][0]["description"]


def test_vantagem_aparece_ligada_e_desliga_depois_da_jogada(cel):
    cel.abrir().tocar("Atacar")
    assert cel.botao("Normal")["style"] == 1 and cel.botoes["Vantagem"]["style"] == 2
    cel.tocar("Vantagem")
    assert cel.botao("Normal")["style"] == 2 and cel.botoes["Vantagem"]["style"] == 1
    cel.atacar("Rapieira")
    assert "com vantagem" in cel.publicos[-1]["embeds"][0]["description"] and cel.botao("Normal")["style"] == 1


def test_resultado_fica_na_tela_e_repetir_rola_de_novo_igual(cel):
    cel.abrir().tocar("Atacar").tocar("Desvantagem").atacar("Rapieira")
    assert "Rapieira" in cel.texto and "Dano" in cel.texto or "erra" in cel.texto
    cel.tocar("Voltar").tocar("Repetir")
    assert len(cel.publicos) == 2 and "com desvantagem" in cel.publicos[-1]["embeds"][0]["description"]


def test_secreto_nao_vai_para_a_mesa_mas_fica_no_historico(cel, mesa):  # noqa: F811
    cel.abrir().tocar("Resistir").tocar("Rolar em segredo").tocar("Destreza")
    assert not cel.publicos and "Salvaguarda de Destreza" in cel.texto
    assert mesa.banco.linhas[-1]["secreto"] is True and mesa.banco.linhas[-1]["usuario"] == JOGADORA


def test_historico_fica_no_nome_do_jogador(cel, mesa):  # noqa: F811
    cel.abrir().tocar("Atacar").atacar("Rapieira")
    linha = mesa.banco.linhas[-1]
    assert (linha["tipo"], linha["usuario"], linha["ficha"], linha["secreto"]) == ("rolagem", JOGADORA, normalizar(mesa.f.nome), False)


# --- somar ---------------------------------------------------------------------
def test_somar_furtivo_e_bencao_sem_digitar(cel):
    cel.abrir().tocar("Atacar").escolher("Ataque Furtivo", "Bênção")
    random.seed(1)
    cel.atacar("Rapieira")
    d = cel.publicos[-1]["embeds"][0]["description"]
    assert "1d4 [" in d and "3d6 [" in d
    assert not any(o.get("default") for m in cel.menus for o in m["options"])  # não fica ligado para a próxima


def test_outro_valor_abre_janela_e_entra_na_jogada(cel):
    cel.abrir().tocar("Testar").tocar("Outro valor")
    assert cel.janela and len(cel.janela["components"]) == 1
    cel.escrever(acerto="1d8 + 2").escolher("Percepção")
    assert "extra: 1d8 [" in cel.publicos[-1]["embeds"][0]["description"]


def test_outro_valor_no_ataque_soma_no_dano(cel):
    cel.abrir().tocar("Atacar").escolher("Bênção").tocar("Outro valor")
    cel.escrever(acerto="", dano="100").atacar("Rapieira")
    d = cel.publicos[-1]["embeds"][0]["description"]
    assert "1d4 [" in d and ("+ 100" in d or "erra" in d)


@pytest.mark.parametrize("ruim", ["abacaxi", "1d", "999d999", "1d4:x", "1d6+1d6+1d6+1d6"])
def test_outro_valor_errado_explica_e_nao_rola(cel, ruim):
    cel.abrir().tocar("Testar").tocar("Outro valor")
    cel.escrever(acerto=ruim)
    assert "⚠️" in cel.texto and not cel.publicos and "Voltar" in cel.botoes


def test_furia_e_furtivo_so_para_quem_tem(cel, mesa):  # noqa: F811
    trocar(mesa, lambda c: c["details"].update(classes=[{"name": "Barbarian", "level": 1}]))
    cel.abrir().tocar("Atacar")
    rotulos = [o["label"] for o in cel.menus[0]["options"]]
    assert any("Fúria" in r for r in rotulos) and not any("Furtivo" in r for r in rotulos)


# --- atacar --------------------------------------------------------------------
def test_duas_armas_leves_ganham_a_outra_mao(cel, mesa):  # noqa: F811
    trocar(mesa, lambda c: c["combat"].update(weapons=[
        {"name": "Shortsword", "damage": "1d6", "isFinesse": True, "isProficient": True, "properties": "Finesse, Light"},
        {"name": "Dagger", "damage": "1d4", "isFinesse": True, "isProficient": True, "properties": "Finesse, Light, Thrown"}]))
    cel.abrir().tocar("Atacar")
    assert "outra mão" in cel.texto
    cel.atacar("Adaga** (outra mão")
    assert "1d4 [" in cel.publicos[-1]["embeds"][0]["description"] and "+ 4" not in cel.publicos[-1]["embeds"][0]["description"].split("Dano")[-1]


def test_muitas_armas_viram_paginas(cel, mesa):  # noqa: F811
    trocar(mesa, lambda c: c["combat"].update(weapons=[{"name": f"Arma {i}", "damage": "1d6"} for i in range(14)]))
    cel.abrir().tocar("Atacar")
    assert "Arma 0" in cel.texto and "Arma 13" not in cel.texto
    cel.tocar("Próxima").tocar("Próxima").atacar("Arma 13")
    assert "Arma 13" in cel.publicos[-1]["embeds"][0]["title"] and "Arma 13" in cel.texto  # continua na mesma página


def test_sem_arma_explica(cel, mesa):  # noqa: F811
    trocar(mesa, lambda c: c["combat"].update(weapons=[]))
    cel.abrir().tocar("Atacar")
    assert "Nenhuma arma" in cel.texto and "Voltar" in cel.botoes


def test_arma_que_saiu_da_ficha_nao_ataca_com_outra(cel, mesa):  # noqa: F811
    cel.abrir().tocar("Atacar")
    trocar(mesa, lambda c: c["combat"]["weapons"].pop(0))
    cel.atacar("Rapieira")
    assert not cel.publicos and "não está mais" in cel.texto


# --- magias --------------------------------------------------------------------
def test_magia_gasta_o_espaco_antes_de_rolar_e_avisa_na_tela(cel, mesa):  # noqa: F811
    f = trocar(mesa, maga)
    cel.abrir().tocar("Magias")
    assert "●●" in cel.texto
    cel.escolher(bot.nome_da_magia("Burning Hands"))
    assert "2 de 2" in "".join(cel.botoes) and not cel.publicos  # abrir só mostra
    cel.tocar("1º")
    assert bot.painel_web.espacos_de(bot, f)[1] == (1, 2) and len(cel.publicos) == 1
    assert "CD 1" in cel.publicos[-1]["embeds"][0]["description"] and "resta 1 de 2" in cel.texto


def test_clique_duplo_na_magia_gasta_um_espaco_so(cel, mesa, monkeypatch):  # noqa: F811
    f = trocar(mesa, maga)
    cel.abrir().tocar("Magias").escolher(bot.nome_da_magia("Magic Missile"))
    nome = cel.botao("1º")["custom_id"]
    cel.clicar(nome).clicar(nome)
    assert len(cel.publicos) == 1
    telas.recentes.clear()
    mesa.banco.toques.clear()  # como se o segundo clique viesse amanhã
    cel.clicar(nome)
    assert len(cel.publicos) == 1 and bot.painel_web.espacos_de(bot, f)[1] == (1, 2) and "mudaram" in cel.texto


def test_dado_a_mais_nao_gasta_outro_espaco(cel, mesa):  # noqa: F811
    f = trocar(mesa, maga)
    cel.abrir().tocar("Magias").escolher(bot.nome_da_magia("Magic Missile")).tocar("1º").tocar("Sem gastar")
    assert len(cel.publicos) == 2 and bot.painel_web.espacos_de(bot, f)[1] == (1, 2)


def test_sem_espaco_o_botao_apaga_e_recuperar_devolve(cel, mesa):  # noqa: F811
    f = trocar(mesa, maga)
    magia = bot.nome_da_magia("Magic Missile")
    cel.abrir().tocar("Magias").escolher(magia).tocar("1º").tocar("1º")
    assert cel.botao("1º").get("disabled")
    cel.tocar("Magias").tocar("Recuperar").tocar("Devolver")
    assert bot.painel_web.espacos_de(bot, f)[1] == (1, 2)
    cel.tocar("Todos")
    assert bot.painel_web.espacos_de(bot, f)[1] == (2, 2)


def test_truque_de_ataque_igual_ao_comando_e_repete(cel, mesa):  # noqa: F811
    trocar(mesa, maga)
    random.seed(4)
    antigo = usar(mesa, "ataque", arma="Fire Bolt")["data"]
    cel.abrir().tocar("Magias").escolher(bot.nome_da_magia("Fire Bolt"))
    random.seed(4)
    cel.tocar("Usar")
    assert so_resultado(cel.publicos[-1]) == so_resultado(antigo)
    cel.tocar("Repetir")
    assert len(cel.publicos) == 2


def test_magia_de_quem_nao_tem_atributo_de_conjuracao_abre(cel, mesa):  # noqa: F811
    """Magia de raça ou talento: a ficha traz a magia e não diz com que atributo ela sai."""
    nomes = ("Fire Bolt", "Mage Hand", "Guiding Bolt", "Faerie Fire", "Magic Missile", "Burning Hands", "Cure Wounds", "Hex")
    trocar(mesa, lambda c: c.update(magic={"spellcastingAbility": None, "spells": [{"name": n, "level": 1, "prepared": True} for n in nomes]}))
    for n in nomes:
        cel.abrir().tocar("Magias").escolher(bot.nome_da_magia(n))
        assert bot.nome_da_magia(n) in cel.texto.split("\n")[0], n
        assert ("não diz o atributo" in cel.texto) == (n not in ("Mage Hand", "Magic Missile", "Hex")), n
        cel.tocar("Sem gastar")
    assert not cel.particulares and len(cel.publicos) == len(nomes)


def test_magia_nao_preparada_avisa(cel, mesa):  # noqa: F811
    trocar(mesa, maga)
    cel.abrir().tocar("Magias").escolher(bot.nome_da_magia("Sleep"))
    assert "não está preparada" in cel.texto


def test_atualizar_sem_mudanca_nao_devolve_os_espacos(cel, mesa, monkeypatch):  # noqa: F811
    f = trocar(mesa, maga)
    cel.abrir().tocar("Magias").escolher(bot.nome_da_magia("Magic Missile")).tocar("1º")
    bot.links.guardar(normalizar(f.nome), "https://sheet.ice5e.com/abcdefgh1234.json")

    async def baixar(url):
        return Ficha(copy.deepcopy(f.dados) | {"exportedAt": "2027-01-01T00:00:00Z"})
    monkeypatch.setattr(bot.link, "baixar", baixar)
    cel.abrir().tocar("Ficha").tocar("Atualizar")
    assert "Nada mudou" in cel.texto
    assert "●○" in cel.tocar("Voltar").tocar("Magias").texto


# --- itens, regras e ficha ---------------------------------------------------------
def test_itens_por_paginas_e_descricao(cel, mesa):  # noqa: F811
    trocar(mesa, lambda c: c["equipment"].update(items=[{"name": f"Coisa {i}", "quantity": 1, "weight": 1, "description": f"Texto {i}"} for i in range(30)]))
    cel.abrir().tocar("Itens")
    assert "7 po" in cel.texto and "Coisa 0" in cel.texto and "Coisa 29" not in cel.texto
    cel.tocar("Próxima").tocar("Próxima").escolher("Coisa 29")
    assert "Texto 29" in cel.texto


def test_itens_com_o_mesmo_nome_nao_se_confundem(cel, mesa):  # noqa: F811
    trocar(mesa, lambda c: c["equipment"].update(items=[{"name": "Bolsa", "description": d} for d in ("vazia", "cheia")]))
    cel.abrir().tocar("Itens")
    valores = [o["value"] for o in cel.menus[0]["options"]]
    assert "cheia" in cel.clicar(cel.menus[0]["custom_id"], [valores[1]]).texto


def test_regra_por_menu_e_por_janela(cel, mesa):  # noqa: F811
    cel.abrir().tocar("Regras").escolher("Agarrar")
    assert "garrar" in cel.texto and mesa.banco.linhas[-1]["tipo"] == "consulta" and not cel.publicos
    cel.tocar("Mostrar")
    assert "garrar" in cel.publicos[-1]["embeds"][0]["title"]
    cel.tocar("Regras").tocar("Procurar").escrever(busca="bola de fogo")
    assert "Fireball" in cel.texto
    cel.tocar("Regras").tocar("Procurar").escrever(busca="strahd")
    assert "Não encontrei" in cel.texto and "Voltar" in cel.botoes


def test_regra_comprida_tem_continuacao(cel):
    i = max(range(len(bot.regras.entradas)), key=lambda n: len(bot.regras.entradas[n]["texto"]))
    inteiro = bot.regras.entradas[i]["texto"]
    cel.abrir().tocar("Regras")
    menu = cel.menus[0]["custom_id"]
    visto = cel.clicar(menu, [f"r.{i}.0"]).texto
    while "Próxima ▶" in cel.botoes and not cel.botoes["Próxima ▶"].get("disabled"):
        visto += cel.tocar("Próxima").texto
    assert all(linha in visto for linha in inteiro.split("\n") if linha.strip())


def test_ficha_conferir_e_link(cel, mesa, monkeypatch):  # noqa: F811
    cel.abrir().tocar("Ficha")
    assert "Furtividade" in cel.texto and "Destreza" in cel.texto
    assert "Não achei nada a corrigir" in cel.tocar("Conferir").texto
    cel.tocar("Ficha").tocar("Atualizar")
    assert "Link de dados" in cel.texto  # sem link: ensina
    monkeypatch.setattr(bot.link, "baixar", AsyncMock(return_value=Ficha(copy.deepcopy(mesa.f.dados) | {"exportedAt": "2027-01-01T00:00:00Z"})))
    cel.tocar("Colar").escrever(endereco="https://sheet.ice5e.com/abcdefgh1234.json")
    assert "abcdefgh1234" in mesa.banco.arquivos["dados/links.json"][1] and "abcdefgh1234" not in cel.dito()
    assert "Nada mudou" in cel.texto


def test_ice5e_fora_do_ar_continua_a_ficha_anterior(cel, mesa, monkeypatch):  # noqa: F811
    cel.abrir()
    bot.links.guardar(normalizar(mesa.f.nome), "https://sheet.ice5e.com/abcdefgh1234.json")
    monkeypatch.setattr(bot.link, "baixar", AsyncMock(side_effect=bot.link.ErroDeLink("O Ice5e não respondeu.")))
    cel.tocar("Ficha").tocar("Atualizar")
    assert "não respondeu" in cel.texto and "Continuo com a ficha de" in cel.texto and mesa.f.nome in cel.texto


# --- quem pode -----------------------------------------------------------------
def test_sem_ficha_diz_o_que_fazer_e_as_regras_funcionam(mesa):  # noqa: F811
    c = Celular(mesa, quem=999).abrir()
    assert "Mestre" in c.texto and "Atacar" not in c.botoes
    assert "garrar" in c.tocar("Regras").escolher("Agarrar").texto
    c.tocar("Regras").tocar("Voltar")
    assert "Mestre" in c.texto


def test_botao_de_outra_pessoa_usa_a_ficha_de_quem_tocou(cel, mesa):  # noqa: F811
    cel.abrir().tocar("Atacar")
    outro = Celular(mesa, quem=OUTRO)
    outro.pecas = cel.pecas
    outro.atacar("Rapieira")
    assert mesa.g.nome in outro.publicos[-1]["embeds"][0]["title"] and mesa.f.nome not in outro.dito()


def test_mestre_joga_por_um_personagem_e_o_codigo_nao_vale_para_jogador(mesa):  # noqa: F811
    m = Celular(mesa, quem=MESTRE).abrir()
    m.escolher(mesa.g.nome).tocar("Atacar").atacar("Rapieira")
    assert mesa.g.nome in m.publicos[-1]["embeds"][0]["title"] and mesa.banco.linhas[-1]["ficha"] == normalizar(mesa.g.nome)
    intruso = Celular(mesa, quem=JOGADORA)
    intruso.pecas = m.pecas
    intruso.atacar("Rapieira")
    assert mesa.f.nome in intruso.publicos[-1]["embeds"][0]["title"] and mesa.g.nome not in json.dumps(intruso.publicos)


def test_outro_servidor_nao_ve_nada(cel, mesa):  # noqa: F811
    cel.abrir()
    fora = Celular(mesa, servidor=555)
    fora.pecas = cel.pecas
    fora.tocar("Atacar")
    assert mesa.f.nome not in json.dumps(fora.particulares + fora.publicos, ensure_ascii=False) and "Rapieira" not in fora.dito()


@pytest.mark.parametrize("ruim", ["f:", "f:x", "f:ir:n0....:zzz", "f:atk:n0....:", "f:cas:n0....:a.b.c.d", "f:tes:n0....:p-voar", "f:ir:zz:atk.0",
                                  "f:ir:n0....:atk.-5", "f:ir:n0....:atk.abc", "f:ir:n0....:r.999999.0", "f:rep:n0....:ini", "f:esp:n0....:9.9", "f:nada:n0....:ini",
                                  "f:sal:n0....:sorte", "f:ir:n0.oXX_YY...:atk.0", "f:pub:n0....:²"])
def test_botao_estranho_nunca_quebra(cel, ruim):
    cel.abrir().clicar(ruim)
    assert "Algo deu errado" not in cel.dito() and not cel.publicos


# --- vida, vez e tempo -------------------------------------------------------------
def test_com_zero_pv_a_morte_vem_no_alto(cel, mesa):  # noqa: F811
    assert not any("morte" in b for b in cel.abrir().botoes)
    trocar(mesa, lambda c: c["combat"]["hitPoints"].update(current=0))
    cel.abrir()
    assert "morte" in next(iter(cel.botoes)) and cel.botao("morte")["style"] == 4
    cel.tocar("morte")
    assert "contra a morte" in cel.publicos[-1]["embeds"][0]["title"]


def test_avisa_que_e_a_sua_vez(cel, mesa):  # noqa: F811
    cel.abrir()
    assert "sua vez" not in cel.texto
    bot.combate.abrir([normalizar(mesa.f.nome)])
    bot.rolar_combate()
    bot.combate.vez = f"j:{normalizar(mesa.f.nome)}"
    bot.combate.gravar()
    assert "sua vez" in cel.abrir().texto


def test_painel_de_ontem_funciona_em_outra_copia(cel, mesa, tmp_path):  # noqa: F811
    cel.abrir().tocar("Atacar")
    outra = nuvem.Mesa(mesa.banco, tmp_path / "outra", guild_id=0)
    outra.enviados = mesa.enviados
    try:
        cel.mesa = outra
        assert len(cel.atacar("Rapieira").publicos) == 1
    finally:
        outra.fechar()


def test_dois_gastam_ao_mesmo_tempo_e_ninguem_perde(cel, mesa):  # noqa: F811
    f = trocar(mesa, maga)
    cel.abrir().tocar("Magias").escolher(bot.nome_da_magia("Magic Missile"))
    ler, uma = mesa.banco.mudancas, []

    def intruso(versoes):  # outra cópia grava logo depois da leitura desta
        lido = ler(versoes)
        if not uma:
            uma.append(1)
            versao, texto = mesa.banco.arquivos.get("dados/combate.json", (0, '{"gastos": {}}'))
            d = json.loads(texto)
            d["gastos"]["outra pessoa"] = {"versao": "x", "restam": {"1": 0}}
            mesa.banco.arquivos["dados/combate.json"] = (versao + 1, json.dumps(d))
        return lido
    mesa.banco.mudancas = intruso
    cel.tocar("1º")
    gastos = json.loads(mesa.banco.arquivos["dados/combate.json"][1])["gastos"]
    assert set(gastos) == {"outra pessoa", normalizar(f.nome)} and len(cel.publicos) == 1 and "instante" not in cel.dito()


@pytest.fixture
def devagar(mesa, monkeypatch):  # noqa: F811
    ler = mesa.banco.mudancas

    def lento(versoes):
        time.sleep(0.3)
        return ler(versoes)

    def ligar():
        monkeypatch.setattr(mesa.banco, "mudancas", lento)
        monkeypatch.setattr(nuvem, "PACIENCIA", 0.05)
    return ligar


def test_banco_dormindo_a_tela_troca_sozinha(cel, mesa, devagar):  # noqa: F811
    cel.abrir()
    devagar()
    assert "Rapieira" in cel.tocar("Atacar").texto
    cel.atacar("Rapieira")
    assert len(cel.publicos) == 1 and "Dano" in cel.texto or "erra" in cel.texto
    assert all(p.get("flags", 0) & V2 for _, p in mesa.enviados if p and p.get("components"))
    cel.tocar("Voltar").tocar("Regras").tocar("Procurar").escrever(busca="agarrar")  # a janela não espera; a resposta dela, sim
    assert "Agarra" in cel.texto and not cel.particulares
    cel.pecas = []
    assert mesa.f.nome in cel.abrir().texto
    assert mesa.enviados[-1][1]["flags"] == 32768  # sem isto o Discord recusa a tela


def test_janelas_abrem_sem_esperar_o_banco(cel, mesa, monkeypatch):  # noqa: F811
    cel.abrir().tocar("Regras")
    monkeypatch.setattr(mesa.banco, "mudancas", lambda v: (_ for _ in ()).throw(OSError("dormindo")))
    assert cel.tocar("Procurar").janela
    mesa.cliente.guild_id_da_mesa = 0  # cópia recém-acordada, que ainda não sabe de que mesa é
    assert cel.tocar("Procurar").janela


def cai(erro, *trechos):
    """A rede de mentira, recusando os caminhos que têm um destes trechos."""
    boa = nuvem.AsyncWebhookAdapter.request

    async def rede(self, rota, *a, **k):
        if any(t in f"{rota.method} {rota.path}" for t in trechos):
            raise erro
        return await boa(self, rota, *a, **k)
    return rede


RECUSAS = [discord.HTTPException(SimpleNamespace(status=403, reason="x"), "sem permissão"), aiohttp.ClientConnectionError("caiu"), TimeoutError()]


@pytest.mark.parametrize("erro", RECUSAS, ids=["recusou", "rede", "demorou"])
def test_se_a_resposta_falhar_a_jogada_vai_direto_ao_canal(cel, mesa, monkeypatch, erro):  # noqa: F811
    cel.abrir().tocar("Resistir")
    monkeypatch.setattr(nuvem.AsyncWebhookAdapter, "request", cai(erro, "POST /webhooks"))
    cel.tocar("Força")
    assert "Salvaguarda de Força" in cel.texto and "não consegui" not in cel.texto and len(cel.publicos) == 1 and not cel.particulares
    assert mesa.enviados[-1][0] == "/channels/{channel_id}/messages"


@pytest.mark.parametrize("erro", RECUSAS, ids=["recusou", "rede", "demorou"])
def test_resultado_nao_se_perde_se_o_canal_recusar(cel, mesa, monkeypatch, erro):  # noqa: F811
    async def recusa(*a, **k):
        raise erro
    cel.abrir().tocar("Resistir")
    monkeypatch.setattr(nuvem.AsyncWebhookAdapter, "request", cai(erro, "POST /webhooks"))
    monkeypatch.setattr(mesa.cliente.http, "request", recusa)
    cel.tocar("Força")
    assert "Salvaguarda de Força" in cel.texto and "não consegui mostrar" in cel.texto and not cel.particulares
    assert "Não apareceu" in mesa.banco.linhas[-1]["titulo"] and mesa.banco.linhas[-1]["texto"] == mesa.banco.linhas[-2]["texto"]
    cel.tocar("Voltar").tocar("Regras").escolher("Agarrar").tocar("Mostrar")
    assert "não consegui mostrar" in cel.texto.lower() and "jogada valeu" not in cel.texto and "Não apareceu" not in mesa.banco.linhas[-1]["titulo"]


@pytest.mark.parametrize("canal", [True, False])
def test_discord_recusa_ate_a_primeira_resposta(cel, mesa, monkeypatch, canal):  # noqa: F811
    """Passou dos 3 segundos: a tela não muda, e a magia gastou. A jogada aparece no canal ou fica marcada no histórico."""
    trocar(mesa, maga)
    cel.abrir().tocar("Magias").escolher(bot.nome_da_magia("Magic Missile"))
    erro = discord.NotFound(SimpleNamespace(status=404, reason="x"), {"code": 10062, "message": "Unknown interaction"})
    monkeypatch.setattr(nuvem.AsyncWebhookAdapter, "request", cai(erro, "/callback", "/webhooks"))
    if not canal:
        async def recusa(*a, **k):
            raise erro
        monkeypatch.setattr(mesa.cliente.http, "request", recusa)
    cel.tocar("1º")
    assert len(cel.publicos) == canal and ("Não apareceu" in mesa.banco.linhas[-1]["titulo"]) == (not canal)


# --- registro antigo ----------------------------------------------------------------
@pytest.mark.parametrize("sub", ["ver", "analisar", "atualizar"])
def test_ficha_do_registro_antigo_continua_respondendo(mesa, sub):  # noqa: F811
    r = usar(mesa, f"ficha {sub}")
    assert r["data"]["flags"] == 64 and "Algo deu errado" not in json.dumps(r, ensure_ascii=False)


def test_ficha_e_um_comando_so():
    arvore = bot.Arvore(discord.Client(intents=discord.Intents.none()))
    bot.registrar(arvore)
    ficha = arvore.get_command("ficha")
    assert isinstance(ficha, app_commands.Command) and not ficha.parameters


# --- no bot do PC -----------------------------------------------------------------
def test_clique_no_pc_nao_depende_da_memoria(pc):
    it = no_pc("f:sal:n0....:dexterity")
    it.response.edit_message.assert_awaited_once()
    assert "Salvaguarda de Destreza" in it.followup.send.call_args.kwargs["embed"].title


# --- o que a regra permite somar ------------------------------------------------------
def test_cada_tela_so_oferece_o_que_a_regra_permite(cel, mesa):  # noqa: F811
    """Bênção: ataque e salvaguarda. Orientação: teste de atributo. Furtivo e Fúria: dano. (PDF 220, 249 e 126)"""
    trocar(mesa, lambda c: c["details"].update(classes=[{"name": "Barbarian", "level": 1}, {"name": "Rogue", "level": 3}]))

    def ofertas(tela):
        cel.abrir().tocar(tela)
        return [o["label"] for o in cel.menus[0]["options"]]
    assert ofertas("Atacar") == ["Bênção (1d4)", "Inspiração Bárdica (1d6)", "Ataque Furtivo (2d6)", "Fúria (+2)"]
    assert ofertas("Testar") == ["Orientação (1d4)", "Inspiração Bárdica (1d6)"]
    assert ofertas("Resistir") == ["Bênção (1d4)", "Inspiração Bárdica (1d6)"]


def test_bencao_entra_no_acerto_e_nunca_no_dano(cel):
    cel.abrir().tocar("Atacar").escolher("Bênção")
    random.seed(1)
    cel.atacar("Rapieira")
    acerto, _, dano = cel.publicos[-1]["embeds"][0]["description"].partition("**Dano")
    assert "1d4 [" in acerto and dano and "1d4 [" not in dano


def test_condicao_no_inicio_abre_a_explicacao_em_um_toque(cel, mesa):  # noqa: F811
    trocar(mesa, lambda c: (c.update(activeConditions=["Poisoned"]), c["combat"].update(exhaustion=1)))
    assert "nvenenad" in cel.abrir().tocar("Envenenado").texto and "desvantagem" in cel.texto
    assert "xaustão" in cel.abrir().tocar("Exaustão").texto


def test_nome_com_mencao_nao_avisa_ninguem(cel, mesa):  # noqa: F811
    trocar(mesa, lambda c: c["equipment"].update(items=[{"name": "@everyone <@1>"}]))
    cel.abrir().tocar("Itens")  # o celular de mentira confere as menções desligadas em toda tela
    assert "@everyone" in cel.texto


def test_magia_de_ataque_com_nivel_nao_sai_de_graca_pela_tela_de_atacar(cel, mesa):  # noqa: F811
    """Tocar em Atacar ao lado de Raio Guia rolava sem gastar espaço, e ninguém percebia."""
    def muda(c):
        maga(c)
        c["magic"]["spells"].append({"name": "Guiding Bolt", "level": 1, "prepared": True})
    f = trocar(mesa, muda)
    cel.abrir().tocar("Atacar").atacar(bot.nome_da_magia("Fire Bolt"))
    assert len(cel.publicos) == 1  # truque não gasta nada: ataca direto
    cel.atacar(bot.nome_da_magia("Guiding Bolt"))
    assert len(cel.publicos) == 1 and "2 de 2" in cel.botao("1º")["label"]
    cel.tocar("1º")
    assert len(cel.publicos) == 2 and bot.painel_web.espacos_de(bot, f)[1] == (1, 2)


def test_secreto_esquecido_ligado_fica_a_vista_em_toda_tela(cel, mesa):  # noqa: F811
    trocar(mesa, maga)
    cel.abrir().tocar("Resistir").tocar("Rolar em segredo").tocar("Voltar")
    assert "Em segredo, só" in cel.texto and "Em segredo" in cel.botoes
    cel.tocar("Magias")
    assert "Em segredo, só" in cel.texto
    cel.escolher(bot.nome_da_magia("Sleep")).tocar("Em segredo").tocar("Sem gastar")
    assert "Em segredo, só" not in cel.texto and len(cel.publicos) == 1


def test_da_tela_de_dentro_da_para_ir_ao_inicio(cel, mesa):  # noqa: F811
    trocar(mesa, maga)
    cel.abrir().tocar("Magias").escolher(bot.nome_da_magia("Sleep")).tocar("Início")
    assert "Resistir" in cel.botoes
    cel.tocar("Ficha").tocar("Conferir").tocar("Início")
    assert "Resistir" in cel.botoes


def test_iniciativa_pelo_mestre_vale_no_combate_uma_vez_so(mesa):  # noqa: F811
    usar(mesa, "combate", MESTRE)
    cel = Celular(mesa, MESTRE).abrir()
    cel.escolher(mesa.f.nome)
    antes = len(mesa.banco.linhas)
    intrometer(mesa)
    cel.tocar("Iniciativa")
    assert "passou a valer" in cel.texto and len(cel.publicos) == 1
    assert len(mesa.banco.linhas) == antes + 1  # a corrida perdida não deixa uma rolagem fantasma no histórico
    d = json.loads(mesa.banco.arquivos["dados/combate.json"][1])
    assert f"# {d['rolados'][normalizar(mesa.f.nome)][0]}\n" in cel.publicos[0]["embeds"][0]["description"]


def test_personagem_que_saiu_da_mesa_nao_vira_o_do_mestre(mesa):  # noqa: F811
    banco = mesa.banco
    banco.arquivos["dados/vinculos.json"] = (2, json.dumps(json.loads(banco.arquivos["dados/vinculos.json"][1]) | {str(MESTRE): normalizar(mesa.f.nome)}))
    cel = Celular(mesa, MESTRE).abrir()
    cel.clicar("f:sal:n0..abcdef..:strength")
    assert not cel.publicos and "não está mais na mesa" in cel.texto


# --- magia num espaço maior ------------------------------------------------------
def maga_forte(c):
    """Conjuradora de 5º nível, com espaços de 1º a 3º."""
    maga(c)
    c["details"]["classes"][0] |= {"name": "Warlock", "level": 5}
    c["magic"]["spellSlots"] = {f"level{n}": {"max": 2, "remaining": 2} for n in (1, 2, 3)}
    c["magic"]["spells"] += [{"name": n, "level": nivel, "prepared": True} for n, nivel in
                             (("Eldritch Blast", 0), ("Scorching Ray", 2), ("Melf's Acid Arrow", 2), ("Bless", 1), ("Guiding Bolt", 1), ("Flame Strike", 1))]


def test_missil_num_espaco_maior_rola_todos_os_dardos(cel, mesa):  # noqa: F811
    trocar(mesa, maga_forte)
    cel.abrir().tocar("Magias").escolher("Mísseis Mágicos").tocar("Usar 3º")
    titulo, texto = so_resultado(cel.publicos[-1])
    assert "(3º nível)" in titulo and "5 dardos: " in texto and texto.count(" + ") == 4
    assert "some o que" not in cel.texto and "Falta rolar" not in cel.texto and "1 de 2" in cel.texto
    cel.abrir().tocar("Magias").escolher("Mísseis Mágicos").tocar("Sem gastar")
    assert "3 dardos: " in so_resultado(cel.publicos[-1])[1]


def test_falhou_e_passou_na_tela_da_ficha(cel, mesa):  # noqa: F811
    trocar(mesa, maga_forte)
    cel.abrir().tocar("Magias").escolher("Mãos Flamejantes").tocar("Usar 2º")
    assert "Falhou: " in cel.texto and "Passou: " in cel.texto and "4d6" in cel.texto


def test_o_outro_dado_da_magia_sai_no_nivel_que_foi_usado(cel, mesa):  # noqa: F811
    trocar(mesa, maga_forte)
    nome = bot.nome_da_magia("Melf's Acid Arrow")
    cel.abrir().tocar("Magias").escolher(nome).tocar("Usar 3º")
    assert any("3d4" in b for b in cel.botoes), list(cel.botoes)
    gastos = cel.texto.count("○")
    cel.tocar(next(b for b in cel.botoes if "3d4" in b))
    titulo, texto = so_resultado(cel.publicos[-1])
    assert "(3º nível)" in titulo and "3d4" in texto and cel.texto.count("○") == gastos


def test_raios_e_feixes_saem_todos_num_toque(cel, mesa):  # noqa: F811
    trocar(mesa, maga_forte)
    cel.abrir().tocar("Magias").escolher(bot.nome_da_magia("Scorching Ray")).tocar("Usar 3º")
    assert so_resultado(cel.publicos[-1])[1].count("**Ataque:") == 4
    cel.abrir().tocar("Magias").escolher(bot.nome_da_magia("Eldritch Blast")).tocar("Usar")
    texto = so_resultado(cel.publicos[-1])[1]
    assert texto.count("**Ataque:") == 2 and "2º feixe" in texto and "Ataque de novo" not in texto


@pytest.mark.parametrize("nome, dito", [("Flame Strike", "some o que a regra"), ("Bless", "veja na regra")])
def test_o_que_o_leitor_nao_sabe_continua_com_aviso(cel, mesa, nome, dito):  # noqa: F811
    trocar(mesa, maga_forte)
    cel.abrir().tocar("Magias").escolher(bot.nome_da_magia(nome)).tocar("Usar 2º")
    assert dito in cel.texto


# --- o que o Mestre marcou -------------------------------------------------------
def marcar(mesa, **o_que):  # noqa: F811
    """Como o painel do Mestre faz, fora ou dentro de uma luta."""
    chave = normalizar(mesa.f.nome)
    bot.combate.ferido(chave, mesa.f.versao)
    for qual, nivel in o_que.items():
        bot.combate.condicao_de_jogador(chave, qual, nivel)


def test_condicao_posta_pelo_mestre_aparece_na_ficha_do_jogador(cel, mesa):  # noqa: F811
    marcar(mesa, stunned=1, restrained=1)
    cel.abrir()
    assert "Você está: **impedido, atordoado**" in cel.texto and {"Atordoado", "Impedido"} <= set(cel.botoes)
    cel.tocar("Resistir")
    assert "**Força e Destreza** · atordoado: falha automaticamente" in cel.texto
    assert "**Destreza** · desvantagem: impedido" in cel.texto and "**Sabedoria**" not in cel.texto


def test_exaustao_posta_pelo_mestre_corta_o_pv_maximo(cel, mesa):  # noqa: F811
    marcar(mesa, exhaustion=4)
    cel.abrir()
    assert "**19/19** PV" in cel.texto and "exaustão 4" in cel.texto and "Exaustão" in cel.botoes
    marcar(mesa, exhaustion=3)
    assert "**Todos** · desvantagem: exaustão" in cel.abrir().tocar("Resistir").texto
    cel.tocar("morte")
    assert "exaustão" in cel.publicos[-1]["embeds"][0]["description"]  # a do Mestre vale também contra a morte


# --- 0 PV ------------------------------------------------------------------------
def dado(monkeypatch, valor):
    monkeypatch.setattr(bot, "rolar_d20", lambda bonus, *_, **__: SimpleNamespace(
        total=valor + bonus, detalhe=f"d20 [{valor}]", critico=valor == 20, falha_critica=valor == 1))


def test_zero_pv_conta_os_testes_contra_a_morte_fora_do_combate(cel, mesa, monkeypatch):  # noqa: F811
    trocar(mesa, lambda c: c["combat"]["hitPoints"].update(current=0))
    cel.abrir()
    assert "Você está inconsciente: na sua vez, toque em **Contra a morte**" in cel.texto
    assert "Sucessos ○○○ 0 de 3 · Falhas ○○○ 0 de 3" in cel.texto
    dado(monkeypatch, 12)
    cel.tocar("morte")
    assert "Sucessos ●○○ 1 de 3 · Falhas ○○○ 0 de 3" in cel.texto
    dado(monkeypatch, 1)
    cel.tocar("morte")
    assert "Sucessos ●○○ 1 de 3 · Falhas ●●○ 2 de 3" in cel.texto
    assert "Sucessos ●○○ 1 de 3 · Falhas ●●○ 2 de 3" in cel.abrir().texto  # ficou guardado
    assert "Atacar" in cel.botoes and list(cel.botoes).index("Contra a morte") < list(cel.botoes).index("Atacar")
    dado(monkeypatch, 5)
    cel.tocar("morte")
    assert "Três falhas" in cel.texto and "Contra a morte" not in cel.botoes


def test_estavel_e_vinte_natural(cel, mesa, monkeypatch):  # noqa: F811
    trocar(mesa, lambda c: c["combat"]["hitPoints"].update(current=0))
    dado(monkeypatch, 15)
    cel.abrir().tocar("morte").tocar("morte").tocar("morte")
    assert "Você está estável" in cel.texto and "Contra a morte" not in cel.botoes
    bot.combate.marcar_morte(normalizar(mesa.f.nome), [0, 0])
    dado(monkeypatch, 20)
    cel.abrir().tocar("morte")
    assert "**1/38** PV" in cel.texto and "inconsciente" not in cel.texto.split("Contra")[0].split("teste contra")[0]
    assert "**1/38** PV" in cel.abrir().texto


def test_quem_esta_de_pe_nao_marca_teste_contra_a_morte(cel, mesa, monkeypatch):  # noqa: F811
    dado(monkeypatch, 12)
    cel.abrir().tocar("Resistir").tocar("morte")
    assert "Marcado" not in cel.texto and not bot.combate.feridos


# --- PV com data -----------------------------------------------------------------
def test_pv_da_ficha_diz_de_quando_e_deixa_atualizar(cel, mesa):  # noqa: F811
    cel.abrir()
    assert f"PV da ficha de {bot.hora(mesa.f.exportada)}" in cel.texto and "Atualizar" not in cel.botoes
    bot.links.guardar(normalizar(mesa.f.nome), "https://sheet.ice5e.com/abcdefgh1234.json")
    assert "Atualizar" in cel.abrir().botoes
    bot.combate.ferido(normalizar(mesa.f.nome), mesa.f.versao)
    bot.combate.mudar_pv(normalizar(mesa.f.nome), 9)
    assert "**9/38** PV" in cel.abrir().texto and "PV da ficha de" not in cel.texto  # este número é da mesa


# --- fúria e furtivo só onde a regra deixa -----------------------------------------
ARMAS = [{"name": "Rapier", "damage": "1d8", "isFinesse": True, "isProficient": True, "properties": "Finesse"},
         {"name": "Longbow", "damage": "1d8", "isRanged": True, "isProficient": True, "properties": "Two-Handed"},
         {"name": "Greataxe", "damage": "1d12", "isProficient": True, "properties": "Heavy, Two-Handed"}]


@pytest.mark.parametrize("forca, arma, furtivo, furia", [
    (10, "Rapieira", True, False), (18, "Rapieira", True, True), (18, "Arco Longo", True, False), (18, "Machado Grande", False, True)])
def test_furia_e_furtivo_so_entram_na_arma_certa(cel, mesa, monkeypatch, forca, arma, furtivo, furia):  # noqa: F811
    def muda(c):
        c["details"].update(classes=[{"name": "Barbarian", "level": 1}, {"name": "Rogue", "level": 3}])
        c["attributes"]["strength"]["score"], c["attributes"]["dexterity"]["score"] = forca, 14
        c["combat"].update(weapons=ARMAS)
    trocar(mesa, muda)
    dado(monkeypatch, 10)
    nome = next(traducao.item(a["name"]) for a in ARMAS if {"Rapieira": "Rapier", "Arco Longo": "Longbow", "Machado Grande": "Greataxe"}[arma] == a["name"])
    cel.abrir().tocar("Atacar").escolher("Ataque Furtivo", "Fúria").atacar(nome)
    dano = cel.publicos[-1]["embeds"][0]["description"].partition("**Dano")[2]
    assert ("2d6 [" in dano) is furtivo and ("Ataque Furtivo não entrou" in cel.texto) is not furtivo
    assert ("Fúria não entrou" in cel.texto) is not furia
    assert ("acuidade" in cel.texto) is not furtivo and "não entrou" not in cel.publicos[-1]["embeds"][0]["description"]


def test_furtivo_e_furia_nao_sao_oferecidos_na_magia(cel, mesa):  # noqa: F811
    trocar(mesa, lambda c: (maga(c), c["details"]["classes"].append({"name": "Rogue", "level": 3})))
    cel.abrir().tocar("Magias").escolher(bot.nome_da_magia("Fire Bolt"))
    assert not any("Furtivo" in o["label"] for m in cel.menus for o in m["options"])
    cel.abrir().tocar("Atacar").escolher("Ataque Furtivo").atacar(bot.nome_da_magia("Fire Bolt"))
    assert "2d6 [" not in cel.publicos[-1]["embeds"][0]["description"] and "Ataque Furtivo não entrou" in cel.texto


# --- repetir -----------------------------------------------------------------------
def test_repetir_leva_vantagem_e_bencao_e_diz_isso_antes(cel):
    cel.abrir().tocar("Atacar").escolher("Ataque Furtivo", "Bênção", "Inspiração").tocar("Vantagem").atacar("Rapieira")
    assert "Repetir a última: Rapieira, com vantagem e Bênção" in cel.texto
    cel.tocar("Repetir")
    d = cel.publicos[-1]["embeds"][0]["description"]
    assert "1d4 [" in d and "3d6 [" not in d and "1d8 [" not in d.partition("**Dano")[0] and "com vantagem" in d
    assert "Repetir a última: Rapieira, com vantagem e Bênção" in cel.texto


def test_repetir_nao_leva_valor_digitado(cel):
    cel.abrir().tocar("Testar").tocar("Outro valor")
    cel.escrever(acerto="100").escolher("Percepção")
    assert "extra: 100" in cel.publicos[-1]["embeds"][0]["description"]
    cel.tocar("Repetir")
    assert len(cel.publicos) == 2 and "extra" not in cel.publicos[-1]["embeds"][0]["description"]


# --- em segredo ----------------------------------------------------------------------
def test_segredo_vale_para_uma_jogada_so(cel, mesa):  # noqa: F811
    cel.abrir().tocar("Resistir")
    assert cel.botao("Rolar em segredo")["style"] == 2
    cel.tocar("Rolar em segredo")
    assert cel.botao("Em segredo")["style"] == 1 and "só na próxima jogada" in cel.texto
    cel.tocar("Destreza")
    assert not cel.publicos and mesa.banco.linhas[-1]["secreto"] is True and "Rolar em segredo" in cel.botoes
    cel.tocar("Força")
    assert len(cel.publicos) == 1


def test_iniciativa_avisa_antes_que_todos_veem(cel, mesa):  # noqa: F811
    aviso = "A iniciativa aparece sempre para a mesa toda"
    cel.abrir().tocar("Testar")
    assert aviso not in cel.texto
    assert aviso in cel.tocar("Rolar em segredo").texto
    assert aviso in cel.tocar("Voltar").texto  # no Início, onde fica o botão
    cel.tocar("Iniciativa")
    assert len(cel.publicos) == 1 and "Em segredo" in cel.botoes  # não gastou o segredo
    cel.abrir().tocar("Testar").escolher("Orientação")
    assert aviso in cel.texto and "não entra nela" in cel.texto


# --- usar de novo ----------------------------------------------------------------------
def test_depois_de_usar_a_magia_o_botao_fica_cinza(cel, mesa):  # noqa: F811
    trocar(mesa, maga)
    cel.abrir().tocar("Magias").escolher("Mísseis Mágicos").tocar("Usar 1º")
    assert "1 de 2" in cel.texto and cel.botao("Usar de novo 1º")["style"] == 2 and not any(b.startswith("Usar 1º") for b in cel.botoes)
    cel.tocar("Usar de novo 1º")
    assert "0 de 2" in cel.texto and cel.botao("Usar de novo 1º")["disabled"]
    cel.tocar("Ler a magia")
    assert "Usar 1º (0 de 2)" in cel.botoes


# --- o texto que a pessoa lê -------------------------------------------------------------
def test_regra_sem_sobras_da_tabela(cel):
    """A base foi feita de tabelas: "Em uma linha:" e "PDF:" eram colunas. A página do livro continua no pé."""
    i = next(i for i, e in enumerate(bot.regras.entradas) if "Em uma linha:" in e["texto"])
    for texto in (cel.abrir().clicar(f"f:ir:n0....:r.{i}.0").texto, bot.painel_regra(f"#{i}").description):
        assert "Em uma linha" not in texto and "; PDF:" not in texto and "**Esquivar:** ataques contra você" in texto
    assert "Livro do Jogador: PDF" in cel.texto


def test_nenhuma_pagina_mostra_sobra_nem_perde_texto():
    for i, e in enumerate(bot.regras.entradas):
        limpo = regras.limpo(e["texto"])
        assert not re.search(r"Em uma linha:|\bPDF: ?\d", limpo), e["nome"]
        assert ";;" not in limpo and ":** ;" not in limpo and len(limpo) > 0.5 * len(e["texto"]), e["nome"]
        if "Em uma linha:" not in e["texto"] and "PDF: " not in e["texto"]:
            assert limpo == e["texto"], e["nome"]


def test_sono_diz_o_que_o_numero_e(cel, mesa):  # noqa: F811
    trocar(mesa, maga_forte)
    cel.abrir().tocar("Magias").escolher(bot.nome_da_magia("Sleep")).tocar("Usar 2º")
    _, texto = so_resultado(cel.publicos[-1])
    assert "O total é quantos PV de criaturas a magia afeta" in texto and "7d8 [" in texto and "5d8" not in texto


def test_magia_sem_dado_nao_chega_vazia_na_mesa(cel, mesa):  # noqa: F811
    trocar(mesa, lambda c: (maga(c), c["magic"]["spells"].extend([{"name": "Shield", "level": 1, "prepared": True}, {"name": "Magia Inventada", "level": 1, "prepared": True}])))
    cel.abrir().tocar("Magias").escolher(bot.nome_da_magia("Shield")).tocar("Usar 1º")
    assert "Lançou a magia" in so_resultado(cel.publicos[-1])[1] and "Abjuração" in so_resultado(cel.publicos[-1])[1]
    cel.abrir().tocar("Magias").escolher("Magia Inventada").tocar("Usar 1º")
    assert so_resultado(cel.publicos[-1])[1] == "Lançou a magia."


# --- outro valor, nomes repetidos e fichas estranhas --------------------------------------
def test_outro_valor_reabre_quantas_vezes_quiser_e_guarda_a_bencao(cel):
    cel.abrir().tocar("Resistir").escolher("Bênção").tocar("Outro valor")
    assert cel.janela  # fechou sem escrever: o mesmo botão abre de novo, e a Bênção continua
    cel.tocar("Outro valor")
    cel.escrever(acerto="2")
    assert cel.botao("Outro: 2")["style"] == 1
    cel.tocar("Outro: 2")
    assert cel.janela["components"][0]["components"][0]["value"] == "2"
    cel.escrever(acerto="3").tocar("Destreza")
    d = cel.publicos[-1]["embeds"][0]["description"]
    assert "1d4 [" in d and "+ 3" in d and "Outro valor" in cel.botoes


def test_outro_valor_vazio_tira_o_que_estava(cel):
    cel.abrir().tocar("Resistir").tocar("Outro valor").escrever(acerto="50").tocar("Outro: 50").escrever(acerto="").tocar("Destreza")
    assert "50" not in cel.publicos[-1]["embeds"][0]["description"]


def test_mexer_no_menu_nao_apaga_o_valor_digitado(cel):
    cel.abrir().tocar("Resistir").tocar("Outro valor").escrever(acerto="50").escolher("Bênção")
    assert "Outro: 50" in cel.botoes


@pytest.mark.parametrize("atributo, botao", [("Destreza", "Repetir: Destreza"), ("Inteligência", "Repetir: INT"), ("Constituição", "Repetir: CON")])
def test_repetir_com_nome_curto_do_atributo(cel, atributo, botao):
    cel.abrir().tocar("Resistir").tocar(atributo)
    assert botao in cel.botoes and f"Repetir a última: Salvaguarda de {atributo}" in cel.texto


def test_arma_com_nome_de_magia_e_a_arma(cel, mesa):  # noqa: F811
    trocar(mesa, lambda c: (maga(c), c["combat"].update(weapons=[{"name": "Fire Bolt", "damage": "1d4", "damageType": "Piercing", "isProficient": True},
                                                                 {"name": "Magic Missile", "damage": "1d6", "damageType": "Piercing"}])))
    cel.abrir().tocar("Atacar")
    assert cel.texto.count("Dano 1d4") == 1 and cel.texto.count("Dano 1d10") == 1  # as duas estão na lista
    assert "Abrir magia" not in cel.botoes
    cel.clicar(next(p["accessory"]["custom_id"] for p in tudo(cel.pecas) if p["type"] == 9 and "Dano 1d4" in p["components"][0]["content"]))
    assert "1d4 [" in cel.texto or "erra" in cel.texto
    cel.clicar(next(p["accessory"]["custom_id"] for p in tudo(cel.pecas) if p["type"] == 9 and "Dano 1d10" in p["components"][0]["content"]))
    assert "1d10 [" in cel.texto or "2d10 [" in cel.texto or "erra" in cel.texto


def test_duas_armas_de_mesmo_nome_e_bonus_diferente(cel, mesa, monkeypatch):  # noqa: F811
    espada = {"name": "Longsword", "damage": "1d8", "isProficient": True, "damageType": "Slashing"}
    trocar(mesa, lambda c: c["combat"].update(weapons=[espada, espada | {"magicBonus": 2}, dict(espada)]))
    cel.abrir().tocar("Atacar")
    linhas = [p for p in tudo(cel.pecas) if p["type"] == 9]
    assert len(linhas) == 2  # a cópia idêntica não aparece de novo
    dado(monkeypatch, 10)
    totais = [int(re.search(r"Ataque: (\d+)", so_resultado(cel.clicar(p["accessory"]["custom_id"]).publicos[-1])[1])[1]) for p in linhas]
    assert totais[1] == totais[0] + 2


def test_espaco_negativo_vale_zero(cel, mesa):  # noqa: F811
    trocar(mesa, lambda c: (maga(c), c["magic"]["spellSlots"]["level1"].update(remaining=-3)))
    cel.abrir().tocar("Magias")
    assert "○○ 0 de 2" in cel.texto and "-3" not in cel.dito()


def test_nome_de_botao_cabe_sempre(cel, mesa):  # noqa: F811
    trocar(mesa, maga_forte)
    cheio = "v1.bifrmo1d4+1d4_2d8+1d10.abcdef.999.cas~abcdef.0.9.a~vbrmxxxxxxxxxxxxxxxxxxx"
    assert telas._ESTADO.fullmatch(cheio)
    for alvo in ("m.%s.3.9" % telas.codigo("Magic Missile"), "atk.0", "tes", "res", "ini", "mag"):
        cel.abrir().clicar(f"f:ir:{cheio}:{alvo}")  # o celular de teste recusa nome acima de 100
        assert "Algo deu errado" not in cel.dito()


@pytest.mark.parametrize("nivel", [0, -1, 21, 999, 10 ** 9])
def test_nivel_absurdo_e_recusado_no_ensaio(mesa, nivel):  # noqa: F811
    d = copy.deepcopy(mesa.f.dados)
    d["character"]["details"]["classes"][0]["level"] = nivel
    with pytest.raises(bot.ErroDeFicha):
        bot.ensaiar(Ficha(d))


@pytest.mark.parametrize("nivel", [-1, 10, 10 ** 80])
def test_nivel_de_magia_absurdo_e_recusado_no_ensaio(mesa, nivel):  # noqa: F811
    d = copy.deepcopy(mesa.f.dados)
    maga(d["character"])
    bot.ensaiar(Ficha(copy.deepcopy(d)))
    d["character"]["magic"]["spells"][1]["level"] = nivel
    with pytest.raises(bot.ErroDeFicha, match="Magic Missile"):
        bot.ensaiar(Ficha(d))
