"""Ataques, dano com resistência e condições dos monstros, lidos do texto da ficha."""
import re

import pytest

import bot
from icebot import luta
from icebot.condicoes import CONDICOES

LIVRO = {m["nome"]: m["texto"] for m in bot.monstros.todos}
ESPECTRO = LIVRO["Espectro"]


def sofre(texto, quanto, tipo, origem="comum", condicoes=()):
    return luta.sofrer(texto, quanto, tipo, origem, condicoes)[0]


# --- ataques -------------------------------------------------------------------
def test_le_os_ataques_do_bandido():
    a, b = luta.golpes(LIVRO["Bandido"])
    assert (a["nome"], a["acerto"], a["danos"]) == ("Cimitarra", 3, [["1d6+1", "corte"]])
    assert (b["nome"], b["acerto"], b["danos"]) == ("Besta Leve", 3, [["1d8+1", "perfuração"]])


def media(dados):
    total = 0
    for sinal, n, lados, fixo in re.findall(r"([+-]?)(?:(\d+)d(\d+)|(\d+))", dados):
        total += (-1 if sinal == "-" else 1) * (int(n) * (int(lados) + 1) / 2 if n else int(fixo))
    return int(total)


def test_todo_ataque_do_livro_vira_botao_com_o_dado_certo():
    quantos = 0
    for nome, texto in LIVRO.items():
        linhas = [l for l in texto.split("\n") if "para acertar" in l and "Atributo:" not in l]
        achados = luta.golpes(texto)
        assert len(achados) == len(linhas), nome
        for linha, g in zip(linhas, achados):
            assert f"{g['acerto']:+d} para acertar" in linha and g["nome"] in linha
            dita = linha.split("Acerto:")[1].split(". ")[0]
            if re.match(r"\s*\d", dita):
                assert g["danos"], (nome, linha)
            for opcao in [g["danos"], *(o["danos"] for o in g["outros"])]:
                for dados, tipo in opcao:
                    assert tipo in luta.TIPOS and re.search(rf"\b{max(1, media(dados))}\b", linha), (nome, g)
            escritos = len(re.findall(r"\d+ \(\d+d\d+[^)]*\) de |(?<![\d(d] )\b\d+ de (?=perf|corte|conc)", dita))
            assert sum(len(o) for o in [g["danos"], *(o["danos"] for o in g["outros"])]) >= min(escritos, 1), (nome, linha)
            quantos += 1
    assert quantos > 500


def test_dano_extra_e_duas_maos():
    g = next(g for t in LIVRO.values() for g in luta.golpes(t) if g["outros"] and "duas mãos" in g["outros"][0]["quando"])
    assert g["danos"] and g["outros"][0]["danos"] != g["danos"]
    assert any(len(g["danos"]) == 2 for t in LIVRO.values() for g in luta.golpes(t))


def test_dano_que_vale_nos_dois_jeitos_de_segurar():
    for nome, extra in (("Azer", ["1d6", "fogo"]), ("Erínia", ["3d8", "veneno"]), ("Salamandra", ["1d6", "fogo"])):
        g = next(g for g in luta.golpes(LIVRO[nome]) if g["outros"])
        assert extra in g["danos"] and extra in g["outros"][0]["danos"], nome
        assert "duas mãos" in g["outros"][0]["quando"] and len(g["danos"]) == 2
    djinni = next(g for g in luta.golpes(LIVRO["Djinni"]) if g["danos"])
    assert djinni["danos"][1] == ["1d6", "elétrico"] and "trovão" in djinni["efeito"]


def test_nenhum_dado_de_dano_fica_para_tras():
    for nome, texto in LIVRO.items():
        for g, linha in zip(luta.golpes(texto), [l for l in texto.split("\n") if "para acertar" in l and "Atributo:" not in l]):
            escritos = [d.replace(" ", "") for d in re.findall(r"\((\d+d\d+[^)]*)\)", linha.split("Acerto:")[1].split(". ")[0])]
            lidos = [d for o in [g["danos"], *(o["danos"] for o in g["outros"])] for d, _ in o]
            assert set(escritos) <= set(lidos), (nome, linha)


