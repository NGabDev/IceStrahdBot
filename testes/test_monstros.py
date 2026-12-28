"""Monstros do SRD 5.1: só o Mestre vê, números iguais aos da referência, busca em português e em inglês."""
import asyncio
import json
import re
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

import bot
from test_bot import interacao

REF = Path(__file__).resolve().parents[2] / "referencias" / "srd51" / "5e-SRD-Monsters.json"
com_srd = pytest.mark.skipif(not REF.exists(), reason="sem a referência do SRD 5.1 neste PC")


def ver(nome, mestre=True):
    it = interacao(9, mestre=mestre)
    it.followup.send = AsyncMock()
    asyncio.run(bot.mestre_monstro.callback(it, nome))
    return it


@pytest.mark.parametrize("busca, ingles", [
    ("goblin", "Goblin"), ("Zumbi", "Zombie"), ("esqueleto", "Skeleton"), ("lobo", "Wolf"), ("lobo atroz", "Dire Wolf"), ("urso coruja", "Owlbear"),
    ("dragão vermelho adulto", "Adult Red Dragon"), ("dragao vermelho adulto", "Adult Red Dragon"), ("esqeuleto", "Skeleton"),
    ("carniçal", "Ghoul"), ("enxame de ratos", "Swarm of Rats"), ("giant spider", "Giant Spider"), ("aranha gigante", "Giant Spider")])
def test_acha_monstro_em_portugues_ingles_e_com_erro(busca, ingles):
    assert bot.monstros.buscar(busca)[0]["en"] == ingles


def test_lista_filtra_por_nd_e_tipo():
    achados = bot.monstros.buscar("nd 1/4 morto-vivo", 25)
    assert {"Zombie", "Skeleton"} <= {m["en"] for m in achados}
    assert all(m["nd"] == "1/4" and m["tipo"] == "morto-vivo" for m in achados)


def test_monstro_e_secreto_e_cabe_no_discord():
    for m in bot.monstros.todos:
        it = ver(m["nome"])
        envios = [it.response.send_message.call_args, *it.followup.send.call_args_list]
        assert all(c.kwargs["ephemeral"] is True for c in envios), m["nome"]
        quadros = [c.kwargs["embed"] for c in envios]
        assert all(len(e.description) <= 4096 and len(e) <= 6000 for e in quadros)
        assert re.sub(r"\s", "", "".join(e.description for e in quadros)).startswith(re.sub(r"\s", "", m["texto"])), m["nome"]


def test_so_o_mestre_ve_monstro():
    assert bot.mestre_monstro.parent is bot.grupo_mestre
    with pytest.raises(bot.app_commands.MissingPermissions):
        asyncio.run(bot.grupo_mestre.interaction_check(interacao(1)))
    assert asyncio.run(bot.completar_monstro(interacao(1), "goblin")) == []
    assert asyncio.run(bot.completar_monstro(interacao(9, mestre=True), "goblin"))[0].value == "Goblin"


def test_nomes_sao_unicos_e_regra_nao_mostra_monstro():
    nomes = [m["nome"] for m in bot.monstros.todos]
    assert len(set(nomes)) == len(nomes) == 334
    assert not {e["tipo"] for e in bot.regras.entradas} & {"Monstro"}


def test_monstro_desconhecido_explica():
    with pytest.raises(bot.ErroDeFicha, match="SRD"):
        ver("xyzabc")


@com_srd
def test_numeros_dos_monstros_batem_com_o_srd():
    por_en, ruins = {m["en"]: m for m in bot.monstros.todos}, []
    for r in json.loads(REF.read_text("utf-8")):
        t = por_en[r["name"]]["texto"]
        nd = {0.125: "1/8", 0.25: "1/4", 0.5: "1/2"}.get(r["challenge_rating"], str(int(r["challenge_rating"])))
        esperados = [f"**CA:** {r['armor_class'][0]['value']}", f"**PV:** {r['hit_points']} ({r['hit_points_roll']})",
                     f"**ND:** {nd} (", f"Percepção passiva {r['senses']['passive_perception']}"]
        esperados += [f"{sigla} {r[k]} (" for sigla, k in (("FOR", "strength"), ("DES", "dexterity"), ("CON", "constitution"),
                                                          ("INT", "intelligence"), ("SAB", "wisdom"), ("CAR", "charisma"))]
        ruins += [(r["name"], x) for x in esperados if x not in t]
        for a in [a for k in ("special_abilities", "actions", "reactions", "legendary_actions") for a in r.get(k) or []]:
            faltam = set(re.findall(r"\d+d\d+|\d+", a.get("desc", ""))) - set(re.findall(r"\d+d\d+|\d+", t))
            if faltam:
                ruins.append((r["name"], a["name"], faltam))
    assert ruins == []


