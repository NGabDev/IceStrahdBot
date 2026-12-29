"""Habilidades na /ficha: quantos usos restam, gastar, descansar e ler a página certa (ou nenhuma)."""
import json

import pytest

import bot
from icebot import nuvem, recursos
from icebot.fichas import Ficha
from celular import Celular
from test_bot import dados_ficha
from test_nuvem import JOGADORA, MESTRE, OUTRO, clicar, lento, mesa, usar  # noqa: F401 (fixtures)
from test_telas import cel, trocar  # noqa: F401 (cel é fixture)


def recurso(nome, restam, maximo, volta="long", classe="Barbarian"):
    return {"id": nome.lower().replace(" ", "-"), "name": nome, "className": classe, "remaining": restam, "max": maximo, "recharge": volta}


def barbara(c):
    c["details"]["classes"] = [{"name": "Barbarian", "level": 2, "hitDie": "d12", "isStartingClass": True}]
    c["classResources"] = {"resources": [recurso("Rage", 2, 2)], "custom": []}
    c["traits"] = {"species": [{"name": "Lucky"}, {"name": "Ram"}], "class": [{"name": "Rage"}, {"name": "Danger Sense"}, {"name": "Spellcasting"}],
                   "subclass": [{"name": "Archer"}], "feats": [{"name": "Magic Initiate"}], "background": [{"name": "Wanderer"}]}


def paladina(c):
    barbara(c)
    c["details"]["classes"][0]["name"] = "Paladin"
    c["classResources"]["resources"] = [recurso("Lay on Hands", 7, 10, classe="Paladin")]
    c["traits"]["class"] = [{"name": "Lay On Hands", "uses": {"remaining": 10, "max": 10, "recharge": "long"}},
                            {"name": "Divine Sense", "uses": {"remaining": 4, "max": 4, "recharge": "long"}}]


def bruxa(c):
    barbara(c)
    c["details"]["classes"][0]["name"] = "Warlock"
    c["classResources"]["resources"] = []
    c["traits"]["class"], c["traits"]["subclass"] = [], [{"name": "Fey Presence", "uses": {"remaining": 1, "max": 1, "recharge": "short"}}]
    c["traits"]["species"] = [{"name": "Fey Step", "uses": {"remaining": 2, "max": 2, "recharge": "long"}}]
    c["magic"] = {"spellcastingAbility": "charisma", "spellSlots": {"level1": {"max": 2, "remaining": 0}}, "spells": [{"name": "Hex", "level": 1, "prepared": True}]}


def abrir(cel, mesa, muda):  # noqa: F811
    trocar(mesa, muda)
    return cel.abrir().tocar("Habilidades")


def guardado(m):
    return json.loads(m.banco.arquivos.get("dados/combate.json", (0, "{}"))[1])


# --- ver ---------------------------------------------------------------------------
def test_inicio_mostra_os_usos_so_de_quem_tem(cel, mesa):  # noqa: F811
    assert "💪" not in cel.abrir().texto
    trocar(mesa, barbara)
    assert "Fúria: ●● 2 de 2" in cel.abrir().texto


def test_vale_o_contador_da_classe_e_nao_o_do_traco(cel, mesa):  # noqa: F811
    texto = abrir(cel, mesa, paladina).texto
    assert "Cura pelas Mãos: ●●●●●●●○○○ 7 de 10" in texto and texto.count("Cura pelas Mãos") == 1
    assert "Sentido Divino: ●●●● 4 de 4" in texto and "descanso longo" in texto


def test_so_a_pagina_certa_ou_nenhuma(cel, mesa):  # noqa: F811
    cel = abrir(cel, mesa, barbara)
    opcoes = [o["label"] for m in cel.menus for o in m["options"]]
    assert "Fúria" in opcoes and "Sentido de Perigo" in opcoes and "Iniciado em Magia" in opcoes and "Pequenino" in opcoes
    for errado in ("Aríete", "Sortudo", "Arquearia", "Carisma"):
        assert errado not in json.dumps(cel.pecas, ensure_ascii=False)
    assert "Archer" in cel.texto  # sem página: só o nome, sem inventar
    cel.escolher("Fúria")
    assert "resistência" in cel.texto.lower() and guardado(mesa).get("gastos") in ({}, None)


def test_traco_de_outra_classe_nao_abre_pagina():
    d = dados_ficha()
    d["character"]["traits"] = {"class": [{"name": "Rage"}], "species": [], "subclass": [], "feats": []}
    assert not [n for n, _ in recursos.paginas(bot, Ficha(d))[0] if n == "Fúria"]


# --- gastar ------------------------------------------------------------------------
def test_usar_gasta_um_e_conta_para_a_mesa(cel, mesa):  # noqa: F811
    abrir(cel, mesa, barbara).tocar("Usar Fúria")
    assert "Fúria: ●○ 1 de 2" in cel.texto
    dito = cel.publicos[-1]["embeds"][0]
    assert "Fúria" in dito["title"] and mesa.f.nome in dito["title"] and "1 de 2" in dito["description"]