def test_le_ataque_escrito_pelo_mestre():
    [g] = luta.golpes("**Clava:** +4 para acertar. Acerto: 2d6+2 de concussão mais 1d4 de fogo.")
    assert g["nome"] == "Clava" and g["danos"] == [["2d6+2", "concussão"], ["1d4", "fogo"]]
    [g] = luta.golpes("- **Toque:** +4 para acertar")
    assert g["danos"] == []
    assert luta.golpes("texto qualquer") == [] and luta.golpes("") == []


# --- dano (PHB, PDF 198) ---------------------------------------------------------
def test_espectro_toma_espadada():
    assert sofre(ESPECTRO, 9, "corte") == 4  # metade, arredondada para baixo
    assert sofre(ESPECTRO, 9, "corte", "prata") == 4  # prata comum ainda não é mágica
    assert sofre(ESPECTRO, 9, "corte", "magica") == 9
    assert sofre(ESPECTRO, 9, "necrótico") == 0 and sofre(ESPECTRO, 9, "veneno") == 0
    assert sofre(ESPECTRO, 9, "radiante") == 9 and sofre(ESPECTRO, 9, "fogo", "magia") == 4
    assert "metade" in luta.sofrer(ESPECTRO, 9, "corte", "comum")[1]


def test_prata_adamante_e_vulnerabilidade():
    sem_prata = next(t for t in LIVRO.values() if "**Imune a:** concussão, perfuração e corte de armas não mágicas que não sejam de prata" in t)
    assert [sofre(sem_prata, 10, "corte", o) for o in ("comum", "prata", "magica", "adamante", "magia", "outro")] == [0, 10, 10, 0, 10, 10]
    golem = next(t for t in LIVRO.values() if "que não sejam de adamante" in t and "**Imune a:**" in t)
    assert sofre(golem, 10, "corte", "adamante") == 10 and sofre(golem, 10, "corte", "prata") == 0
    esqueleto = LIVRO["Esqueleto"]
    assert sofre(esqueleto, 7, "concussão") == 14 and sofre(esqueleto, 7, "veneno") == 0


def test_petrificado_resiste_a_tudo_e_resistencia_nao_soma():
    assert sofre(LIVRO["Bandido"], 9, "fogo", "magia", ["petrified"]) == 4
    assert sofre(ESPECTRO, 9, "corte", "comum", ["petrified"]) == 4
    assert sofre(LIVRO["Esqueleto"], 7, "concussão", "comum", ["petrified"]) == 6  # metade (3), depois o dobro


def test_dano_de_magia_e_regra_que_o_bot_nao_decide():
    arquimago = LIVRO["Arquimago"]
    assert sofre(arquimago, 10, "fogo", "magia") == 5 and sofre(arquimago, 10, "fogo", "outro") == 10
    rakshasa = next(t for t in LIVRO.values() if "empunhadas por criaturas boas" in t)
    valor, nota = luta.sofrer(rakshasa, 10, "perfuração", "magica")
    assert valor == 10 and "criaturas boas" in nota  # avisa, quem decide é o Mestre


def test_toda_defesa_do_livro_e_entendida():
    for nome, texto in LIVRO.items():
        d = luta.defesas(texto)
        for lista in (d["imune"], d["resistente"], d["vulneravel"]):
            for tipos, *_ in lista:
                assert tipos, nome
        for linha in re.findall(r"^\*\*Imune às condições:\*\* (.+)$", texto, re.M):
            nomes = linha.split(", ")
            assert len(nomes) == len(set(nomes)) == len(luta.imune_a(texto)), (nome, linha)


# --- condições ---------------------------------------------------------------------
def test_imunidade_a_condicao():
    assert {"poisoned", "exhaustion", "prone"} <= luta.imune_a(ESPECTRO) and luta.imune_a(LIVRO["Bandido"]) == set()
    assert "poisoned" in luta.imune_a(LIVRO["Bandido"], ["petrified"])


