"""A tela do /combate no Discord: o Mestre monta, rola e passa a vez tocando. Os toques vão pelo caminho do Vercel."""
import json
import re
import threading
from types import SimpleNamespace

import pytest

import bot
from icebot import nuvem
from icebot.fichas import Ficha, normalizar
from celular import Celular, conferir_limites, tudo
from test_bot import dados_ficha
from test_cliques import intrometer, no_pc, pc  # noqa: F401 (pc é fixture)
from test_nuvem import JOGADORA, MESTRE, OUTRO, clicar, mesa, pedido, usar  # noqa: F401 (mesa é fixture)


@pytest.fixture
def grupo(mesa):  # noqa: F811
    usar(mesa, "ajuda")
    for quem, nome in ((OUTRO, "Bia"), (22, "Caio")):
        bot.arquivo.salvar(Ficha(dados_ficha(nome)))
        bot.arquivo.vincular(quem, nome)
    return mesa


@pytest.fixture
def cel(grupo):
    return Celular(grupo, MESTRE).abrir("combate")


def guardado(m):
    return json.loads(m.banco.arquivos["dados/combate.json"][1])


def por(cel, texto):
    return cel.tocar("Escrever monstros" if "Escrever monstros" in cel.botoes else "Monstros").escrever(quais=texto)


def lutar(cel, monkeypatch, totais=(20, 15, 10, 5), monstros="Capanga +2"):
    """Combate rolado, com os números escolhidos. A ordem fica: a da ficha, Bia, Caio, monstro."""
    fila = iter(totais)
    monkeypatch.setattr(bot, "rolar_d20", lambda *a, **k: type("R", (), {"total": next(fila), "detalhe": "x"})())
    if monstros:
        por(cel, monstros)
    cel.tocar("Rolar iniciativa")
    cel.publicos.clear()
    return cel


# --- montar ----------------------------------------------------------------------
def test_abre_com_todos_e_so_o_mestre_ve(grupo):
    r = usar(grupo, "combate", MESTRE)
    assert r["data"]["flags"] == nuvem.TELA_V2 | 64
    conferir_limites(r["data"]["components"])
    cel = Celular(grupo, MESTRE).abrir("combate")
    assert "Desfazer" not in cel.botoes  # não há o que desfazer
    assert "Jogadores: 3 de 3" in cel.texto and all(n in cel.texto for n in (grupo.f.nome, "Bia", "Caio"))
    assert {"Escrever monstros", "Rolar iniciativa"} <= set(cel.botoes) and "Próximo" not in cel.botoes


def test_grupo_pronto_entra_e_rola_em_tres_toques(grupo):
    bot.monstros.guardar_grupo("Emboscada na estrada", "3 lobos, Vulto = vampiro")
    cel = Celular(grupo, MESTRE).abrir("combate")
    cel.escolher("Emboscada")
    assert "3 lobos" in cel.texto and "Vulto (é Vampiro" in cel.texto and not cel.publicos  # montar não avisa a mesa
    cel.tocar("Rolar iniciativa")
    assert len(cel.publicos) == 1 and "ampiro" not in json.dumps(cel.publicos, ensure_ascii=False)
    assert guardado(grupo)["rolado"] and "ampiro" not in json.dumps(grupo.banco.linhas, ensure_ascii=False)


def test_o_mesmo_grupo_num_toque_repetido_nao_entra_duas_vezes(grupo):
    bot.monstros.guardar_grupo("Lobos", "3 lobos")
    cel = Celular(grupo, MESTRE).abrir("combate")
    menu = next(m for m in cel.menus if any(o["label"] == "Lobos" for o in m["options"]))
    valor = next(o["value"] for o in menu["options"] if o["label"] == "Lobos")
    cel.clicar(menu["custom_id"], [valor]).clicar(menu["custom_id"], [valor])
    assert [m["nome"] for m in guardado(grupo)["monstros"]] == ["3 lobos"] and "mudaram" in cel.texto
    cel.escolher("Lobos")  # de propósito, pela tela nova, entra outro
    assert len(guardado(grupo)["monstros"]) == 2