def test_o_basico_do_combate_esta_em_portugues():
    """Tendência, idiomas e a linha do ataque nunca ficam em inglês; o que falta traduzir vem marcado.

    Os títulos das características ficam de fora: parte deles ainda está em inglês."""
    for m in bot.monstros.todos:
        limpo = "\n".join(re.sub(r"^- \*\*.*?:\*\*", "", l.split("🇬🇧")[0]) for l in m["texto"].split("\n"))
        assert not re.search(r"\b(to hit|Weapon Attack|Spell Attack|lawful|chaotic|unaligned|understands|telepathy|languages?)\b", limpo), m["en"]
        assert not re.search(r"\b(the|with|its|makes|attacks|saving throw|creature)\b", limpo), (m["en"], limpo)


@pytest.mark.parametrize("nome, trecho", [
    ("Dire Wolf", "o alvo faz um teste de resistência de Força CD 13; se falhar, cai"),
    ("Troll", "Faz três ataques: um de mordida e dois de garras"), ("Zombie", "neutro e mau"),
    ("Swarm of Rats", "ou 3 (1d6) de perfuração se o enxame estiver com metade dos PV ou menos"),
    ("Druid", "ou 6 (1d8 + 2) de concussão com *shillelagh*"), ("Duergar", "enquanto estiver aumentado"),
    ("Troll", "Recupera 10 PV no início do turno. Se sofrer dano de ácido ou de fogo"),
    ("Brown Bear", "Faz dois ataques: um de mordida e um de garras")])
def test_trechos_traduzidos(nome, trecho):
    assert trecho in next(m["texto"] for m in bot.monstros.todos if m["en"] == nome)


@com_srd
def test_titulos_das_caracteristicas_em_portugues():
    iguais_nas_duas_linguas = {"Glaive"}
    textos, ficaram = {m["en"]: m["texto"] for m in bot.monstros.todos}, set()
    for r in json.loads(REF.read_text("utf-8")):
        titulos = re.findall(r"^- \*\*(.*?)(?: \((.*)\))?:\*\*", textos[r["name"]], re.M)
        nomes = {re.sub(r" \(.*", "", a["name"]) for k in ("special_abilities", "actions", "reactions", "legendary_actions") for a in r.get(k) or []}
        ficaram |= {t for t, _ in titulos if t in nomes} | {u for _, u in titulos if re.search(r"\b(Form|Only|Turn|Costs|Recharge)\b", u)}
    assert ficaram - iguais_nas_duas_linguas == set()


@com_srd
def test_limite_de_uso_aparece():
    """'Recarga 5-6' e '3 por dia' vêm num campo separado da referência; sem eles o sopro pareceria livre todo turno."""
    textos, sem = {m["en"]: m["texto"] for m in bot.monstros.todos}, []
    for r in json.loads(REF.read_text("utf-8")):
        usos = [a["usage"] for k in ("special_abilities", "actions", "reactions", "legendary_actions") for a in r.get(k) or [] if a.get("usage")]
        t = textos[r["name"]]
        recarga = [u for u in usos if u["type"] == "recharge on roll"]
        por_dia = [u for u in usos if u["type"] == "per day"]
        descanso = [u for u in usos if u["type"] == "recharge after rest"]
        if (len(re.findall(r"^- \*\*.*\(recarga \d(?:-6)?\):", t, re.M)) != len(recarga) or len(re.findall(r"^- \*\*.*\(\d+ por dia\):", t, re.M)) != len(por_dia)
                or len(re.findall(r"^- \*\*.*\(recarrega após descanso", t, re.M)) != len(descanso)):
            sem.append(r["name"])
    assert sem == []
    assert "Sopro de Fogo (recarga 5-6)" in textos["Adult Red Dragon"] and "Resistência Lendária (3 por dia)" in textos["Adult Red Dragon"]