def test_toda_condicao_explica_o_efeito():
    assert set(luta.EFEITOS) == set(CONDICOES) | {"exhaustion"}
    assert all(len(e) > 20 and "PDF 29" in e for e in luta.EFEITOS.values())


@pytest.mark.parametrize("ruim", [("corte", "nada"), ("sorvete", "comum")])
def test_tipo_ou_origem_desconhecida(ruim):
    with pytest.raises(ValueError):
        luta.sofrer(ESPECTRO, 5, *ruim)


def ficha_de(frase, *nomes, longe=()):
    linhas = [f"- **{n}:** Ataque {'à distância' if n in longe else 'corpo a corpo'} com arma: +3 para acertar, {'distância' if n in longe else 'alcance'} 5 pés, um alvo. Acerto: 4 (1d6 + 1) de corte." for n in nomes]
    return "\n".join([f"- **Ataques Múltiplos:** {frase}", *linhas])


@pytest.mark.parametrize("frase, nomes, longe, vezes", [
    ("Faz dois ataques corpo a corpo.", ("Pancada", "Arco"), ("Arco",), [2, 1]),
    ("Faz três ataques corpo a corpo ou dois à distância.", ("Lança", "Arco"), ("Arco",), [3, 2]),
    ("Faz três ataques: um de mordida e dois de garras.", ("Mordida", "Garra"), (), [1, 2]),
    ("Faz três ataques: um de mordida e dois de garras ou de espada grande.", ("Mordida", "Garras", "Espada Grande"), (), [1, 2, 2]),
    ("Faz dois ataques; só um deles pode ser mordida.", ("Ataque Desarmado", "Mordida"), (), [2, 1]),
    ("Faz dois ataques com arma; um deles pode ser com a besta de mão.", ("Espada Curta", "Besta de Mão"), ("Besta de Mão",), [2, 1]),
    ("Faz três ataques corpo a corpo: dois com a cimitarra e um com a adaga. Ou faz dois ataques à distância com as adagas.", ("Cimitarra", "Adaga"), (), [2, 2]),
    ("Faz três ataques corpo a corpo (um com o cabelo de cobras e dois com a espada curta) ou dois ataques à distância com o arco longo.",
     ("Cabelo de Cobras", "Espada Curta", "Arco Longo"), ("Arco Longo",), [1, 2, 2]),
    ("Faz dois ataques corpo a corpo ou usa o Raio de Choque duas vezes.", ("Espada", "Raio de Choque"), ("Raio de Choque",), [2, 2]),
    ("Faz dois ataques, com as garras ou com a glaive.", ("Garras", "Glaive"), (), [2, 2]),
    ("Faz dois ataques corpo a corpo, cada um com uma arma diferente.", ("Mordida", "Clava"), (), [1, 1]),
    ("Faz 1d4 ataques de Toque Podre.", ("Toque Podre",), (), [1]),
    ("Pode fazer sete ataques: seis com as espadas longas e um com a cauda.", ("Espada Longa", "Cauda"), (), [6, 1]),
    ("Faz quatro ataques com os tendões (tendrils), usa Puxar (Reel) e faz um ataque de mordida.", ("Tendão", "Mordida"), (), [4, 1]),
    ("Faz três ataques.", ("Espada", "Arco"), ("Arco",), [3, 3]),
])
def test_quantas_vezes_cada_ataque(frase, nomes, longe, vezes):
    texto = ficha_de(frase, *nomes, longe=longe)
    assert [g["vezes"] for g in luta.golpes(texto)] == vezes
    assert luta.multiplos(texto) == frase


def test_sem_ataques_multiplos_e_um_so():
    texto = ficha_de("x", "Garra").split("\n")[1]
    assert luta.multiplos(texto) == "" and luta.golpes(texto)[0]["vezes"] == 1
