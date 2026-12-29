"""O palco: quem age de um lado, o alvo do outro. O servidor diz o que saiu no ataque, para a tela comparar com a CA."""
import re

import pytest

import bot
from icebot.painel import golpes_de
from test_bot import mesa  # noqa: F401 (mesa é fixture)
from test_magias import maga  # noqa: F401 (maga é fixture)
from test_painel import cli, ok  # noqa: F401 (cli é fixture)
from test_vez import luta  # noqa: F401 (luta é fixture)


def um(total, danos, critico=False, falha=False):
    return {"total": total, "critico": critico, "falha": falha, "danos": danos, "efeito": ""}


@pytest.mark.parametrize("texto, certo", [
    ("**Ataque: 19**\n-# d20 [12] + 7\n**Dano: 9** de perfuração\n-# 1d8 [5] + 4", [um(19, [[9, "perfuração"]])]),
    ("**Ataque: 27** 💥 CRÍTICO\n-# x\n**Dano: 14** de corte, com o extra somado", [um(27, [[14, "corte"]], critico=True)]),
    ("**Ataque: 5** 💀 1 natural, erra\n-# d20 [1] + 4", [um(5, [], falha=True)]),
    ("**Ataque: 18**\n**Dano: 7 de corte + 3 de fogo = 10**", [um(18, [[7, "corte"], [3, "fogo"]])]),
    ("**Ataque: -1**\n**Dano: 4**", [um(-1, [[4, ""]])]),
    ("**1º ataque**\n**Ataque: 13**\n**Dano: 5** de fogo\n**2º ataque**\n**Ataque: 8**\n**Dano: 6** de fogo", [um(13, [[5, "fogo"]]), um(8, [[6, "fogo"]])]),
    ("# 17\nd20 [7] + 10", []),
])
def test_le_o_que_saiu_no_ataque(texto, certo):
    assert golpes_de(texto) == certo


def test_ataque_de_jogador_e_de_monstro_vem_com_o_golpe(luta):  # noqa: F811
    r = ok(luta(("ataque", {"personagem": "Ana", "arma": "Rapier", "vezes": 2})))
    assert len(r["golpes"]) == 2 and all(isinstance(g["total"], int) for g in r["golpes"])
    assert len(ok(luta(("monstro_atacar", {"qual": "Vulto", "golpe": 0})))["golpes"]) == 1
    assert ok(luta(("rolar", {"dados": "1d20"})))["golpes"] == []


def test_estado_diz_o_tipo_da_criatura_para_escolher_o_desenho(luta):  # noqa: F811
    m = {m["nome"]: m["tipo"] for m in ok(luta("/api/estado"))["combate"]["monstros"]}
    assert m == {"2 lobos": "fera", "Vulto": "morto-vivo", "Capanga": m["Capanga"]}


def test_estado_avisa_quem_tem_defesa(luta):  # noqa: F811
    e = ok(luta("/api/estado"))
    assert {m["nome"]: m["defende"] for m in e["combate"]["monstros"]}["Vulto"] and "comum" in e["origens"]


def test_a_tela_acha_na_ficha_os_numeros_que_mudam_na_luta(maga):  # noqa: F811
    """Na luta, a tela troca os PV e os espaços do Ice5e pelos da Mesa (Folha, em Personagem.jsx). Mudou o texto da ficha, mude lá também."""
    texto = "\n".join(v for _, v in ok(maga("/api/ficha?nome=ana"))["ficha"]["campos"])
    assert len(re.findall(r"^PV \S+/\d+", texto, re.M)) == 1 and len(re.findall(r"^Espaços de magia: .*$", texto, re.M)) == 1
    tela = (bot.RAIZ / "web/src/mesa/Personagem.jsx").read_text("utf-8")
    assert r"/^PV \S+\/\d+/" in tela and "/^(Espaços de magia: ).*$/m" in tela


def test_todo_desenho_pedido_existe():
    """Nome errado no mapa deixaria o retrato vazio."""
    mapa = (bot.RAIZ / "web/src/mesa/Retrato.jsx").read_text("utf-8")
    tem = set(re.findall(r'^  "?([\w-]+)"?: "', (bot.RAIZ / "web/src/mesa/icones.js").read_text("utf-8"), re.M))
    pedidos = set(re.findall(r'(?:, |= )"([a-z-]+)"[\];]', mapa.split("// mapa")[1].split("// fim do mapa")[0]))
    assert pedidos and pedidos == tem
    assert "game-icons.net" in (bot.RAIZ / "web/src/mesa/App.jsx").read_text("utf-8")  # a licença pede o crédito
