"""O que a segunda passagem do QA achou: cada teste é um passo que dava errado."""
import json
import re

import pytest

import bot
from icebot import dados, turno
from icebot.fichas import ErroDeFicha, Ficha
from celular import Celular
from test_bot import dados_ficha
from test_nuvem import JOGADORA, MESTRE, OUTRO, clicar, mesa, toque_de, usar  # noqa: F401 (mesa é fixture)
from test_sua_vez import cartao, com_magias, feito, guardado, luta, nomes, passar, publicos, tocar  # noqa: F401 (luta é fixture)
from test_telas import cel, maga, trocar  # noqa: F401 (cel é fixture)


def conjuradora(nivel, espacos, *magias, pv=20, classe="Wizard"):
    def muda(c):
        com_magias(pv=pv)(c)
        c["details"]["classes"] = [{"name": classe, "level": nivel, "hitDie": "d8", "isStartingClass": True}]
        c["combat"]["weapons"] = []
        c["magic"] = {"spellcastingAbility": "intelligence", "spellSlots": {f"level{n}": {"max": 3, "remaining": 3} for n in espacos},
                      "spells": [{"name": n, "level": q, "prepared": True, "concentration": conc} for n, q, conc in magias]}
    return muda


def ideia(m, muda):
    return feito(m, muda).tocar("Me dê uma ideia").texto


# --- 1: a sugestão tem de servir no turno ------------------------------------------
@pytest.mark.parametrize("magia, nivel", [("Contact Other Plane", 5), ("Glyph of Warding", 3), ("Prayer of Healing", 2), ("Hellish Rebuke", 1), ("Dimension Door", 4)])
def test_nao_sugere_magia_que_nao_serve_no_turno(mesa, magia, nivel):  # noqa: F811
    assert bot.nome_da_magia(magia) not in ideia(mesa, conjuradora(9, (1, 2, 3, 4, 5), (magia, nivel, False), pv=5))


def test_sugere_a_de_acao_e_diz_o_espaco_que_gasta(mesa):  # noqa: F811
    texto = ideia(mesa, conjuradora(5, (3,), ("Magic Missile", 1, False)))
    assert "Mísseis Mágicos" in texto and "gasta um espaço de 3º nível" in texto and "18 de dano" in texto  # cinco dardos de 1d4+1: 17,5


def test_cura_de_acao_bonus_diz_que_e_bonus(mesa):  # noqa: F811
    assert "ação bônus" in ideia(mesa, conjuradora(3, (1,), ("Healing Word", 1, False), pv=5, classe="Cleric"))


def test_magia_de_nivel_alto_tambem_tem_tempo(mesa):  # noqa: F811
    texto = feito(mesa, conjuradora(13, (7,), ("Divine Word", 7, False), classe="Cleric")).texto
    assert "Palavra Divina" in texto[texto.index("UMA ação bônus"):texto.index("UMA reação")]


def test_magia_sem_tempo_de_turno_e_mesmo_demorada():
    """Quem fica de fora leva minutos ou horas, como a própria página diz."""
    for e in bot.regras.entradas:
        if e["tipo"] == "Magia" and not e["nome"].endswith("(2/2)") and not turno.tempo(e["texto"]):
            assert re.search(r"\d+ (?:minuto|hora)", "\n".join(e["texto"].split("\n")[:6])), e["nome"]


# --- 2: concentração com ataque ----------------------------------------------------
def test_magia_de_ataque_com_concentracao_troca_a_marca(mesa):  # noqa: F811
    trocar(mesa, conjuradora(5, (1, 2, 3), ("Hex", 1, True), ("Witch Bolt", 1, True), classe="Warlock"))
    c = Celular(mesa)
    for ingles in ("Hex", "Witch Bolt"):
        c.abrir().tocar("Magias").escolher(bot.nome_da_magia(ingles)).tocar("Usar 1º")
    assert guardado(mesa)["feridos"]["primeira"]["concentra"]["magia"] == bot.nome_da_magia("Witch Bolt")
    dito = c.publicos[-1]["embeds"][0]["description"]
    assert "Concentração" in dito and bot.nome_da_magia("Hex") in dito


# --- 4: ficha estragada ------------------------------------------------------------
@pytest.mark.parametrize("nivel", [0, -1, 12, 10**12])
def test_espaco_de_pacto_fora_de_1_a_9_e_recusado(nivel):
    d = dados_ficha()
    d["character"]["magic"] = {"spellcastingAbility": "charisma", "pactMagic": {"slotLevel": nivel, "slotsMax": 2, "slotsRemaining": 2}}
    assert all(1 <= n <= 9 for n in Ficha(d).espacos)
    with pytest.raises(ErroDeFicha):
        bot.ensaiar(Ficha(d))


