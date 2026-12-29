"""O aviso "é a sua vez" no canal e o cartão "Meu turno": quem joga recebe a notificação, vê o que pode fazer e termina sozinho."""
import json
import re
import threading

import pytest

import bot
from icebot import nuvem, turno
from icebot.fichas import Ficha, normalizar
from celular import Celular, conferir_limites, tudo
from test_bot import dados_ficha
from test_nuvem import JOGADORA, MESTRE, OUTRO, clicar, lento, mesa, passos, toque_de, usar  # noqa: F401 (mesa e lento são fixtures)
from test_painel_nuvem import entrar, web  # noqa: F401 (web é fixture)
from test_nuvem import servidor  # noqa: F401 (fixture)
from test_telas import trocar


def guardado(m):
    return json.loads(m.banco.arquivos["dados/combate.json"][1])


@pytest.fixture
def luta(mesa, monkeypatch):  # noqa: F811
    """Três na luta, nesta ordem: Primeira (JOGADORA), Vulto (vampiro disfarçado) e Bia (OUTRO)."""
    usar(mesa, "ajuda")
    bot.arquivo.salvar(Ficha(dados_ficha("Bia")))
    bot.arquivo.vincular(OUTRO, "Bia")
    usar(mesa, "combate", MESTRE)
    bot.combate.adicionar([("Vulto", 4, "Vampiro")])
    bot.combate.rolados = {normalizar(mesa.f.nome): [20, "x"], "bia": [5, "x"]}
    bot.combate.monstros[0]["total"], bot.combate.rolado = 10, True
    bot.combate.gravar()
    mesa.enviados.clear()
    return mesa


def publicos(m):
    """As mensagens que a mesa inteira vê."""
    return [p.get("data") or p for _, p in m.enviados if p and not (p.get("data") or p).get("flags", 0) & 64 and (p.get("data") or p).get("embeds")]


def passar(m, quem=MESTRE):
    m.enviados.clear()
    clicar(m, toque_de("vez"), quem=quem)
    return publicos(m)[-1]


def nomes(aviso):
    return {p["label"]: p["custom_id"] for p in tudo(aviso.get("components") or []) if p["type"] == 2}


def tocar(m, aviso, texto, quem):
    m.enviados.clear()
    r = clicar(m, next(n for rotulo, n in nomes(aviso).items() if texto in rotulo), quem=quem)
    return r, m.enviados[:]


# --- o aviso -----------------------------------------------------------------------
def test_so_quem_joga_agora_recebe_a_notificacao(luta):
    a = passar(luta)
    assert a["content"] == f"<@{JOGADORA}>, é a sua vez!" and a["allowed_mentions"] == {"parse": [], "users": [JOGADORA]}
    assert luta.f.nome in a["embeds"][0]["title"] and "Vulto" in a["embeds"][0]["description"] and f"<@{OUTRO}>" not in json.dumps(a)
    assert list(nomes(a)) == ["Meu turno", "Terminei"]


def test_na_vez_do_monstro_ninguem_e_chamado_e_o_disfarce_fica(luta):
    passar(luta)
    a = passar(luta)
    assert "Vulto" in a["embeds"][0]["title"] and not a.get("content") and "ampiro" not in json.dumps(a, ensure_ascii=False)
    assert list(nomes(a)) == ["Me preparar"]


def test_a_mesa_do_mestre_manda_o_mesmo_aviso(luta, web):  # noqa: F811
    entrar(web)
    codigo, r = web("comando", {"passo": 1}, "combate_vez", mais={"canal": "77"})
    dito = next(k["json"] for metodo, c, k in luta.rest if metodo == "POST" and c.endswith("/messages"))
    assert codigo == 200 and dito["content"].startswith(f"<@{JOGADORA}>") and "Terminei" in nomes(dito)
    assert "<@" not in json.dumps(r["mensagens"])  # na tela do Mestre, só o quadro
    luta.rest.clear()
    assert web("comando", {"passo": 1}, "combate_vez")[0] == 200  # em "Só aqui", nada vai para o Discord
    assert not [c for m, c, _ in luta.rest if c.endswith("/messages")]


def test_nome_com_everyone_nao_chama_ninguem(luta):
    bot.combate.monstros[0]["nome"] = "@everyone"
    bot.combate.gravar()
    passar(luta)
    a = passar(luta)
    assert a["allowed_mentions"].get("parse") == [] and not a["allowed_mentions"].get("users")


def test_tirar_quem_esta_na_vez_chama_o_proximo(luta):
    passar(luta)
    passar(luta)  # Vulto
    luta.enviados.clear()
    clicar(luta, toque_de("tir"), 3, [bot.telas.codigo("Vulto")], quem=MESTRE)
    assert guardado(luta)["vez"] == "j:bia" and publicos(luta)[-1]["content"] == f"<@{OUTRO}>, é a sua vez!"