def test_dois_toques_gastam_um(cel, mesa):  # noqa: F811
    b = abrir(cel, mesa, barbara).botao("Usar Fúria")["custom_id"]
    cel.clicar(b).clicar(b)
    outro = Celular(mesa)
    outro.clicar(b)  # outra mensagem, com o número velho
    assert "Fúria: ●○ 1 de 2" in Celular(mesa).abrir().texto and "mudaram" in outro.texto and len(cel.publicos) == 1


def test_acabou_o_botao_apaga_e_nao_some(cel, mesa):  # noqa: F811
    abrir(cel, mesa, barbara).tocar("Usar Fúria").tocar("Usar Fúria")
    assert cel.botao("Usar Fúria")["disabled"] and "○○ 0 de 2" in cel.texto


def test_pontos_perguntam_quantos(cel, mesa):  # noqa: F811
    abrir(cel, mesa, paladina).tocar("Cura pelas Mãos")
    cel.escrever(pontos="5")
    assert "2 de 10" in cel.texto and "5 pontos" in cel.publicos[-1]["embeds"][0]["description"]


@pytest.mark.parametrize("quanto", ["0", "-3", "8", "abc", "", "1e3", "9" * 30, "٣"])
def test_pontos_errados_nao_gastam(cel, mesa, quanto):  # noqa: F811
    abrir(cel, mesa, paladina).tocar("Cura pelas Mãos")
    cel.escrever(pontos=quanto)
    assert "7 de 10" in cel.texto and "⚠️" in cel.texto and not cel.publicos


def test_em_segredo_so_o_jogador_ve(cel, mesa):  # noqa: F811
    abrir(cel, mesa, barbara).tocar("em segredo").tocar("Usar Fúria")
    assert "1 de 2" in cel.texto and not cel.publicos


def test_gastar_magia_nao_devolve_a_furia_nem_o_contrario(cel, mesa):  # noqa: F811
    def as_duas(c):
        barbara(c)
        c["magic"] = {"spellcastingAbility": "wisdom", "spellSlots": {"level1": {"max": 2, "remaining": 2}}, "spells": [{"name": "Magic Missile", "level": 1, "prepared": True}]}
    abrir(cel, mesa, as_duas).tocar("Usar Fúria")
    cel.abrir().tocar("Magias").escolher("Mísseis").tocar("Usar 1º")
    texto = cel.abrir().texto
    assert "Fúria: ●○ 1 de 2" in texto and "1º ●○ 1 de 2" in texto
    cel.tocar("Habilidades").tocar("Usar Fúria")
    assert "1º ●○ 1 de 2" in cel.abrir().texto


def test_ficha_nova_do_ice5e_volta_a_mandar(cel, mesa):  # noqa: F811
    abrir(cel, mesa, barbara).tocar("Usar Fúria")
    trocar(mesa, lambda c: c["classResources"]["resources"][0].update(remaining=0), quando="2026-12-25T10:00:00Z")
    assert "○○ 0 de 2" in cel.abrir().texto


def test_o_banco_caiu_e_nada_foi_gasto(cel, mesa, monkeypatch):  # noqa: F811
    abrir(cel, mesa, barbara)

    def caiu(*_):
        raise OSError("x")
    with monkeypatch.context() as m:
        m.setattr(mesa.banco, "gravar", caiu)
        cel.tocar("Usar Fúria")
    assert not cel.publicos and "2 de 2" in Celular(mesa).abrir().texto


# --- descanso ----------------------------------------------------------------------
def test_descanso_curto_devolve_so_o_que_volta_nele(cel, mesa):  # noqa: F811
    abrir(cel, mesa, bruxa).tocar("Presença Feérica").tocar("Usar Passo Feérico")
    cel.tocar("Descanso")
    assert "**Descanso curto** devolve: Presença Feérica, espaços de 1º nível." in cel.texto
    cel.tocar("Descanso curto")
    texto = cel.abrir().texto
    assert "Passo Feérico: ●○ 1 de 2" in texto and "1º ●● 2 de 2" in texto  # Magia de Pacto volta no curto
    assert "Presença Feérica: ● 1 de 1" in cel.tocar("Habilidades").texto


def test_descanso_longo_devolve_tudo_menos_pv(cel, mesa):  # noqa: F811
    abrir(cel, mesa, bruxa).tocar("Usar Passo Feérico").tocar("Descanso").tocar("Descanso longo")
    texto = cel.abrir().texto
    assert "Passo Feérico: ●● 2 de 2" in texto and "1º ●● 2 de 2" in texto