def test_grupo_apagado_ou_que_nao_da_mais_explica(grupo):
    bot.monstros.guardar_grupo("Velho", "bicho que não existe")
    cel = Celular(grupo, MESTRE).abrir("combate")
    cel.escolher("Velho")
    assert "Não achei" in cel.texto and not guardado(grupo)["monstros"]
    menu = next(m for m in cel.menus if any(o["label"] == "Velho" for o in m["options"]))
    bot.monstros.apagar_grupo("Velho")
    assert "não existe mais" in cel.clicar(menu["custom_id"], [menu["options"][0]["value"]]).texto


def test_sem_grupo_guardado_nao_ha_menu_de_grupo(cel):
    assert not any("grupo" in (m.get("placeholder") or "").lower() for m in cel.menus)


def test_escolher_quem_joga_hoje(cel, grupo):
    menu = next(m for m in cel.menus if any(o["label"] == "Bia" for o in m["options"]))
    assert all(o.get("default") for o in menu["options"]) and menu["min_values"] == 0
    cel.escolher("Bia")
    assert guardado(grupo)["jogadores"] == ["bia"] and "Jogadores: 1 de 3" in cel.texto and not cel.publicos


def test_quem_nao_cabe_no_menu_nao_e_tirado_por_ele(mesa):  # noqa: F811
    usar(mesa, "ajuda")
    for i in range(26):
        bot.arquivo.salvar(Ficha(dados_ficha(f"Pessoa {i:02}")))
        bot.arquivo.vincular(100 + i, f"Pessoa {i:02}")
    cel = Celular(mesa, MESTRE).abrir("combate")
    menu = max(cel.menus, key=lambda m: len(m["options"]))
    assert len(menu["options"]) == 25 and "28 de 28" in cel.texto
    cel.clicar(menu["custom_id"], [menu["options"][0]["value"]])
    assert len(guardado(mesa)["jogadores"]) == 4 and "4 de 28" in cel.texto  # o escolhido e os três que o menu não mostra


def test_escrever_monstros_e_o_erro_devolve_o_que_foi_escrito(cel, grupo):
    por(cel, "3 lobos, Vulto = vampiro")
    assert [m["nome"] for m in guardado(grupo)["monstros"]] == ["3 lobos", "Vulto"] and not cel.publicos and not cel.particulares
    por(cel, "lobo, xyzabc")
    assert "Não achei" in cel.texto and "lobo, xyzabc" in cel.texto and len(guardado(grupo)["monstros"]) == 2


def test_tirar_um_monstro(cel, grupo):
    por(cel, "Capanga +2, Coisa +1")
    cel.escolher("Capanga")
    assert [m["nome"] for m in guardado(grupo)["monstros"]] == ["Coisa"]
    assert "saída de Capanga" in cel.texto  # o que o Desfazer desfaz
    cel.tocar("Desfazer")
    assert {m["nome"] for m in guardado(grupo)["monstros"]} == {"Capanga", "Coisa"} and "Desfeito" in cel.texto


def test_rolar_sem_ninguem_explica(cel, grupo):
    menu = next(m for m in cel.menus if any(o["label"] == "Bia" for o in m["options"]))
    cel.clicar(menu["custom_id"], [])
    cel.tocar("Rolar iniciativa")
    assert "Ninguém no combate" in cel.texto and not cel.publicos and not guardado(grupo)["rolado"]


# --- durante ---------------------------------------------------------------------
def test_a_ordem_aparece_e_comecar_da_a_vez_ao_primeiro(cel, grupo, monkeypatch):
    lutar(cel, monkeypatch)
    onde = [cel.texto.index(n) for n in (grupo.f.nome, "Bia", "Caio", "Capanga")]
    assert onde == sorted(onde) and "Próximo" not in cel.botoes
    cel.tocar("Começar")
    assert guardado(grupo)["vez"] == f"j:{normalizar(grupo.f.nome)}" and guardado(grupo)["rodada"] == 1
    assert "Rodada 1" in cel.texto and len(cel.publicos) == 1 and grupo.f.nome in json.dumps(cel.publicos, ensure_ascii=False)
    destacados = [n for n, p in cel.botoes.items() if p["style"] != 2]
    assert destacados == ["Próximo"], destacados