def test_quem_joga_sai_da_luta_na_propria_vez(luta):
    passar(luta)
    luta.enviados.clear()
    clicar(luta, toque_de("jog"), 3, [bot.telas.codigo("bia")], quem=MESTRE)
    assert guardado(luta)["vez"] == "m:Vulto" and "Vulto" in publicos(luta)[-1]["embeds"][0]["title"]


# --- terminei ----------------------------------------------------------------------
def test_quem_joga_termina_e_o_proximo_e_chamado(luta):
    a = passar(luta)
    r, foram = tocar(luta, a, "Terminei", JOGADORA)
    assert guardado(luta)["vez"] == "m:Vulto"
    primeiro = (r or foram[0][1])
    assert primeiro["type"] == 7 and primeiro["data"]["components"] == []  # o aviso velho perde os botões
    assert "Vulto" in publicos(luta)[-1]["embeds"][0]["title"]


def test_o_mestre_tambem_termina_a_vez_de_quem_saiu_da_sala(luta):
    tocar(luta, passar(luta), "Terminei", MESTRE)
    assert guardado(luta)["vez"] == "m:Vulto"


def test_outro_jogador_nao_termina_a_vez_de_ninguem(luta):
    a, antes = passar(luta), guardado(luta)
    r, foram = tocar(luta, a, "Terminei", OUTRO)
    assert guardado(luta) == antes and r["data"]["flags"] & 64 and luta.f.nome in r["data"]["content"] and not foram


def test_dois_toques_e_aviso_de_ontem_nao_pulam_ninguem(luta):
    a = passar(luta)
    tocar(luta, a, "Terminei", JOGADORA)
    depois = guardado(luta)
    r, foram = tocar(luta, a, "Terminei", JOGADORA)
    assert guardado(luta) == depois and not [x for x in publicos(luta) if "Vez de" in json.dumps(x, ensure_ascii=False)]
    assert "já passou" in json.dumps([r, foram], ensure_ascii=False)


def test_dois_terminei_no_mesmo_instante_passam_uma_vez(luta, monkeypatch):
    a = passar(luta)
    ler, juntos, vezes = luta.banco.mudancas, threading.Barrier(2, timeout=5), []

    def lido(versoes):
        r = ler(versoes)
        if len(vezes) < 2:
            vezes.append(1)
            juntos.wait()
        return r
    monkeypatch.setattr(luta.banco, "mudancas", lido)
    fios = [threading.Thread(target=clicar, args=(luta, nomes(a)["Terminei"]), kwargs={"quem": q}) for q in (JOGADORA, MESTRE)]
    [f.start() for f in fios]
    [f.join(20) for f in fios]
    assert guardado(luta)["vez"] == "m:Vulto"


def test_terminei_depois_que_o_combate_acabou(luta):
    a = passar(luta)
    bot.combate.encerrar(bot.versoes())
    r, foram = tocar(luta, a, "Terminei", JOGADORA)
    assert "já passou" in json.dumps([r, foram], ensure_ascii=False) and not guardado(luta)["aberto"]


@pytest.mark.parametrize("nome", ["t:", "t:xx::", "t:fim", "t:fim:zz:", "t:fic:zz:zz", "t:meu"])
def test_nome_estragado_nao_muda_nada(luta, nome):
    passar(luta)
    antes = guardado(luta)
    luta.enviados.clear()
    r = clicar(luta, nome, quem=JOGADORA)
    assert guardado(luta) == antes and "Algo deu errado" not in json.dumps([r, luta.enviados], ensure_ascii=False)


# --- o cartão ----------------------------------------------------------------------
def cartao(m, quem=JOGADORA, aviso=None):
    """Toca em Meu turno e devolve o celular de quem tocou, com o cartão aberto."""
    r, foram = tocar(m, aviso or passar(m), "Me preparar" if aviso and "Me preparar" in nomes(aviso) else "Meu turno", quem)
    dados = (r or foram[-1][1])["data"]
    assert dados["flags"] == nuvem.TELA_V2 | 64  # só quem tocou vê
    conferir_limites(dados["components"])
    c = Celular(m, quem)
    c.pecas = dados["components"]
    return c


def test_o_cartao_diz_o_que_da_para_fazer(luta):
    c = cartao(luta)
    assert "É a sua vez" in c.texto and "30 pés (9 m, 6 quadrados)" in c.texto
    for frase in ("Disparada", "Esquivar", "Desengajar", "Ataque de oportunidade"):
        assert frase in c.texto
    assert {"Atacar", "Terminei", "Voltar"} <= set(c.botoes)
    c.tocar("Atacar")
    assert "Rapieira" in c.texto and "Início" in c.texto + "".join(c.botoes) or "Voltar" in c.botoes


