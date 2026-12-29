"""/combate: painel do Mestre, monstros entrando e saindo no meio, e /iniciativa usando o combate montado."""
import asyncio
import json
import re
from types import SimpleNamespace
from unittest.mock import AsyncMock

import discord
import pytest

import bot
from icebot.combate import Combate
from icebot.fichas import ErroDeFicha, Ficha
from icebot.telas import codigo
from celular import conferir_limites, tudo
from test_bot import dados_ficha, interacao, mesa  # noqa: F401 (mesa é fixture)


@pytest.fixture
def grupo(mesa):  # noqa: F811
    mesa.vincular(2, "Bia")
    mesa.salvar(Ficha(dados_ficha("Sem Dono")))
    return mesa


def mestre():
    it = interacao(9, mestre=True)
    it.response.send_modal, it.response.edit_message = AsyncMock(), AsyncMock()
    it.response.is_done = lambda: False
    return it


def abrir():
    it = mestre()
    asyncio.run(bot.cmd_combate.callback(it))
    return it.response.send_message.call_args.kwargs


def usar(tipo, valores=()):
    """Toca numa peça da tela, como o Discord faria. tipo: a ação da peça; valores: os nomes escolhidos no menu."""
    it = mestre()
    it.type, it.message = discord.InteractionType.component, SimpleNamespace(id=1)
    pecas = [p for t in ("ini", "gente", "fim") for p in tudo(bot.tela_combate.Tela(bot).montar(t).to_components())]
    nome = next(p["custom_id"] for p in pecas if p.get("custom_id", "").startswith(f"c:{tipo}:"))
    it.data = {"custom_id": nome, "values": [codigo(v) for v in valores]}
    asyncio.run(bot.tela_combate.clique(bot, it))
    return it


def adicionar(texto):
    it = mestre()
    asyncio.run(bot.entrar_monstros(it, texto))
    return it


def texto_da_tela():
    view = abrir()["view"]
    return "\n".join(p["content"] for p in tudo(view.to_components()) if p["type"] == 10)


def iniciativa(**k):
    it = mestre()
    k.setdefault("quem", "combate")
    asyncio.run(bot.cmd_iniciativa.callback(it, **k))
    return it.response.send_message.call_args.kwargs["embed"].description


def linhas(texto):
    return {n: int(t) for n, t in re.findall(r"^\d+º \*\*(.+): (-?\d+)\*\*", texto, re.M)}


def publico(it):
    """O texto que a mesa inteira vê."""
    chamadas = it.response.send_message.call_args_list + it.followup.send.call_args_list
    return "\n".join(str(c.args) + "\n" + (c.kwargs["embed"].description if "embed" in c.kwargs else "") for c in chamadas if not c.kwargs.get("ephemeral"))


def test_painel_e_so_do_mestre_e_ja_vem_com_todos(grupo):
    k = abrir()
    menu = next(p for p in tudo(k["view"].to_components()) if p["type"] == 3)
    assert k["ephemeral"] and [(o["label"], o["default"]) for o in menu["options"]] == [("Ana", True), ("Bia", True)] and menu["min_values"] == 0
    assert bot.cmd_combate.default_permissions.manage_guild and bot.grupo_monstro.default_permissions.manage_guild


def test_jogador_e_barrado_mesmo_se_o_servidor_liberar_o_comando(grupo):
    it = interacao(1)
    for c in (bot.cmd_combate, bot.monstro_adicionar, bot.monstro_remover):
        with pytest.raises(bot.app_commands.MissingPermissions):
            asyncio.run(c._check_can_run(it))


def test_fluxo_completo(grupo):
    abrir()
    usar("jog", ["ana"])
    it = adicionar("3 lobos, Vulto = vampiro")
    assert publico(it) == ""  # antes de rolar, montar o combate não avisa a mesa
    texto = iniciativa()
    assert set(linhas(texto)) == {"Ana", "3 lobos", "Vulto"} and "ampiro" not in texto


def test_no_meio_do_combate_quem_ja_rolou_mantem_o_numero(grupo):
    abrir()
    adicionar("lobo")
    antes = linhas(iniciativa())
    it = adicionar("Vulto = vampiro")
    depois = linhas(publico(it))
    assert {n: t for n, t in depois.items() if n != "Vulto"} == antes and "Vulto" in depois
    assert "ampiro" not in publico(it) and "ampiro" not in str(bot.historico.ler())
    it = mestre()
    asyncio.run(bot.monstro_remover.callback(it, "LOBO"))
    assert set(linhas(publico(it))) == {"Ana", "Bia", "Vulto"}


def test_iniciativa_de_novo_nao_rola_de_novo(grupo):
    abrir()
    adicionar("lobo")
    assert linhas(iniciativa()) == linhas(iniciativa())
    assert publico(usar("dar", ["m:lobo"])).count("º") == 0