def test_proximo_e_voltar(cel, grupo, monkeypatch):
    lutar(cel, monkeypatch).tocar("Começar").tocar("Próximo")
    assert guardado(grupo)["vez"] == "j:bia" and len(cel.publicos) == 2
    cel.tocar("Voltar a vez")
    assert guardado(grupo)["vez"].startswith("j:") and guardado(grupo)["vez"] != "j:bia" and len(cel.publicos) == 3  # a mesa sabe de quem é a vez de novo
    cel.tocar("Voltar a vez")
    assert "começo do combate" in cel.texto and guardado(grupo)["rodada"] == 1


def test_dois_toques_no_proximo_passam_uma_vez_so(cel, grupo, monkeypatch):
    lutar(cel, monkeypatch).tocar("Começar")
    nome = cel.botao("Próximo")["custom_id"]
    cel.clicar(nome).clicar(nome)
    assert guardado(grupo)["vez"] == "j:bia" and len(cel.publicos) == 2 and "já tinha" in cel.texto
    cel.tocar("Próximo")  # a tela que veio no segundo toque já está certa
    assert guardado(grupo)["vez"] == "j:caio"


def test_dois_proximos_no_mesmo_instante_em_duas_copias(cel, grupo, monkeypatch, tmp_path):
    lutar(cel, monkeypatch).tocar("Começar")
    nome, grupo.banco.trava = cel.botao("Próximo")["custom_id"], threading.Lock()
    ler, juntos = grupo.banco.mudancas, threading.Barrier(2, timeout=5)
    vezes = []

    def lido(versoes):
        r = ler(versoes)
        if len(vezes) < 2:
            vezes.append(1)
            juntos.wait()
        return r
    monkeypatch.setattr(grupo.banco, "mudancas", lido)
    pedir = lambda: grupo.atender(pedido(3, {"custom_id": nome, "component_type": 2}, MESTRE, message=cel.mensagem))  # noqa: E731
    fios = [threading.Thread(target=pedir) for _ in range(2)]
    [f.start() for f in fios]
    [f.join(20) for f in fios]
    assert guardado(grupo)["vez"] == "j:bia"


def test_painel_de_ontem_nao_passa_a_vez_de_ninguem(cel, grupo, monkeypatch):
    lutar(cel, monkeypatch).tocar("Começar")
    velhos = {n: cel.botao(n)["custom_id"] for n in ("Próximo", "Voltar a vez")}
    cel.tocar("Próximo").tocar("Próximo")
    antes, ditos = guardado(grupo), len(cel.publicos)
    for nome in velhos.values():
        assert "já tinha" in cel.clicar(nome).texto
    assert guardado(grupo) == antes and len(cel.publicos) == ditos


def test_dar_a_vez(cel, grupo, monkeypatch):
    lutar(cel, monkeypatch).tocar("Começar").escolher("Capanga")
    assert guardado(grupo)["vez"] == "m:Capanga" and len(cel.publicos) == 2


def test_empate_e_resolvido_num_toque(cel, grupo, monkeypatch):
    lutar(cel, monkeypatch, (20, 15, 15, 5))
    assert "Empate" in cel.texto and cel.texto.index("Bia") < cel.texto.index("Caio")
    assert list(cel.botoes).index("Começar") < list(cel.botoes).index("Bia")  # o empate não muda o lugar do botão mais tocado
    cel.tocar("Caio")
    ordem = [o["quem"] for o in bot.ordem_do_combate()]
    assert ordem.index("j:caio") < ordem.index("j:bia") and "Empate" not in cel.texto


def test_empate_de_muitos_vira_menu(cel, grupo, monkeypatch):
    lutar(cel, monkeypatch, (9,) * 9, "A +1, B +1, C +1, D +1, E +1")
    menu = next(m for m in cel.menus if "primeiro" in (m.get("placeholder") or ""))
    assert len(menu["options"]) == 8
    cel.clicar(menu["custom_id"], [menu["options"][-1]["value"]])
    assert bot.ordem_do_combate()[0]["nome"] == "E"