def test_ler_uma_acao_abre_a_regra_e_nao_gasta_nada(luta):
    c, antes = cartao(luta), guardado(luta)
    c.escolher("Esquivar")
    assert "Esquivar" in c.texto and guardado(luta) == antes and not c.publicos


def test_terminei_no_cartao(luta):
    c = cartao(luta)
    luta.enviados.clear()
    c.tocar("Terminei")
    assert guardado(luta)["vez"] == "m:Vulto" and "Vulto" in publicos(luta)[-1]["embeds"][0]["title"] and "terminou" in c.texto


def test_fora_da_vez_o_cartao_ajuda_a_se_preparar_mas_nao_termina(luta):
    c = cartao(luta, OUTRO)
    assert "Terminei" not in c.botoes and f"Agora é a vez de {luta.f.nome}" in c.texto and "É a sua vez" not in c.texto


def test_sem_combate_o_cartao_abre_pelo_inicio(mesa):  # noqa: F811
    c = Celular(mesa).abrir().tocar("Meu turno")
    assert "Disparada" in c.texto and "Terminei" not in c.botoes


def test_quem_nao_tem_ficha_recebe_explicacao(luta):
    assert "ainda não tem ficha" in cartao(luta, 999).texto


def test_o_mestre_ve_o_cartao_de_quem_esta_jogando(luta):
    assert luta.f.nome in cartao(luta, MESTRE).texto


def feito(m, muda):
    trocar(m, muda)
    return Celular(m).abrir().tocar("Meu turno")


def com_tracos(nivel, classe, *quais):
    def muda(c):
        c["details"]["classes"] = [{"name": classe, "level": nivel, "hitDie": "d8", "isStartingClass": True}]
        c["traits"] = {"class": [{"name": n, "level": 1} for n in quais], "species": [], "subclass": [], "feats": []}
    return muda


@pytest.mark.parametrize("classe, traco, tipo, dito", [
    ("Barbarian", "Rage", "bônus", "Fúria"), ("Rogue", "Cunning Action", "bônus", "Ação Ardilosa"), ("Fighter", "Second Wind", "bônus", "Retomar o Fôlego"),
    ("Druid", "Wild Shape", "ação", "Forma Selvagem"), ("Paladin", "Lay On Hands", "ação", "Cura pelas Mãos"), ("Rogue", "Uncanny Dodge", "reação", "Esquiva Sobrenatural"),
    ("Barbarian", "Reckless Attack", "ataque", "Ataque Descuidado"), ("Bard", "Bardic Inspiration", "bônus", "Inspiração de Bardo"), ("Monk", "Ki", "bônus", "Rajada de Golpes")])
def test_cada_traco_aparece_no_lugar_certo(mesa, classe, traco, tipo, dito):  # noqa: F811
    texto = feito(mesa, com_tracos(5, classe, traco)).texto
    linhas = {"ação": "UMA ação", "bônus": "UMA ação bônus", "reação": "UMA reação", "ataque": "Junto do ataque"}
    pedacos = re.split(r"(?=\*\*(?:UMA ação bônus|UMA ação|UMA reação|Junto do ataque))", texto)
    onde = next(p for p in pedacos if p.startswith(f"**{linhas[tipo]}"))
    assert dito in onde, texto


def test_sem_acao_bonus_o_cartao_diz(mesa):  # noqa: F811
    assert "Você não tem nenhuma agora" in feito(mesa, com_tracos(1, "Wizard")).texto


def test_traco_desconhecido_nao_ganha_explicacao_inventada(mesa):  # noqa: F811
    assert "Ram" not in feito(mesa, com_tracos(2, "Bard", "Ram", "Lucky", "Archer")).texto


def test_a_pagina_de_cada_traco_diz_o_mesmo_que_a_tabela():
    fala = {"acao": r"\bação\b", "bonus": r"ação bônus", "reacao": r"reação", "junto": r"ataque|acert"}
    for traco, lista in turno.TRACOS.items():
        for tipo, pagina, _ in lista:
            i = turno.pagina(bot, pagina)
            assert i is not None, (traco, pagina)
            assert re.search(fala[tipo], bot.regras.entradas[i]["texto"], re.I), (traco, pagina, tipo)
    for nome in (*turno.ACOES, *turno.OUTRAS):
        assert turno.pagina(bot, nome) is not None, nome


def com_magias(**muda):
    def m(c):
        c["details"]["classes"] = [{"name": "Druid", "level": 3, "hitDie": "d8", "isStartingClass": True}]
        c["magic"] = {"spellcastingAbility": "wisdom", "spellSlots": {"level1": {"max": 4, "remaining": muda.get("restam", 4)}}, "spells": [
            {"name": "Healing Word", "level": 1, "prepared": True}, {"name": "Shield", "level": 1, "prepared": True}, {"name": "Thunderwave", "level": 1, "prepared": True},
            {"name": "Goodberry", "level": 1, "prepared": False}, {"name": "Fire Bolt", "level": 0}]}
        c["combat"]["hitPoints"] = {"current": muda.get("pv", 20), "maximum": 20, "temporary": 0}
    return m


