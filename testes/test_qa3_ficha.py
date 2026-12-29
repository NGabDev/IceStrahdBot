"""O que a terceira passada do QA achou (29/12), na /ficha e no /ataque: temporários, concentração e descanso."""
import json

import bot
from icebot import painel, recursos
from test_habilidades import abrir, barbara, bruxa, paladina, recurso
from test_nuvem import lento, mesa, usar  # noqa: F401 (fixtures)
from test_telas import cel, trocar  # noqa: F401 (cel é fixture)


def com_temporarios(n):
    return lambda c: c["combat"]["hitPoints"].update(temporary=n)


def test_a_ficha_mostra_os_temporarios_que_restam(cel, mesa):  # noqa: F811
    trocar(mesa, com_temporarios(10))
    assert "(+10 temporários)" in cel.abrir().texto
    v = bot.arquivo.fichas["primeira"].versao
    bot.combate.feridos["primeira"] = {"pv": 38, "condicoes": {}, "versao": v, "temp": 3}
    assert painel.temporarios_de(bot, bot.arquivo.fichas["primeira"]) == 3


# --- /ataque com magia de concentração
def test_ataque_digitado_tambem_troca_a_concentracao(cel, mesa):  # noqa: F811
    def bruxa_com_raio(c):
        bruxa(c)
        c["magic"]["spells"].append({"name": "Witch Bolt", "level": 1, "prepared": True, "concentration": True})
    trocar(mesa, bruxa_com_raio)
    cel.abrir()
    r = usar(mesa, "ataque", arma="Witch Bolt")
    assert "Concentração" in json.dumps(r, ensure_ascii=False)
    assert json.loads(mesa.banco.arquivos["dados/combate.json"][1])["feridos"]["primeira"]["concentra"]["magia"]


# --- descanso: a frase diz a verdade
def test_descanso_curto_nao_diz_cheio_quando_falta(cel, mesa):  # noqa: F811
    def furia_gasta(c):
        barbara(c)
        c["classResources"]["resources"] = [recurso("Rage", 1, 3)]
    tela = abrir(cel, mesa, furia_gasta).tocar("Descanso").texto
    assert "Descanso curto** devolve: nada do que você gastou" in tela and "Descanso longo** devolve: Fúria" in tela
    trocar(mesa, barbara)
    assert "nada, está tudo cheio" in cel.abrir().tocar("Habilidades").tocar("Descanso").texto


def test_bruxo_com_outra_classe_e_avisado_do_pacto(cel, mesa):  # noqa: F811
    def duas(c):
        bruxa(c)
        c["details"]["classes"].append({"name": "Fighter", "level": 3, "hitDie": "d10"})
    assert "Magia de Pacto" in abrir(cel, mesa, duas).tocar("Descanso").texto


def test_descanso_curto_so_devolve_o_nivel_do_pacto(mesa):  # noqa: F811
    def bruxo_11(c):
        bruxa(c)
        c["details"]["classes"][0]["level"] = 11
        c["magic"]["spellSlots"] = {"level5": {"max": 3, "remaining": 0}, "level6": {"max": 1, "remaining": 0}}
    trocar(mesa, bruxo_11)
    usar(mesa, "ajuda")
    f = bot.arquivo.fichas["primeira"]
    assert recursos.que_voltam(bot, f, True)[1] == {5: 3} and recursos.que_voltam(bot, f, False)[1] == {5: 3, 6: 1}


def test_pontos_gastos_por_engano_voltam_de_uma_vez(cel, mesa):  # noqa: F811
    c = abrir(cel, mesa, paladina).tocar("Descanso").tocar("+ Cura pelas Mãos")
    c.escrever(pontos="3")
    assert json.loads(mesa.banco.arquivos["dados/combate.json"][1])["gastos"]["primeira"]["usos"][bot.telas.codigo("Lay on Hands")] == 10


def test_habilidades_que_nao_couberam_sao_avisadas(cel, mesa):  # noqa: F811
    def muitas(c):
        barbara(c)
        c["classResources"]["resources"] = [recurso(f"Poder {i}", 1, 2) for i in range(20)]
    assert "Mais 8 " in abrir(cel, mesa, muitas).texto


def test_critico_em_segredo_nao_manda_contar(cel, mesa, monkeypatch):  # noqa: F811
    monkeypatch.setattr("icebot.dados.random.randint", lambda a, b: b)
    r = usar(mesa, "ataque", arma="Rapier", secreto=True)
    assert "CRÍTICO" in json.dumps(r, ensure_ascii=False) and "Conte para a mesa" not in json.dumps(r, ensure_ascii=False)
