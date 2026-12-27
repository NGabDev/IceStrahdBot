"""/iniciativa: o jogador rola a sua; o Mestre rola a de todo mundo e recebe a ordem. Regras: PDF 190."""
import asyncio
import re

import pytest

import bot
from icebot.fichas import ErroDeFicha, Ficha
from test_bot import dados_ficha, interacao, mesa  # noqa: F401 (mesa é fixture)


@pytest.fixture
def grupo(mesa):  # noqa: F811
    mesa.vincular(2, "Bia")
    mesa.salvar(Ficha(dados_ficha("Sem Dono")))
    return mesa


def ordem(mestre=True, usuario=9, **k):
    it = interacao(usuario, mestre=mestre)
    asyncio.run(bot.cmd_iniciativa.callback(it, **k))
    c = it.response.send_message.call_args.kwargs
    return c["embed"].description, c, it


def linhas(texto):
    return re.findall(r"^(\d+)º \*\*(.+): (-?\d+)\*\*", texto, re.M)


def test_mestre_rola_a_de_todos_em_ordem(grupo):
    for _ in range(30):
        texto, k, _ = ordem()
        achadas = linhas(texto)
        assert {n for _, n, _ in achadas} == {"Ana", "Bia"} and not k["ephemeral"]  # ficha sem jogador não entra
        totais = [int(t) for *_, t in achadas]
        assert totais == sorted(totais, reverse=True) and [int(p) for p, *_ in achadas] == [1, 2]


def test_uma_linha_por_participante(grupo):
    """No Discord, uma linha em letra pequena depois de cada nome deixava a lista cheia de espaços vazios,
    e negrito começando com "1." quebrava a linha."""
    texto, *_ = ordem(inimigos="Capanga +90")
    assert "\n-# " not in texto and len([x for x in texto.split("\n") if "⚖️" not in x]) == 3
    assert re.search(r"^\dº \*\*Ana: -?\d+\*\* · d20 \[", texto, re.M)


def test_jogador_continua_rolando_so_a_dele(grupo):
    texto, _, it = ordem(mestre=False, usuario=1)
    assert not linhas(texto) and "Bia" not in texto and "Ana" in it.response.send_message.call_args.kwargs["embed"].title


def test_jogador_nao_usa_as_opcoes_do_mestre(grupo):
    for k in ({"inimigos": "lobo"}, {"ausentes": "Bia"}):
        with pytest.raises(ErroDeFicha, match="Mestre"):
            ordem(mestre=False, usuario=1, **k)


def test_inimigos_entram_pelo_nome_pelo_bonus_ou_disfarcados(grupo):
    texto, _, it = ordem(inimigos="3 lobos, Capanga +4, Vulto = vampiro, Coisa -2")
    nomes = [n for _, n, _ in linhas(texto)]
    assert set(nomes) == {"Ana", "Bia", "3 lobos", "Capanga", "Vulto", "Coisa"}
    assert "vampiro" not in texto.lower() and "+4" not in texto  # os jogadores não veem o bônus nem quem é o Vulto
    c = it.followup.send.call_args
    assert c.kwargs["ephemeral"] and "Vampiro" in c.args[0] and "Lobo" in c.args[0]
    assert "ampiro" not in str(bot.historico.ler())


def test_bonus_do_monstro_e_a_destreza_dele(grupo, monkeypatch):
    monkeypatch.setattr(bot, "rolar_d20", lambda bonus, *a: type("R", (), {"total": 10 + bonus, "detalhe": "x"})())
    texto, *_ = ordem(inimigos="Vulto = vampiro, Capanga +4, Coisa -2")
    assert {n: int(t) for _, n, t in linhas(texto) if n in ("Vulto", "Capanga", "Coisa")} == {"Vulto": 14, "Capanga": 14, "Coisa": 8}


@pytest.mark.parametrize("ruim", ["xyzabc", "= lobo", "Vulto =", ", ,", "a" * 300, ",".join(["lobo"] * 40)])
def test_inimigo_que_nao_existe_avisa_antes_de_rolar(grupo, ruim):
    it = interacao(9, mestre=True)
    with pytest.raises(ErroDeFicha):
        asyncio.run(bot.cmd_iniciativa.callback(it, inimigos=ruim))
    it.response.send_message.assert_not_awaited()


def test_quem_faltou_fica_de_fora(grupo):
    texto, *_ = ordem(ausentes="bia")
    assert [n for _, n, _ in linhas(texto)] == ["Ana"]
    with pytest.raises(ErroDeFicha):
        ordem(ausentes="ninguém")
    with pytest.raises(ErroDeFicha, match="[Nn]inguém"):
        ordem(ausentes="ana, bia")


def test_empate_diz_quem_decide(grupo, monkeypatch):
    monkeypatch.setattr(bot, "rolar_d20", lambda bonus, *a: type("R", (), {"total": 12, "detalhe": "x"})())
    texto, *_ = ordem()
    assert "Empate em 12" in texto and "Ana e Bia" in texto and "decidem entre si" in texto
    texto, *_ = ordem(inimigos="Capanga +4")
    assert "o Mestre decide" in texto


def test_condicao_e_exaustao_de_cada_um_contam(grupo):
    grupo.fichas["ana"].c["activeConditions"] = ["poisoned"]
    grupo.fichas["bia"].combate["exhaustion"] = 1
    texto, *_ = ordem()
    assert len(re.findall(r"d20 \[\d+, \d+\]", texto)) == 2 and "envenenad" in texto.lower() and "exaustão" in texto


def test_mesa_cheia_cabe_no_discord(grupo):
    texto, *_ = ordem(inimigos=", ".join(f"Inimigo com nome comprido {i} +1" for i in range(15)))
    assert len(texto) < 4000 and len(linhas(texto)) == 17


def test_sem_nenhum_jogador_ligado(grupo):
    grupo.vinculos.clear()
    with pytest.raises(ErroDeFicha):
        ordem()