def test_empate_nao_incomoda_depois_da_primeira_rodada(cel, grupo, monkeypatch):
    lutar(cel, monkeypatch, (20, 15, 15, 5)).tocar("Começar")
    for _ in range(4):
        cel.tocar("Próximo")
    assert guardado(grupo)["rodada"] == 2 and "Empate" not in cel.texto


def test_quem_caiu_e_quem_esta_com_zero(cel, grupo, monkeypatch):
    lutar(cel, monkeypatch)
    bot.combate.monstro("Capanga")["pv"] = [0]
    bot.combate.ferido("bia")["pv"] = 0
    bot.combate.gravar()
    cel.tocar("Começar")
    assert re.search(r"~~.*Capanga.*~~", cel.texto) and re.search(r"Bia.*0 PV", cel.texto)


def test_monstro_no_meio_da_luta_rola_so_ele_e_a_mesa_ve(cel, grupo, monkeypatch):
    lutar(cel, monkeypatch, (20, 15, 10, 5, 12)).tocar("Começar")
    antes, _ = guardado(grupo)["rolados"], cel.publicos.clear()
    por(cel, "Vulto = vampiro")
    assert guardado(grupo)["rolados"] == antes and next(m for m in guardado(grupo)["monstros"] if m["nome"] == "Vulto")["total"] == 12
    assert len(cel.publicos) == 1 and "Vulto" in str(cel.publicos) and "ampiro" not in str(cel.publicos)
    assert guardado(grupo)["vez"] == f"j:{normalizar(grupo.f.nome)}"


def test_quem_chega_atrasado_ganha_o_botao_de_rolar(cel, grupo, monkeypatch):
    menu = next(m for m in cel.menus if any(o["label"] == "Bia" for o in m["options"]))
    cel.clicar(menu["custom_id"], [o["value"] for o in menu["options"] if o["label"] != "Caio"])
    lutar(cel, monkeypatch, (20, 15, 5, 11)).tocar("Começar").tocar("Quem está na luta")
    menu = next(m for m in cel.menus if any(o["label"] == "Bia" for o in m["options"]))
    cel.clicar(menu["custom_id"], [o["value"] for o in menu["options"]])
    assert "falta rolar" in cel.texto
    cel.publicos.clear()
    nome = cel.botao("Rolar quem falta")["custom_id"]
    cel.clicar(nome)
    assert guardado(grupo)["rolados"]["caio"][0] == 11 and guardado(grupo)["rolados"]["bia"][0] == 15 and len(cel.publicos) == 1
    cel.clicar(nome)  # o segundo toque não manda a ordem de novo
    assert len(cel.publicos) == 1 and "Rolar quem falta" not in cel.botoes


def test_tirar_quem_tem_a_vez_passa_para_o_seguinte(cel, grupo, monkeypatch):
    lutar(cel, monkeypatch, (20, 15, 10, 25)).tocar("Começar")
    assert guardado(grupo)["vez"] == "m:Capanga"
    menu = next(m for m in cel.tocar("Quem está na luta").menus if "Tirar" in m["placeholder"])
    cel.clicar(menu["custom_id"], [menu["options"][0]["value"]])
    assert guardado(grupo)["vez"] == f"j:{normalizar(grupo.f.nome)}" and not guardado(grupo)["monstros"]
    assert f"Vez de {grupo.f.nome}" in cel.tocar("Voltar").texto


def test_desfazer_diz_o_que_desfaz_e_dois_toques_desfazem_um(cel, grupo, monkeypatch):
    lutar(cel, monkeypatch, (20, 15, 10, 5, 4), "Capanga +2, Coisa +1").tocar("Começar")
    for nome in ("Capanga", "Coisa"):
        bot.combate.remover(nome)
    cel.tocar("Próximo")
    assert "saída de Coisa" in cel.texto
    nome = cel.botao("Desfazer")["custom_id"]
    cel.clicar(nome).clicar(nome)
    assert [m["nome"] for m in guardado(grupo)["monstros"]] == ["Coisa"] and "saída de Capanga" in cel.texto