def test_jogador_que_chega_atrasado_so_ele_rola(grupo):
    abrir()
    usar("jog", ["ana"])
    antes = linhas(iniciativa())
    usar("jog", ["ana", "bia"])
    assert "Falta rolar: Bia" in texto_da_tela()
    depois = linhas(iniciativa())
    assert depois["Ana"] == antes["Ana"] and "Bia" in depois
    usar("jog", ["ana"])  # clique errado: volta com o mesmo número
    usar("jog", ["ana", "bia"])
    assert linhas(iniciativa()) == depois


def test_monstros_com_o_mesmo_nome_ganham_numero(grupo):
    abrir()
    adicionar("lobo, lobo")
    adicionar("Lobo")
    assert set(linhas(iniciativa())) == {"Ana", "Bia", "lobo", "lobo 2", "Lobo 3"}


def test_remover_pelo_menu_e_pelo_comando(grupo):
    abrir()
    adicionar("lobo, Capanga +2, Coisa +1")
    usar("tir", ["Capanga"])
    assert [m["nome"] for m in bot.combate.monstros] == ["lobo", "Coisa"]
    for ruim in ("dragão", "", "o"):  # "o" serviria para os dois
        with pytest.raises(ErroDeFicha):
            asyncio.run(bot.monstro_remover.callback(mestre(), ruim))
    assert len(bot.combate.monstros) == 2


def test_lista_do_remover_so_mostra_ao_mestre(grupo):
    abrir()
    adicionar("Vulto = vampiro")
    assert [c.value for c in asyncio.run(bot.completar_no_combate(mestre(), "vul"))] == ["Vulto"]
    assert asyncio.run(bot.completar_no_combate(interacao(1), "")) == []


def test_adicionar_abre_a_janela_e_nao_deixa_a_resposta_no_comando(grupo):
    """O Discord pode mostrar a todos o que foi digitado num comando com resposta pública; numa janela, não."""
    it = mestre()
    asyncio.run(bot.monstro_adicionar.callback(it))
    it.response.send_modal.assert_awaited_once()
    assert not bot.monstro_adicionar.parameters


def test_monstro_errado_nao_estraga_o_combate(grupo):
    abrir()
    adicionar("lobo")
    for ruim in ("xyzabc", "Capanga +2, xyzabc", ", ,"):
        with pytest.raises(ErroDeFicha):
            adicionar(ruim)
    with pytest.raises(ErroDeFicha, match="20"):
        for _ in range(3):
            adicionar(", ".join(["lobo"] * 9))
    assert len(bot.combate.monstros) == 19


def test_encerrar_limpa_e_iniciativa_volta_ao_normal(grupo):
    abrir()
    adicionar("lobo")
    iniciativa()
    usar("enc")
    assert not bot.combate.aberto and set(linhas(iniciativa(quem=""))) == {"Ana", "Bia"}
    with pytest.raises(ErroDeFicha, match="/combate"):
        iniciativa()


def test_quem_vazio_rola_todos_sem_mexer_no_combate_e_lembra_dele(grupo):
    abrir()
    adicionar("lobo")
    antes = linhas(iniciativa())
    for quem in ("", "todos", "Todos"):
        it = mestre()
        asyncio.run(bot.cmd_iniciativa.callback(it, quem=quem))
        assert set(linhas(publico(it))) == {"Ana", "Bia"}
        aviso = it.followup.send.call_args
        assert aviso.kwargs["ephemeral"] and "Combate" in aviso.args[0]
    assert linhas(iniciativa()) == antes


def test_rolar_so_um_personagem(grupo):
    it = mestre()
    asyncio.run(bot.cmd_iniciativa.callback(it, quem="bia"))
    k = it.response.send_message.call_args.kwargs
    assert "Bia" in k["embed"].title and "Ana" not in str(k["embed"].to_dict()) and not k["ephemeral"]
    assert bot.historico.ler()[-1]["ficha"] == "bia"
    it.followup.send.assert_not_awaited()
    with pytest.raises(ErroDeFicha):
        iniciativa(quem="ninguém")


def test_rolar_so_um_que_esta_no_combate_vale_no_combate(grupo, monkeypatch):
    abrir()
    adicionar("lobo")
    dado = lambda total: (lambda bonus, *a: type("R", (), {"total": total, "detalhe": "x"})())  # noqa: E731
    monkeypatch.setattr(bot, "rolar_d20", dado(7))
    iniciativa(quem="ana")  # antes da ordem: não publica nem rola os outros
    assert bot.combate.monstros[0]["total"] is None and not bot.combate.rolado
    monkeypatch.setattr(bot, "rolar_d20", dado(12))
    assert linhas(iniciativa()) == {"Ana": 7, "Bia": 12, "lobo": 12}
    monkeypatch.setattr(bot, "rolar_d20", dado(3))
    iniciativa(quem="ana")
    assert linhas(iniciativa()) == {"Ana": 3, "Bia": 12, "lobo": 12}
    usar("jog", ["ana"])
    iniciativa(quem="bia")  # fora do combate: rola solto
    usar("jog", ["ana", "bia"])
    assert linhas(iniciativa())["Bia"] == 12