def test_numero_de_distancia_nao_troca_de_lugar():
    """Os números entram na ordem do inglês: se a frase traduzida inverter a ordem, a CD vira distância."""
    trocados = []
    for linha in (Path(bot.__file__).parent / "banco/monstros/moldes.txt").read_text("utf-8").splitlines():
        if " => " not in linha:
            continue
        en, pt = linha.split(" => ", 1)
        a = [bool(re.match(r"[ -](?:ft|feet|foot)\b", en[m.end():])) for m in re.finditer("#", en)]
        b = [m[0] == "{pes}" for m in re.finditer(r"\{pes\}|#", pt)]
        if len(a) != len(b) or any(d and not e for e, d in zip(a, b)):
            trocados.append(en[:90])
        cd_en, cd_pt = ([i for i, m in enumerate(re.finditer(r"\{pes\}|#", t)) if t[:m.start()].endswith(s)] for t, s in ((en, ("DC ", "DC of ")), (pt, "CD ")))
        if cd_en != cd_pt:
            trocados.append("CD: " + en[:90])
    assert trocados == []


@com_srd
def test_magias_dos_monstros_em_portugues_e_completas():
    textos, erros = {m["en"]: m["texto"] for m in bot.monstros.todos}, []
    for r in json.loads(REF.read_text("utf-8")):
        for a in r.get("special_abilities") or []:
            if s := a.get("spellcasting"):
                linha = next((l for l in textos[r["name"]].splitlines() if l.startswith(("- **Conjuração", "- **Magia Inata"))), "")
                if "🇬🇧" in linha or not linha:
                    erros.append((r["name"], "inglês"))
                elif len(re.findall(r"\*([^*]+)\*", re.sub(r"\*\*[^*]+\*\*", "", linha))) < len({x["name"] for x in s["spells"]}):
                    erros.append((r["name"], "faltou magia"))
                elif s.get("dc") and f"DC {s['dc']}" in a["desc"] and f"CD {s['dc']}" not in linha:
                    erros.append((r["name"], "CD"))
                elif any(f"{q} espaço" not in linha for q in (s.get("slots") or {}).values() if q):
                    erros.append((r["name"], "espaços"))
    assert erros == []


@com_srd
def test_nenhuma_ficha_tem_trecho_em_ingles():
    assert [m["nome"] for m in bot.monstros.todos if "🇬🇧" in m["texto"]] == []


@pytest.mark.parametrize("digitado, esperado", [
    ("vampiro", "Vampiro, forma de vampiro"), ("Vampire", "Vampiro, forma de vampiro"), ("vampiro névoa", "Vampiro, forma de névoa"),
    ("cria de vampiro", "Cria de Vampiro"), ("lobisomem", "Lobisomem, forma híbrida"), ("homem-rato", "Homem-rato, forma híbrida"), ("múmia", "Múmia"),
])
def test_nome_sem_a_forma_abre_o_proprio_monstro(digitado, esperado):
    """'vampiro' + Enter abria a Cria de Vampiro (ND 5) no lugar do Vampiro (ND 13)."""
    assert bot.monstros.buscar(digitado)[0]["nome"] == esperado


def test_ca_por_magia_ou_condicao_em_portugues():
    ingles = re.compile(r"\b(Mage|Armor|Barkskin|Shield|Prone|with|while)\b", re.I)
    assert [m["nome"] for m in bot.monstros.todos if ingles.search(m["texto"].split("**PV")[0])] == []


def test_imunidade_a_condicao_nao_repete():
    """A fonte repete Blinded no lugar de Deafened em 6 monstros."""
    linhas = [linha for m in json.loads((Path(bot.__file__).parent / "dados" / "monstros.json").read_text("utf-8")) for linha in m["texto"].split("\n") if linha.startswith("**Imune às condições:**")]
    assert len(linhas) > 80
    for linha in linhas:
        nomes = linha.split(":** ")[1].split(", ")
        assert len(nomes) == len(set(nomes)), linha
    assert sum("cego" in x and "surdo" in x for x in linhas) >= 6