def test_encerrar_pergunta_antes_e_da_para_voltar_atras(cel, grupo, monkeypatch):
    lutar(cel, monkeypatch).tocar("Começar").tocar("Encerrar")
    assert guardado(grupo)["aberto"] and "PV e condições" in cel.texto
    cel.tocar("Encerrar agora")
    assert not guardado(grupo)["aberto"] and "encerrado" in cel.texto
    cel.tocar("Desfazer")
    assert guardado(grupo)["aberto"] and guardado(grupo)["vez"] and "Rodada 1" in cel.texto


def test_montar_outro_depois_de_encerrar(cel, grupo, monkeypatch):
    lutar(cel, monkeypatch).tocar("Encerrar").tocar("Encerrar agora").tocar("Montar outro")
    assert guardado(grupo)["aberto"] and not guardado(grupo)["monstros"] and "Jogadores: 3 de 3" in cel.texto


def test_confirmacao_de_ontem_nao_encerra_o_combate_de_hoje(cel, grupo, monkeypatch):
    lutar(cel, monkeypatch).tocar("Começar")
    velho = cel.tocar("Encerrar").botao("Encerrar agora")["custom_id"]
    cel.tocar("Voltar").tocar("Próximo")
    cel.clicar(velho)
    assert guardado(grupo)["aberto"] and "Encerrar agora" in cel.botoes  # pergunta outra vez


def test_igual_ao_que_a_mesa_mostra(cel, grupo, monkeypatch):
    lutar(cel, monkeypatch).tocar("Começar")
    grupo.painel("comando", {}, json.dumps({"comando": "combate_vez", "campos": {"passo": 1}}).encode())
    cel.abrir("combate")
    assert "Vez de Bia" in cel.texto and "Rodada 1" in cel.texto


# --- quem não pode, telas velhas e quedas ------------------------------------------
def test_jogador_que_toca_recebe_um_nao(cel, grupo, monkeypatch):
    lutar(cel, monkeypatch).tocar("Começar")
    antes = guardado(grupo)
    outro = Celular(grupo, JOGADORA)
    for nome in ("Próximo", "Encerrar", "Monstros"):
        outro.clicar(cel.botao(nome)["custom_id"])
    assert guardado(grupo) == antes and len(outro.particulares) == 3 and "Só o Mestre" in outro.dito() and not outro.pecas


@pytest.mark.parametrize("nome", ["vez", "rolar", "adicionar", "encerrar", "jogadores", "tirar"])
def test_botao_do_painel_antigo_abre_a_tela_nova_e_nao_faz_nada(cel, grupo, monkeypatch, nome):
    lutar(cel, monkeypatch).tocar("Começar")
    antes = guardado(grupo)
    r = clicar(grupo, nome, 3 if nome in ("jogadores", "tirar") else 2, ["Capanga"] if nome in ("jogadores", "tirar") else ())
    assert r["type"] == 7 and r["data"]["flags"] & nuvem.TELA_V2 and not r["data"].get("content") and not r["data"].get("embeds")
    assert "embeds" in r["data"]  # sem apagar o quadro antigo, o Discord recusa a tela nova
    conferir_limites(r["data"]["components"])
    assert guardado(grupo) == antes


@pytest.mark.parametrize("nome", ["c:", "c:xx::", "c:pro", "c:tir:zz:nada", "c:vez::", "c:gru::", "c:emp::ffffff", "c:ir::xx"])
def test_nome_estragado_mostra_a_tela_e_nada_muda(cel, grupo, monkeypatch, nome):
    lutar(cel, monkeypatch).tocar("Começar")
    antes = guardado(grupo)
    cel.clicar(nome, ["x"])
    assert guardado(grupo) == antes and {"Próximo", "Voltar"} & set(cel.botoes) and "Algo deu errado" not in cel.dito()


def test_toque_com_o_combate_ja_encerrado(cel, grupo, monkeypatch):
    lutar(cel, monkeypatch).tocar("Começar")
    nomes = [cel.botao(n)["custom_id"] for n in ("Próximo", "Encerrar", "Quem está na luta")]
    bot.combate.encerrar(bot.versoes())
    for nome in nomes:
        assert "Montar" in "".join(cel.clicar(nome).botoes) and not guardado(grupo)["aberto"]