# --- 5: 0 PV já resolvido ----------------------------------------------------------
@pytest.mark.parametrize("natural, dito", [(12, "estável"), (5, "Fale com o Mestre")])
def test_cartao_com_a_morte_ja_resolvida(mesa, monkeypatch, natural, dito):  # noqa: F811
    monkeypatch.setattr(dados.random, "randint", lambda a, b: natural)
    trocar(mesa, com_magias(pv=0))
    c = Celular(mesa).abrir()
    for _ in range(3):
        c.abrir().tocar("Contra a morte")
    texto = c.abrir().tocar("Meu turno").texto
    assert dito in texto and "faça o teste" not in texto


def test_exaustao_6(mesa):  # noqa: F811
    c = feito(mesa, lambda c: c["combat"].update(exhaustion=6))
    assert "Fale com o Mestre" in c.texto and "Disparada" not in c.texto


# --- 6: terminei e o canal não recebeu ---------------------------------------------
def test_terminei_sem_canal_avisa_quem_tocou(luta, monkeypatch):  # noqa: F811
    c = cartao(luta)

    async def nao(*_):
        return False
    monkeypatch.setattr(bot.tela_vez, "dizer", nao)
    c.tocar("Terminei")
    assert guardado(luta)["vez"] == "m:Vulto" and "voz alta" in c.texto and "Vulto" in c.texto


# --- 7, 8, 10: a mesa sabe de quem é a vez, uma vez só -----------------------------
def test_dar_a_vez_duas_vezes_chama_uma(luta):  # noqa: F811
    passar(luta)
    luta.enviados.clear()
    nome, quem = toque_de("dar"), [bot.telas.codigo("j:bia")]
    clicar(luta, nome, 3, quem, quem=MESTRE)
    clicar(luta, nome, 3, quem, quem=MESTRE)
    assert len(publicos(luta)) == 1


def test_voltar_a_vez_chama_de_novo_quem_terminou_sem_querer(luta):  # noqa: F811
    tocar(luta, passar(luta), "Terminei", JOGADORA)
    luta.enviados.clear()
    clicar(luta, toque_de("vez", -1), quem=MESTRE)
    assert publicos(luta)[-1]["content"].startswith(f"<@{JOGADORA}>") and "Terminei" in nomes(publicos(luta)[-1])


def test_desfazer_o_encerrar_diz_de_quem_e_a_vez(luta):  # noqa: F811
    passar(luta)
    clicar(luta, toque_de("enc"), quem=MESTRE)
    luta.enviados.clear()
    clicar(luta, toque_de("des"), quem=MESTRE)
    assert guardado(luta)["aberto"] and publicos(luta)[-1]["content"].startswith(f"<@{JOGADORA}>")


def test_dois_mestres_escolhendo_quem_joga(luta):  # noqa: F811
    velho = toque_de("jog")
    clicar(luta, velho, 3, [bot.telas.codigo("bia")], quem=MESTRE)
    antes = guardado(luta)["jogadores"]
    clicar(luta, velho, 3, [bot.telas.codigo(bot.normalizar(luta.f.nome))], quem=MESTRE)
    assert guardado(luta)["jogadores"] == antes


# --- 9: quem não anda --------------------------------------------------------------
@pytest.mark.parametrize("muda", [{"activeConditions": ["Grappled"]}, {"activeConditions": ["Restrained"]}])
def test_quem_nao_anda_nao_ouve_esquivar_nem_recuar(mesa, muda):  # noqa: F811
    def m(c):
        com_magias(pv=5)(c)
        c.update(muda)
    texto = ideia(mesa, m)
    assert "Esquivar" not in texto and "Desengajar" not in texto and "Palavra Curativa" in texto


def test_mais_de_25_explicacoes_nao_somem(mesa, monkeypatch):  # noqa: F811
    monkeypatch.setitem(turno.TRACOS, "muitos", [("acao", e["nome"].rsplit("(", 1)[-1].rstrip(")"), "") for e in bot.regras.entradas if re.fullmatch(r"Monge \d+|Ladino \d+", e["tipo"])][:30])
    c = feito(mesa, lambda c: c.update(traits={"class": [{"name": "Muitos"}]}))
    assert sum(len(m["options"]) for m in c.menus) > 30