def test_campos_antigos_so_valem_para_todos(grupo):
    abrir()
    for quem in ("combate", "ana"):
        for k in ({"inimigos": "lobo"}, {"ausentes": "bia"}):
            with pytest.raises(ErroDeFicha, match="Todos"):
                iniciativa(quem=quem, **k)


def test_jogador_nao_escolhe_quem(grupo):
    with pytest.raises(ErroDeFicha, match="Mestre"):
        asyncio.run(bot.cmd_iniciativa.callback(interacao(1), quem="Bia"))
    assert asyncio.run(bot.completar_quem(interacao(1), "")) == []


def test_lista_do_quem(grupo):
    assert [c.value for c in asyncio.run(bot.completar_quem(mestre(), ""))] == ["todos", "Ana", "Bia"]
    abrir()
    assert [c.value for c in asyncio.run(bot.completar_quem(mestre(), ""))] == ["combate", "todos", "Ana", "Bia"]
    assert [c.value for c in asyncio.run(bot.completar_quem(mestre(), "bi"))] == ["Bia"]


def test_adicionar_sem_abrir_o_painel_comeca_um_combate_com_todos(grupo):
    adicionar("lobo")
    assert set(linhas(iniciativa())) == {"Ana", "Bia", "lobo"}


def test_combate_sobrevive_a_queda_do_bot(grupo, monkeypatch):
    abrir()
    adicionar("lobo")
    antes = linhas(iniciativa())
    monkeypatch.setattr(bot, "combate", Combate(bot.combate.arq))
    assert linhas(iniciativa()) == antes


@pytest.mark.parametrize("lixo", ["", "{", "[]", "null", '{"jog": 3, "monstros": [1, {"nome": 2}], "rolados": []}', '{"jog": ["ana", 5]}'])
def test_arquivo_estragado_vira_sem_combate_ou_so_o_que_presta(tmp_path, lixo):
    arq = tmp_path / "c.json"
    arq.write_text(lixo, encoding="utf8")
    c = Combate(arq)
    assert c.monstros == [] and c.jogadores in ([], ["ana"])


def test_ficha_que_sumiu_nao_quebra(grupo):
    abrir()
    iniciativa()
    del grupo.fichas["bia"]
    grupo.vinculos.pop("2", None)
    assert set(linhas(iniciativa())) == {"Ana"}
    abrir()


def test_ninguem_no_combate(grupo):
    abrir()
    usar("jog", [])
    with pytest.raises(ErroDeFicha, match="[Nn]inguém"):
        iniciativa()


def test_jogador_nao_e_afetado_pelo_combate(grupo):
    abrir()
    it = interacao(1)
    asyncio.run(bot.cmd_iniciativa.callback(it))
    assert "Ana" in it.response.send_message.call_args.kwargs["embed"].title


def test_mesa_cheia_cabe_nos_limites_do_discord(grupo):
    abrir()
    for lote in range(2):
        adicionar(", ".join(f"Inimigo de nome bem comprido {'x' * 28} {lote}{i} +1" for i in range(10)))
    iniciativa()
    conferir_limites(abrir()["view"].to_components())


def test_clique_no_painel_atualiza_o_painel_e_manda_a_ordem_para_a_mesa(grupo):
    abrir()
    it = usar("rol")
    it.response.edit_message.assert_awaited_once()
    assert set(linhas(publico(it))) == {"Ana", "Bia"} and it.response.send_message.await_count == 0


def test_tirar_o_ultimo_de_um_combate_sem_jogadores_nao_da_erro(grupo):
    abrir()
    usar("jog", [])
    adicionar("lobo")
    iniciativa()
    usar("tir", ["lobo"])
    assert bot.combate.monstros == []


def test_rolagem_avulsa_explica_o_que_aconteceu_e_o_que_fazer(grupo):
    """Aviso que o Mestre não entendeu em 28/12: tem de dizer o que mudou e o próximo passo."""
    abrir()
    it = mestre()
    asyncio.run(bot.cmd_iniciativa.callback(it, quem="todos"))
    aviso = it.followup.send.call_args.args[0]
    assert "avulsa" in aviso and "continua igual" in aviso and "/iniciativa" in aviso and "Encerrar" in aviso
