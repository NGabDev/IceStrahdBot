"""Monstros guardados pela mesa: só o Mestre vê, ficam fora do repositório e entram na busca, no combate e na cópia para o banco."""
import asyncio
import json
import subprocess
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

import bot
from icebot.monstros import Monstros
from test_bot import interacao

RAIZ = Path(__file__).resolve().parent.parent
TEXTO = ("*Pequeno · constructo · tendência: sem tendência*\n**CA:** 13 · **PV:** 9 (2d6+2)\n**Deslocamento:** 30 pés (9 m)\n"
         "FOR 8 (-1) · DES 17 (+3) · CON 12 (+1) · INT 1 (-5) · SAB 5 (-3) · CAR 1 (-5)\n**Imune a:** veneno\n**ND:** 1/4 (50 XP) · **Proficiência:** +2\n\n"
         "__Ações__\n- **Tampada:** Ataque corpo a corpo com arma: +5 para acertar, alcance 5 pés (1,5 m), um alvo. Acerto: 5 (1d4 + 3) de concussão.")
CHALEIRA = {"nome": "Chaleira Assombrada", "en": "Haunted Kettle", "nd": "1/4", "tipo": "constructo", "texto": TEXTO,
            "apelidos": ["bule maluco"], "fonte": "Caderno do Mestre"}


@pytest.fixture
def guardar(tmp_path):
    def f(dados):
        arq = tmp_path / "monstros_da_mesa.json"
        arq.write_text(dados if isinstance(dados, str) else json.dumps(dados, ensure_ascii=False), "utf-8")
        bot.monstros.usar(arq)
        return bot.monstros
    return f


@pytest.mark.parametrize("busca", ["chaleira assombrada", "Chaleira", "haunted kettle", "bule maluco", "chaleira asombrada", "nd 1/4 chaleira"])
def test_acha_o_monstro_da_mesa(guardar, busca):
    assert guardar({"monstros": [CHALEIRA]}).buscar(busca)[0]["nome"] == "Chaleira Assombrada"


def test_apelido_tambem_vale_para_monstro_do_srd(guardar):
    m = guardar({"apelidos": {"Goblin": ["duende verde"], "Não Existe": ["x"]}})
    assert m.buscar("duende verde")[0]["nome"] == "Goblin"
    assert m.buscar("goblin")[0]["nome"] == "Goblin" and len(m.todos) == 334


def test_nome_igual_fica_com_o_da_mesa(guardar):
    m = guardar({"monstros": [CHALEIRA | {"nome": "Goblin"}]})
    assert [x["texto"] for x in m.todos if x["nome"] == "Goblin"] == [TEXTO]


@pytest.mark.parametrize("ruim", ["{quebrado", "[]", '{"monstros": 3}', '{"monstros": [{"nome": "Sem texto"}]}', '{"apelidos": ["x"]}'])
def test_arquivo_ruim_nao_derruba_o_bot(guardar, ruim, capsys):
    assert len(guardar(ruim).todos) == 334
    assert "monstros da mesa" in capsys.readouterr().out


def test_trocar_o_arquivo_troca_a_lista(guardar, tmp_path):
    assert len(guardar({"monstros": [CHALEIRA]}).todos) == 335
    bot.monstros.usar(tmp_path / "nao_existe.json")
    assert len(bot.monstros.todos) == 334 and not bot.monstros.buscar("chaleira assombrada")


def test_entra_no_combate_com_o_bonus_da_ficha(guardar):
    guardar({"monstros": [CHALEIRA]})
    assert bot.ler_inimigos("2 bule maluco, Vapor = chaleira", True) == [("2 bule maluco", 3, "Chaleira Assombrada"), ("Vapor", 3, "Chaleira Assombrada")]


def test_so_o_mestre_ve_e_a_fonte_e_a_certa(guardar):
    guardar({"monstros": [CHALEIRA]})
    assert asyncio.run(bot.completar_monstro(interacao(1), "chaleira")) == []
    assert not any("haleira" in json.dumps(e, ensure_ascii=False) for e in bot.regras.buscar("chaleira assombrada", 10))
    it = interacao(9, mestre=True)
    it.followup.send = AsyncMock()
    asyncio.run(bot.mestre_monstro.callback(it, "bule maluco"))
    chamada = it.response.send_message.call_args.kwargs
    assert chamada["ephemeral"] is True
    assert "Caderno do Mestre" in chamada["embed"].description and "CC-BY" not in chamada["embed"].description


def test_o_arquivo_nunca_vai_para_o_repositorio():
    r = subprocess.run(["git", "check-ignore", "dados/monstros_da_mesa.json"], cwd=RAIZ, capture_output=True)
    assert r.returncode == 0


def test_mesa_nova_sem_arquivo_nenhum_ja_tem_grupos_e_lista(tmp_path):
    m = Monstros(RAIZ / "dados" / "monstros.json", tmp_path / "nao_existe.json")
    assert m.meus == {} and m.grupos == [] and m._estragado is False