def test_magias_de_acao_bonus_e_de_reacao(mesa):  # noqa: F811
    texto = feito(mesa, com_magias()).texto
    bonus, reacao = texto.index("UMA ação bônus"), texto.index("UMA reação")
    assert bonus < texto.index("Palavra Curativa") < reacao < texto.index("Égide") and "Bons Frutos" not in texto


def test_sem_espaco_a_magia_nao_e_oferecida(mesa):  # noqa: F811
    texto = feito(mesa, com_magias(restam=0)).texto
    assert "Palavra Curativa" not in texto and "Égide" not in texto


@pytest.mark.parametrize("condicao, dito", [("Grappled", "**0 pés**"), ("Restrained", "**0 pés**"), ("Prone", "Levantar")])
def test_condicao_muda_o_quanto_anda(mesa, condicao, dito):  # noqa: F811
    assert dito in feito(mesa, lambda c: c.update(activeConditions=[condicao])).texto


@pytest.mark.parametrize("nivel, pes", [(1, "30 pés"), (2, "15 pés (4,5 m, 3 quadrados)"), (5, "0 pés")])
def test_exaustao_corta_o_deslocamento(mesa, nivel, pes):  # noqa: F811
    assert pes in feito(mesa, lambda c: c["combat"].update(exhaustion=nivel)).texto


def test_incapacitado_nao_age(mesa):  # noqa: F811
    c = feito(mesa, lambda c: c.update(activeConditions=["Stunned"]))
    assert "não pode agir nem reagir" in c.texto and "Disparada" not in c.texto and "Atacar" not in c.botoes


def test_com_zero_pv_so_o_teste_contra_a_morte(mesa):  # noqa: F811
    c = feito(mesa, com_magias(pv=0))
    assert "Contra a morte" in c.botoes and "Atacar" not in c.botoes and "Disparada" not in c.texto


# --- não sei o que fazer -----------------------------------------------------------
def test_sugestoes_com_o_porque(mesa):  # noqa: F811
    bem = feito(mesa, com_magias()).tocar("Me dê uma ideia").texto
    assert "em média" in bem and "Esquivar" not in bem and "Onda Trovejante" in bem and "espaço de 1º nível" in bem
    mal = Celular(mesa).abrir()
    mal = feito(mesa, com_magias(pv=8)).tocar("Me dê uma ideia").texto
    assert "8 de 20 PV" in mal and "Esquivar" in mal and "Palavra Curativa" in mal and mal.count("**") // 2 <= 5


def test_sugestao_nao_fala_dos_monstros(luta):
    bot.combate.monstros[0] |= {"pv": [3], "ca": 9}
    bot.combate.gravar()
    c = cartao(luta).tocar("Me dê uma ideia")
    assert "Vulto" not in c.texto and "ampiro" not in c.texto and "opç" in c.texto


def test_quem_so_tem_o_corpo_ainda_recebe_uma_sugestao(mesa):  # noqa: F811
    def muda(c):
        c["equipment"]["weapons"] = []
        c["equipment"].pop("items", None)
        c["magic"] = {}
    assert "Ajudar" in feito(mesa, muda).tocar("Me dê uma ideia").texto


# --- quedas ------------------------------------------------------------------------
def test_banco_lento_o_cartao_continua_particular(lento, monkeypatch):  # noqa: F811
    monkeypatch.setattr(nuvem, "PACIENCIA", 0.05)
    lento.enviados.clear()
    clicar(lento, "t:meu::", quem=JOGADORA)
    assert lento.enviados[0][1]["type"] == 6 and lento.enviados[-1][1]["flags"] & 64 and lento.enviados[-1][1]["flags"] & nuvem.TELA_V2
    assert "@original" not in passos(lento)  # o aviso da mesa inteira não vira o cartão de uma pessoa


def test_banco_que_nao_grava_nao_passa_a_vez(luta, monkeypatch):
    a, antes = passar(luta), guardado(luta)

    def caiu(*_):
        raise OSError("senha-do-banco")
    with monkeypatch.context() as m:
        m.setattr(luta.banco, "gravar", caiu)
        r, foram = tocar(luta, a, "Terminei", JOGADORA)
    assert guardado(luta) == antes and "senha" not in json.dumps([r, foram]) and not publicos(luta)
    tocar(luta, a, "Terminei", JOGADORA)
    assert guardado(luta)["vez"] == "m:Vulto"