def test_mesa_cheia_cabe_em_todas_as_telas(grupo, monkeypatch):
    for i in range(24):
        bot.arquivo.salvar(Ficha(dados_ficha(f"Pessoa de nome bem comprido {'*_~' * 9} {i:02}")))
        bot.arquivo.vincular(100 + i, f"Pessoa de nome bem comprido {'*_~' * 9} {i:02}")
    bot.monstros.guardar_grupo("g" * 60, "lobo")
    cel = Celular(grupo, MESTRE).abrir("combate")
    for lote in range(2):
        por(cel, ", ".join(f"Inimigo {'_x*~' * 12}{lote}{i} +1" for i in range(10)))
    cel.tocar("Rolar iniciativa").tocar("Começar").tocar("Próximo").tocar("Quem está na luta").tocar("Voltar").tocar("Encerrar")


def test_banco_que_nao_grava_nao_passa_a_vez(cel, grupo, monkeypatch):
    lutar(cel, monkeypatch).tocar("Começar")
    antes, ditos = guardado(grupo), len(cel.publicos)

    def caiu(*a):
        raise OSError("senha-do-banco")
    with monkeypatch.context() as m:
        m.setattr(grupo.banco, "gravar", caiu)
        cel.tocar("Próximo")
    assert guardado(grupo) == antes and len(cel.publicos) == ditos and "senha" not in cel.dito()
    cel.tocar("Próximo")
    assert guardado(grupo)["vez"] == "j:bia"


def test_monstro_que_outra_copia_pos_no_mesmo_instante_nao_some(cel, grupo):
    cel.tocar("Escrever monstros")
    intrometer(grupo)
    cel.escrever(quais="Capanga +2")
    assert {m["nome"] for m in guardado(grupo)["monstros"]} == {"De outra cópia", "Capanga"}


# --- no PC -------------------------------------------------------------------------
def test_no_pc_a_tela_funciona_e_o_mesmo_botao_so_vale_uma_vez(pc, monkeypatch):  # noqa: F811
    bot.combate.abrir(["ana"])
    bot.combate.adicionar([("Capanga", 2, "sem ficha")])
    it = no_pc("c:ir::", mestre=True)
    tela = it.response.edit_message.call_args.kwargs["view"].to_components()
    rolar = next(p["custom_id"] for p in tudo(tela) if p.get("label") == "Rolar iniciativa")
    it = no_pc(rolar, mestre=True)
    assert bot.combate.rolado and it.followup.send.await_count == 1
    comecar = next(p["custom_id"] for p in tudo(it.response.edit_message.call_args.kwargs["view"].to_components()) if p.get("label") == "Começar")
    no_pc(comecar, mestre=True)
    vez = bot.combate.vez
    no_pc(comecar, mestre=True)
    assert vez and bot.combate.vez == vez
    it = no_pc(comecar)
    assert "Só o Mestre" in it.response.send_message.call_args.args[0]


def test_aviso_que_nao_chega_a_mesa_e_dito_ao_mestre(pc, monkeypatch):  # noqa: F811
    bot.combate.abrir(["ana"])
    bot.rolar_combate()
    nome = next(p["custom_id"] for p in tudo(bot.tela_combate.Tela(bot).montar().to_components()) if p.get("label") == "Começar")

    async def cair(**k):
        raise OSError("rede")
    real = bot.tela_combate.clique

    async def com_queda(b, it, faltam=0):
        it.followup.send, it.channel_id = cair, 5
        it.client.get_partial_messageable = lambda _: SimpleNamespace(send=cair)
        await real(b, it, faltam)
    monkeypatch.setattr(bot.tela_combate, "clique", com_queda)
    it = no_pc(nome, mestre=True)
    ultima = [*it.response.edit_message.call_args_list, *it.edit_original_response.call_args_list][-1].kwargs["view"].to_components()
    assert bot.combate.vez == "j:ana" and "não consegui avisar a mesa" in json.dumps(ultima, ensure_ascii=False)