def test_devolver_um_toque_sem_querer(cel, mesa):  # noqa: F811
    abrir(cel, mesa, barbara).tocar("Usar Fúria").tocar("Descanso").tocar("+1 Fúria")
    assert "2 de 2" in cel.abrir().texto


def test_nada_a_recuperar(cel, mesa):  # noqa: F811
    abrir(cel, mesa, barbara).tocar("Descanso")
    assert cel.botao("Descanso curto")["disabled"] and cel.botao("Descanso longo")["disabled"]


# --- fichas estranhas --------------------------------------------------------------
@pytest.mark.parametrize("ruim", [None, [], "x", {"resources": "x"}, {"resources": [None, 3, {}, {"name": "Rage"}, {"name": "Rage", "max": "2", "remaining": None}]},
                                  {"resources": [{"name": "Rage", "max": True, "remaining": []}]}, {"custom": [{"name": None, "max": 3}]}])
def test_ficha_estragada_abre(cel, mesa, ruim):  # noqa: F811
    def muda(c):
        c["classResources"], c["traits"] = ruim, {"class": [None, {"name": 3, "uses": "x"}, {"uses": {"max": 2}}], "species": None}
    abrir(cel, mesa, muda)


def test_muitos_recursos_com_nome_comprido_cabem(cel, mesa):  # noqa: F811
    def muda(c):
        c["classResources"] = {"resources": [recurso(f"{'Nome comprido ' * 12}{i}", 60, 99) for i in range(40)]}
        c["traits"] = {"class": [{"name": f"{'Traço ' * 30}{i}"} for i in range(80)]}
    abrir(cel, mesa, muda).tocar("Descanso")


@pytest.mark.parametrize("guardado_", [{"versao": "x", "restam": {}, "usos": []}, {"versao": "x", "restam": {}, "usos": {"a": -1}}, {"versao": "x", "restam": {}, "usos": {"a": "2"}}])
def test_gasto_estragado_no_arquivo_e_ignorado(tmp_path, guardado_):
    from icebot.combate import Combate
    arq = tmp_path / "c.json"
    arq.write_text(json.dumps({"gastos": {"a": guardado_}}), encoding="utf8")
    assert not Combate(arq).gastos


@pytest.mark.parametrize("nome", ["uso:n0....:", "uso:n0....:zz.1", "ju:n0....:zz.1", "des:n0....:x.y", "des:n0....:", "dev:n0....:zz.0"])
def test_botao_estragado_nao_gasta(cel, mesa, nome):  # noqa: F811
    trocar(mesa, barbara)
    cel.abrir().clicar(f"f:{nome}")
    assert "2 de 2" in Celular(mesa).abrir().texto and "Algo deu errado" not in cel.dito()


def test_o_cartao_do_turno_conta_os_usos(cel, mesa):  # noqa: F811
    trocar(mesa, barbara)
    assert "Fúria (2 de 2)" in cel.abrir().tocar("Meu turno").texto


# --- a página pode ter a classe no nome: "Paladin Spellcasting"
def test_conjuracao_e_estilo_de_luta_abrem_a_pagina_da_classe_certa():
    d = dados_ficha()
    d["character"]["details"]["classes"] = [{"name": "Paladin", "level": 2}]
    d["character"]["traits"] = {"class": [{"name": n} for n in ("Spellcasting", "Fighting Style", "Defense")], "species": [], "subclass": [], "feats": []}
    ler, sem = recursos.paginas(bot, Ficha(d))
    nomes = [bot.regras.entradas[i]["nome"] for _, i in ler]
    assert not sem and [n for n in nomes if "(Paladin Spellcasting)" in n] and [n for n in nomes if "(Paladin Fighting Style)" in n]
    assert [n for n in nomes if "(Fighting Style: Defense)" in n]


def test_defesa_de_quem_nao_tem_estilo_de_luta_nao_vira_estilo():
    d = dados_ficha()
    d["character"]["details"]["classes"] = [{"name": "Wizard", "level": 2}]
    d["character"]["traits"] = {"class": [{"name": "Defense"}], "species": [], "subclass": [], "feats": []}
    assert recursos.paginas(bot, Ficha(d))[1] == ["Defense"]


def test_nome_sem_pagina_e_explicado_sem_falar_da_base(cel, mesa):  # noqa: F811
    texto = abrir(cel, mesa, barbara).texto
    assert "minha base" not in texto and "não tenho a página" in texto


def test_estilo_de_luta_guardado_entre_os_talentos_tambem_abre():
    """O Ice5e às vezes guarda o estilo escolhido na lista de talentos."""
    d = dados_ficha()
    d["character"]["details"]["classes"] = [{"name": "Paladin", "level": 2}]
    d["character"]["traits"] = {"class": [{"name": "Fighting Style"}], "species": [], "subclass": [], "feats": [{"name": "Defense"}]}
    assert recursos.paginas(bot, Ficha(d))[1] == []
