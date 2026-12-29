import asyncio
import copy
import json
import os
import random
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

import bot
from icebot.analise import analisar, pv_esperado
from icebot.dados import ErroDeDado, rolar, rolar_d20
from icebot.fichas import ATRIBUTOS, PERICIAS, Arquivo, ErroDeFicha, Ficha

RAIZ = Path(__file__).resolve().parent.parent


def dados_ficha(nome="Teste"):
    """Ladina Pequenina 5 inventada: Des 18 (+4), proficiência +3."""
    notas = dict(zip(ATRIBUTOS, (10, 18, 14, 10, 12, 8)))
    return {"character": {
        "ruleset": "2014",
        "details": {"name": nome, "species": "Halfling",
                    "classes": [{"name": "Rogue", "subclass": "Thief", "level": 5, "hitDie": "d8", "isStartingClass": True}]},
        "attributes": {k: {"score": v, "savingThrowProficiency": k in ("dexterity", "intelligence")} for k, v in notas.items()},
        "skills": {k: {"proficiency": k in ("stealth", "perception"), "expertise": k == "stealth", "bonus": 0} for k in PERICIAS},
        "combat": {"speed": {"walk": 30}, "armorClass": 15, "hitPoints": {"maximum": 38, "current": 38}, "initiative": 0,
                   "armor": [{"name": "Leather", "baseAC": 11, "type": "light", "magicBonus": 0, "equipped": True}],
                   "weapons": [
                       {"name": "Rapier", "damage": "1d8", "isFinesse": True, "isProficient": True, "damageType": "Piercing"},
                       {"name": "Quarterstaff", "damage": "1d6", "properties": "Versatile", "isProficient": True}]},
        "traits": {"species": [{"name": "Lucky"}]},
        "equipment": {"currency": {"gold": 7}, "items": [{"name": "Carta secreta", "quantity": 2, "weight": 1.5}]},
        "magic": {"spellcastingAbility": None}, "pendingActions": [],
        "personality": dict.fromkeys(("traits", "ideals", "bonds", "flaws", "backstory"), "ok"),
    }}


@pytest.fixture
def ficha():
    return Ficha(dados_ficha())


class Fixo:
    def __init__(self, *v): self.v = list(v)
    def randint(self, a, b): return self.v.pop(0)


def test_dados():
    assert rolar("2d6+3-1", rng=Fixo(4, 5)).total == 11
    assert rolar("4d6k3", rng=Fixo(1, 6, 5, 4)).total == 15
    assert rolar("2d20kl1", rng=Fixo(9, 3)).total == 3
    assert rolar("1d8+4", critico=True, rng=Fixo(8, 7)).total == 19
    assert all(3 <= rolar("1d6+2", rng=random.Random(s)).total <= 8 for s in range(200))


@pytest.mark.parametrize("ruim", ["", "abc", "2d", "d1", "101d6", "60d6+60d6", "1d1001", "2d6k3", "2d6 3d", "1d6++2", "9" * 200])
def test_dados_invalidos(ruim):
    with pytest.raises(ErroDeDado):
        rolar(ruim)


def test_d20():
    assert rolar_d20(5, 1, rng=Fixo(3, 17)).total == 22
    assert rolar_d20(5, -1, rng=Fixo(3, 17)).total == 8
    assert rolar_d20(0, 0, sortudo=True, rng=Fixo(1, 12)).natural == 12
    assert rolar_d20(0, 0, rng=Fixo(1)).falha_critica
    assert bot.somar_vantagem(1, True) == 0 and bot.somar_vantagem(0, True) == -1 and bot.somar_vantagem(1) == 1


def test_bonus(ficha):
    assert ficha.proficiencia == 3
    assert ficha.pericia("stealth") == 10 and ficha.pericia("perception") == 4 and ficha.pericia("arcana") == 0
    assert ficha.salvaguarda("dexterity") == 7 and ficha.salvaguarda("charisma") == -1
    assert ficha.ataque(ficha.arma("rapier")) == (7, "1d8+4")
    assert ficha.ataque(ficha.arma("Quarterstaff"), True) == (3, "1d8")
    assert ficha.sortudo and ficha.peso == 3


def test_analise(ficha):
    assert pv_esperado(ficha) == 38 and analisar(ficha) == ([], [])
    d = dados_ficha()
    c = d["character"]
    c["combat"]["hitPoints"]["maximum"] = 40
    c["combat"]["armorClass"] = 18
    c["attributes"]["dexterity"]["savingThrowProficiency"] = False
    c["pendingActions"] = [{"type": "choose-expertise", "title": "Choose Expertise"}, {"type": "review-features", "title": "x"},
                           {"type": "choose-skills", "title": "y", "dismissedAt": 1}]
    corrigir, confirmar = analisar(Ficha(d))
    assert len(corrigir) == 3 and len(confirmar) == 1 and "38" in corrigir[0]


@pytest.mark.parametrize("bruto", [b"", b"[]", b"{}", b"nao", b'{"character": 3}', b"\xff\xfe", b"[" * 100000])
def test_arquivo_ruim(bruto):
    with pytest.raises(ErroDeFicha):
        Ficha.de_bytes(bruto)


def test_arquivo_e_vinculos(tmp_path):
    a = Arquivo(tmp_path / "f", tmp_path / "v.json")
    a.salvar(Ficha(dados_ficha("../../Fuga Ágil")))
    assert [p.name for p in (tmp_path / "f").rglob("*.json") if p.parent.name == "f"] == ["fuga_agil.json"]
    a.vincular(1, "../../Fuga Ágil")
    a.vincular(2, "fuga agil")
    b = Arquivo(tmp_path / "f", tmp_path / "v.json")
    assert b.do_jogador(1) is None and b.do_jogador(2).nome == "../../Fuga Ágil"


@pytest.mark.parametrize("busca,nome", [("caído", "Prone"), ("agarrar", "Agarrar"), ("agarrado", "Grappled"), ("cobertura", "Cobertura"), ("dash", "Disparada"), ("fly", "Fly"),
    ("tabaxi", "Tabaxi"), ("reviver os mortos", "Raise Dead"), ("cura", "Cura"), ("esporos", "Druida"), ("errata", "Errata"), ("bola de fogo", "Fireball"),
    ("ataque furtivo", "Sneak Attack"), ("descanso curto", "Short Rest"), ("ataque de oportunidade", "Ataque de oportunidade"),
    ("adaga", "Adaga"), ("prone", "Prone"), ("forma selvagem", "Wild Shape"), ("ataque desarmado", "Ataque corpo a corpo"), ("corda", "Rope"), ("concentração", "Concentration"), ("raise dead", "Raise Dead"),
    ("vantagem", "Vantagem"), ("leve", "Propriedade Leve"), ("tocha", "Luz: tocha"), ("estilo de luta", "Estilo de Luta"), ("necromancia", "Escola de Necromancia"),
    ("furtividade", "Furtividade"), ("rajada mística", "Eldritch Blast"), ("marca do caçador", "Hunter's Mark"), ("absorver elementos", "Absorb Elements"),
    ("ray of sickness", "Ray of Sickness"), ("sortudo", "Sortudo"), ("arquifada", "A Arquifada"), ("poção de cura", "Poção de cura"), ("subir de nível", "Subir de nível"),
    ("escudo", "Escudo"), ("descanso longo", "Long Rest"), ("percepção", "Percepção"), ("artífice", "Artífice"), ("canalizar divindade", "Canalizar Divindade do Paladino"), ("hex", "Hex"), ("ladino", "Ladino")])
def test_busca(busca, nome):
    def primeira(q):
        return bot.regras.entradas[bot.regras.buscar(q)[0]]["nome"]
    assert bot.regras.entradas[bot.regras.buscar(busca)[0]]["nome"].startswith(nome) or f"({nome})" in primeira(busca)


@pytest.mark.parametrize("busca,nome", [("como funciona concentração", "Concentration"), ("quanto custa espada longa", "Espada Longa"),
    ("um player quer enganar outro player, o que ele rola", "Deception"), ("para tocar um piano, o que o player rola", "Tocar um instrumento"),
    ("abrir porta trancada", "Abrir fechaduras"), ("quem pode usar besta", "Quem pode usar cada besta"), ("quanto peso posso carregar", "Carrying Capacity"),
    ("estou caído, como levanto", "Ca"), ("paralizado", "Paralyzed"), ("bolas de fogo", "Fireball"), ("persepção", "Perception"), ("muralha de fogo", "Wall of Fire"),
    ("ataques de oportunidade", "Ataque de oportunidade"), ("ca", "Armor Table"), ("escudo arcano", "Égide")])
def test_busca_por_frase(busca, nome):
    achado = bot.regras.entradas[bot.regras.buscar(busca)[0]]["nome"]
    assert achado.startswith(nome) or f"({nome})" in achado


def test_sem_bastidores():
    tudo = "".join(e["nome"] + e["texto"] for e in bot.regras.entradas if e.get("origem"))
    assert not [t for t in ("VERIFICAR", "25/12/2026", "VRGR", "8PDF") if t in tudo]
    assert [e for e in bot.regras.entradas if "(Disintegrate)" in e["nome"]][0]["texto"].startswith("⚠️ **Correção oficial")


@pytest.mark.parametrize("busca", ["", "   ", "#0", "#99999", "#-1", "#" + "9" * 5000, "🎲", "x" * 6000, ".*[(", "a", "como"])
def test_busca_estranha(busca):
    it = interacao()
    asyncio.run(bot.cmd_regra.callback(it, busca))
    it.response.send_message.assert_awaited_once()


def test_tudo_em_portugues():
    ingles = re.compile(r"\b(the|you|your|and|with|that|this|when|must|each|target|creature|damage|until|which|from|action|feet)\b", re.I)
    for e in bot.regras.entradas:
        assert e["origem"] in ("notion", "banco", "srd")
        if e["origem"] == "srd":
            texto = re.sub(r"\([^)]*\)|\*[^*\n]+\*", "", e["texto"])
            assert not ingles.search(texto), e["nome"]


@pytest.mark.parametrize("busca", ["strahd", "barovia", "ravenloft", "vampiro", "vampiros", "conde strahd", "ireena", "madame eva", "casa da morte"])
def test_busca_nao_acha_campanha(busca):
    assert bot.regras.buscar(busca) == []


def test_apelidos_existem():
    from icebot.regras import PT, normalizar
    nomes = {n for e in bot.regras.entradas for n in e["_titulos"] + e["_apelidos"]}
    assert [k for k in PT if normalizar(k) not in nomes] == []


def test_base_sem_campanha():
    texto = "".join((RAIZ / "dados" / n).read_text("utf-8").lower() for n in ("regras_notion.json", "regras_banco.json", "regras_srd.json"))
    for proibido in ("strahd", "barovia", "baróvia", "ravenloft", "vampire spawn", "vistani", "van richten", "vampiro",
                     "sunsword", "espada solar", "casa da morte", "aventura do mestre"):
        assert proibido not in texto
    assert all(0 < len(e["texto"]) <= 4000 for e in bot.regras.entradas)


def interacao(usuario=1, mestre=False, guild=10):
    return SimpleNamespace(user=SimpleNamespace(id=usuario), guild_id=guild, permissions=SimpleNamespace(manage_guild=mestre),
                           response=SimpleNamespace(send_message=AsyncMock(), defer=AsyncMock()), followup=SimpleNamespace(send=AsyncMock()))


@pytest.fixture
def mesa(tmp_path, monkeypatch):
    a = Arquivo(tmp_path / "f", tmp_path / "v.json")
    a.salvar(Ficha(dados_ficha("Ana")))
    a.salvar(Ficha(dados_ficha("Bia")))
    a.vincular(1, "Ana")
    monkeypatch.setattr(bot, "arquivo", a)
    return a


def test_ficha_e_inventario_sao_privados(mesa):
    for cmd in (bot.ficha_ver, bot.ficha_analisar, bot.cmd_inventario):
        it = interacao()
        asyncio.run(cmd.callback(it))
        k = it.response.send_message.call_args.kwargs
        assert k["ephemeral"] is True and "Ana" in k["embed"].title and "Bia" not in str(k["embed"].to_dict())
        with pytest.raises(ErroDeFicha):
            asyncio.run(cmd.callback(interacao(usuario=99)))


def test_rolagens(mesa):
    it = interacao()
    for _ in range(60):
        asyncio.run(bot.cmd_ataque.callback(it, "Rapier", dano_extra="3d6"))
        asyncio.run(bot.cmd_teste.callback(it, "p:stealth", 1))
        asyncio.run(bot.cmd_teste.callback(it, "furtividade"))
        asyncio.run(bot.cmd_salvaguarda.callback(it, "wisdom", -1))
        asyncio.run(bot.cmd_iniciativa.callback(it))
    with pytest.raises(ErroDeFicha):
        asyncio.run(bot.cmd_ataque.callback(it, "Vorpal"))


def test_permissoes(mesa):
    with pytest.raises(bot.app_commands.MissingPermissions):
        asyncio.run(bot.grupo_mestre.interaction_check(interacao()))
    assert asyncio.run(bot.grupo_mestre.interaction_check(interacao(mestre=True)))
    assert asyncio.run(bot.completar_personagem(interacao(), "")) == []


def test_comandos_e_servidor():
    async def f():
        b = bot.Bot(10)
        assert len([c.to_dict(b.tree) for c in b.tree.get_commands()]) == 15
        assert await b.tree.interaction_check(interacao(guild=10))
        assert not await b.tree.interaction_check(interacao(guild=11))
    asyncio.run(f())


def test_todas_as_regras_cabem_no_discord():
    for i in range(len(bot.regras.entradas)):
        it = interacao()
        asyncio.run(bot.cmd_regra.callback(it, f"#{i}"))
        assert len(it.response.send_message.call_args.kwargs["embed"]) <= 6000


def test_fichas_reais():
    """Usa as fichas da mesa, se estiverem neste computador."""
    for f in Arquivo(RAIZ / "fichas", RAIZ / "nao_existe.json").fichas.values():
        assert len(bot.painel_ficha(f)) <= 6000
        assert all(len(c.value) <= 1024 for c in bot.painel_ficha(f).fields)
        analisar(copy.deepcopy(f))
        for a in f.armas:
            rolar(f.ataque(a)[1])


def test_ajuste_manual_do_ice5e():
    d = dados_ficha()
    d["character"]["overrides"] = [{"target": "hp.max", "op": "set", "value": 30}, {"target": "ac", "op": "set", "value": 20}]
    f = Ficha(d)
    corrigir, confirmar = analisar(f)
    assert f.pv_maximo == 30 and "30" in corrigir[0] and any("ac" in t for t in confirmar)
    assert "38/30" in bot.painel_ficha(f).fields[0].value


def test_regras_no_plural_e_lista_pronta():
    it = interacao()
    asyncio.run(bot.cmd_regras.callback(it, "agarrar"))
    assert "Agarrar" in it.response.send_message.call_args.kwargs["embed"].title
    prontas = asyncio.run(bot.completar_regra(it, " "))
    assert len(prontas) == len(bot.ASSUNTOS_COMUNS) == len({c.value for c in prontas})


def test_busca_rapida_para_cada_letra():
    import time
    frase = "como funciona um ataque furtivo com arco longo"
    inicio = time.perf_counter()
    for i in range(1, len(frase)):
        asyncio.run(bot.completar_regra(interacao(), frase[:i]))
    assert (time.perf_counter() - inicio) / len(frase) < 0.1


def perguntas():
    linhas = (Path(__file__).parent / "perguntas.txt").read_text("utf-8").splitlines()
    return [linha.split(" = ") for linha in linhas if " = " in linha and linha[0] != "#"]


@pytest.mark.parametrize("pergunta, certas", perguntas())
def test_perguntas_reais_da_mesa(pergunta, certas):
    achado = bot.regras.entradas[bot.regras.buscar(pergunta, 1)[0]]["nome"].lower()
    assert any(c.lower() in achado for c in certas.split("|")), achado


@pytest.mark.parametrize("pergunta", ["strahd é imune a que", "quem é ireena", "mapa do castelo", "casa da morte", "asdfghjkl"])
def test_campanha_e_lixo_nao_acham_nada(pergunta):
    assert bot.regras.buscar(pergunta) == []


def texto_de(it):
    return it.response.send_message.call_args.kwargs["embed"].description


@pytest.mark.parametrize("natural, extra, espera", [(20, "", "volta com 1 PV"), (1, "5", "2 falhas"), (10, "", "1 sucesso"),
                                                    (9, "", "1 falha"), (8, "2", "1 sucesso")])
def test_teste_contra_a_morte(mesa, monkeypatch, natural, extra, espera):
    monkeypatch.setattr(bot, "rolar_d20", lambda b, v, s: rolar_d20(b, v, rng=Fixo(natural, natural)))
    it = interacao()
    asyncio.run(bot.cmd_morte.callback(it, extra=extra))
    assert espera in texto_de(it)


def test_morte_com_exaustao_3_tem_desvantagem(mesa, monkeypatch):
    mesa.fichas["ana"].combate["exhaustion"] = 3
    pedidas = []
    monkeypatch.setattr(bot, "rolar_d20", lambda b, v, s: pedidas.append(v) or rolar_d20(b, v))
    asyncio.run(bot.cmd_morte.callback(interacao()))
    asyncio.run(bot.cmd_morte.callback(interacao(), 1))
    assert pedidas == [-1, 0]


def test_arma_pesada_para_pequeno_tem_desvantagem(mesa, monkeypatch):
    f = mesa.fichas["ana"]
    f.armas[0]["properties"] = "Heavy, Two-Handed"
    pedidas = []
    monkeypatch.setattr(bot, "rolar_d20", lambda b, v, s: pedidas.append(v) or rolar_d20(b, v, rng=Fixo(9, 9)))
    it = interacao()
    asyncio.run(bot.cmd_ataque.callback(it, "Rapier"))
    assert "Pequeno" in texto_de(it)
    asyncio.run(bot.cmd_ataque.callback(interacao(), "Quarterstaff"))
    f.c["details"]["species"] = "Human"
    asyncio.run(bot.cmd_ataque.callback(interacao(), "Rapier"))
    assert pedidas == [-1, 0, 0]


def test_duelismo_soma_2_so_com_arma_em_uma_mao(ficha):
    ficha.c["traits"]["class"] = [{"name": "Dueling"}]
    ficha.c["equipment"]["items"] += [{"id": "r", "name": "Rapier"}, {"id": "q", "name": "Quarterstaff"}]
    rapieira, bordao = ficha.armas
    assert ficha.ataque(rapieira)[1] == "1d8+4"  # sem item no inventário não é arma empunhada
    rapieira["sourceItemId"], bordao["sourceItemId"] = "r", "q"
    assert ficha.ataque(rapieira)[1] == "1d8+6"
    assert ficha.ataque(bordao)[1] == "1d6+2"
    assert ficha.ataque(bordao, duas_maos=True)[1] == "1d8"
    assert ficha.ataque(rapieira, outra_mao=True)[1] == "1d8"
    rapieira["properties"] = "Two-Handed"
    assert ficha.ataque(rapieira)[1] == "1d8+4"


def test_dano_extra_so_com_espacos_e_ignorado(mesa):
    it = interacao()
    asyncio.run(bot.cmd_ataque.callback(it, "Rapier", 0, False, "   "))
    assert "Ataque" in texto_de(it)


def test_toda_pagina_cabe_no_discord():
    async def abrir(i):
        it = interacao()
        await bot.cmd_regra.callback(it, f"#{i}")
        return it.response.send_message.call_args.kwargs["embed"]

    async def todas():
        return [await abrir(i) for i in range(len(bot.regras.entradas))]

    for e in asyncio.run(todas()):
        assert 0 < len(e.title) <= 256 and 0 < len(e.description) <= 4096 and len(e) <= 6000, e.title


@pytest.mark.parametrize("parte", range(4), ids="parte{}".format)  # em partes, para rodarem ao mesmo tempo
def test_toda_pagina_e_achada_pelo_proprio_nome(parte):
    perdidas = []
    for e in bot.regras.entradas[parte::4]:
        nome = e["nome"].split(" (")[0]
        achados = [bot.regras.entradas[j]["nome"].split(" (")[0] for j in bot.regras.buscar(nome, 5)]
        if nome not in achados:
            perdidas.append(e["nome"])
    assert perdidas == []


def test_vincular_avisa_quem_ficou_sem_ficha(mesa):
    def ligar(quem, ficha):
        it = interacao(9, mestre=True)
        asyncio.run(bot.mestre_vincular.callback(it, SimpleNamespace(id=quem, mention=f"<@{quem}>", display_name="x"), ficha))
        return it.response.send_message.call_args.args[0]

    assert "⚠️" not in ligar(1, "Ana")  # repetir o mesmo vínculo não tira nada de ninguém
    assert "⚠️" not in ligar(2, "Bia")
    texto = ligar(2, "Ana")
    assert "Antes era <@1>" in texto and "**Bia** ficou sem jogador" in texto


def test_mestre_ve_ficha_sem_trocar_vinculo(mesa):
    antes = dict(mesa.vinculos)
    it = interacao(9, mestre=True)
    asyncio.run(bot.mestre_ver.callback(it, "bia"))
    assert "Bia" in it.response.send_message.call_args.kwargs["embed"].title
    assert it.response.send_message.call_args.kwargs["ephemeral"] and mesa.vinculos == antes


def test_segunda_copia_do_bot_nao_liga():
    primeira = bot.travar(0)  # porta livre qualquer: o bot de verdade pode estar ligado durante os testes
    porta = primeira.getsockname()[1]
    with pytest.raises(SystemExit, match="já está ligado"):
        bot.travar(porta)
    primeira.close()
    bot.travar(porta).close()


def test_interacao_expirada_nao_vira_erro_novo():
    it = interacao()
    it.command, it.response.is_done = None, lambda: False
    it.response.send_message.side_effect = bot.discord.NotFound(SimpleNamespace(status=404, reason="x"), "Unknown interaction")
    asyncio.run(bot.Arvore.on_error(None, it, ErroDeFicha("x")))
    assert it.response.send_message.await_count == 1


def test_jogador_comum_nao_usa_comando_do_mestre():
    for comando in bot.grupo_mestre.commands:
        with pytest.raises(bot.app_commands.MissingPermissions):
            asyncio.run(bot.grupo_mestre.interaction_check(interacao(mestre=False)))
        assert comando.parent is bot.grupo_mestre


@pytest.mark.parametrize("certa, errada", [("smite", "simte"), ("dano de queda", "dano de qeuda"), ("corda", "corad"), ("magia de pacto", "magia de pcato")])
def test_palavra_curta_com_letras_trocadas(certa, errada):
    assert bot.regras.buscar(certa, 1)[0] in bot.regras.buscar(errada, 3)


def test_nenhum_sinonimo_apaga_outro():
    import ast
    for nome in ("sinonimos", "regras", "traducao", "fichas"):
        for no in ast.walk(ast.parse((RAIZ / "icebot" / f"{nome}.py").read_text("utf-8"))):
            if isinstance(no, ast.Dict):
                chaves = [k.value for k in no.keys if isinstance(k, ast.Constant)]
                assert len(chaves) == len(set(chaves)), (nome, [k for k in chaves if chaves.count(k) > 1])


@pytest.mark.parametrize("classe, nivel, falta", [("Rogue", 2, False), ("Rogue", 3, True), ("Wizard", 1, False), ("Wizard", 2, True),
                                                  ("Warlock", 1, True), ("Classe Caseira", 20, False)])
def test_subclasse_faltando_no_nivel_certo(classe, nivel, falta):
    d = dados_ficha()
    k = d["character"]["details"]["classes"][0]
    k.update(name=classe, level=nivel, subclass="")
    assert ("Falta escolher a subclasse." in bot.analisar(Ficha(d))[0]) is falta
    d["character"]["pendingActions"] = [{"type": "choose-subclass", "title": "Choose subclass"}]
    assert "Falta escolher a subclasse." not in bot.analisar(Ficha(d))[0]  # o aviso do Ice5e já diz isso
    k["subclass"] = "Qualquer"
    d["character"]["pendingActions"] = []
    assert "Falta escolher a subclasse." not in bot.analisar(Ficha(d))[0]


def test_todo_sinonimo_aponta_para_uma_pagina():
    from icebot.sinonimos import JEITOS
    titulos = {t for e in bot.regras.entradas for t in e["_titulos"]}
    assert [k for k in JEITOS if bot.normalizar(k) not in titulos] == []


def test_mestre_acha_personagem_por_pedaco_do_nome(mesa):
    mesa.salvar(Ficha(dados_ficha("Caio Prado")))
    mesa.salvar(Ficha(dados_ficha("Caio Lima")))
    assert bot.achar("ana").nome == "Ana" and bot.achar("prado").nome == "Caio Prado"
    with pytest.raises(ErroDeFicha, match="Mais de um"):
        bot.achar("caio")
    for ruim in ("", "  ", "zzz", "rado"):
        with pytest.raises(ErroDeFicha, match="Não tenho"):
            bot.achar(ruim)


def test_mestre_nao_vincula_um_bot(mesa):
    robo = SimpleNamespace(id=50, display_name="Robô", mention="<@50>", bot=True)
    with pytest.raises(ErroDeFicha, match="bot"):
        asyncio.run(bot.mestre_vincular.callback(interacao(9, mestre=True), robo, "Bia"))
    assert "50" not in mesa.vinculos


def _na_ficha(caminho, valor):
    def mudar(c):
        *meio, fim = caminho
        for p in meio:
            c = c[p]
        c[fim] = valor
    return mudar


@pytest.mark.parametrize("caminho, valor, lista, trecho", [
    (("details", "classes", 0, "hitDie"), "d4", 0, "dado de vida de Ladino é d8"),
    (("skills", "arcana", "expertise"), True, 0, "especialização, mas sem proficiência"),
    (("equipment", "currency", "gold"), -5, 0, "Moedas negativas: ouro"),
    (("combat", "hitPoints", "current"), 99, 1, "acima do máximo"),
    (("attributes", "strength", "score"), 22, 1, "acima de 20"),
    (("attributes", "wisdom", "savingThrowProficiency"), True, 1, "a mais em salvaguarda (Sabedoria)"),
])
def test_analise_pega_engano_de_digitacao(caminho, valor, lista, trecho):
    d = dados_ficha()
    assert trecho not in " ".join(bot.analisar(Ficha(d))[lista])
    _na_ficha(caminho, valor)(d["character"])
    assert trecho in " ".join(bot.analisar(Ficha(d))[lista])


def test_analise_atributo_de_conjuracao_e_arma_pela_classe():
    d = dados_ficha()
    k = d["character"]["details"]["classes"][0]
    k.update(name="Paladin", subclass="x", hitDie="d10")
    d["character"]["magic"]["spellcastingAbility"] = "strength"
    d["character"]["combat"]["weapons"][0]["isProficient"] = False
    corrigir, confirmar = bot.analisar(Ficha(d))
    assert any("pela classe seria Carisma" in t for t in corrigir) and any("Arma sem proficiência" in t for t in confirmar)
    d["character"]["magic"]["spellcastingAbility"] = "charisma"
    assert not any("conjuração" in t for t in bot.analisar(Ficha(d))[0])
    k["name"] = "Classe Caseira"  # não inventa regra para classe que não conhece
    d["character"]["magic"]["spellcastingAbility"] = "strength"
    assert not any("conjuração" in t for t in bot.analisar(Ficha(d))[0])


@pytest.mark.parametrize("quando, avisa", [("2026-12-01T00:00:00.000Z", True), ("2026-12-20T00:00:00.000Z", False), ("2026-12-26T00:00:00.000Z", False)])
def test_mestre_e_avisado_ao_enviar_ficha_antiga(mesa, tmp_path, monkeypatch, quando, avisa):
    monkeypatch.setattr(bot, "historico", bot.Historico(tmp_path / "h.jsonl"))
    mesa.salvar(Ficha({**dados_ficha("Ana"), "exportedAt": "2026-12-20T00:00:00.000Z"}))
    bruto = json.dumps({**dados_ficha("Ana"), "exportedAt": quando}).encode()
    it = interacao(9, mestre=True)
    asyncio.run(bot.mestre_enviar.callback(it, SimpleNamespace(size=len(bruto), read=AsyncMock(return_value=bruto))))
    assert ("mais antigo" in it.followup.send.call_args.args[0]) is avisa


@pytest.mark.parametrize("ignora, peso", [(False, 13.0), (True, 3.0), (None, 3.0)])
def test_peso_das_moedas_segue_a_ficha(ignora, peso):
    d = dados_ficha()  # 2 itens de 1,5 lb
    d["character"]["equipment"]["currency"] = {"gold": 400, "silver": 100}
    if ignora is not None:
        d["character"]["equipment"]["ignoreCoinWeight"] = ignora
    assert Ficha(d).peso == peso


def _com_classes(*classes, conjura=None, magias=()):
    d = dados_ficha()
    d["character"]["details"]["classes"] = [
        {"name": n, "level": nv, "hitDie": dado, "isStartingClass": i == 0, "subclass": "x"} for i, (n, nv, dado) in enumerate(classes)]
    d["character"]["magic"] = {"spellcastingAbility": conjura, "spells": [{"name": m, "level": 0} for m in magias]}
    return Ficha(d)


@pytest.mark.parametrize("classes, pv", [  # Constituição +2, média fixa da mesa
    ([("Rogue", 2, "d8")], 17), ([("Rogue", 3, "d8")], 24), ([("Rogue", 5, "d8")], 38),
    ([("Rogue", 2, "d8"), ("Fighter", 1, "d10")], 25), ([("Fighter", 1, "d10"), ("Rogue", 2, "d8")], 26)])
def test_pv_esperado_ao_subir_de_nivel_e_com_duas_classes(classes, pv):
    from icebot.analise import pv_esperado
    f = _com_classes(*classes)
    assert pv_esperado(f) == pv and f.nivel == sum(c[1] for c in classes)


@pytest.mark.parametrize("nivel, prof", [(1, 2), (4, 2), (5, 3), (8, 3), (9, 4), (13, 5), (17, 6), (20, 6)])
def test_proficiencia_por_nivel(nivel, prof):
    f = _com_classes(("Rogue", nivel, "d8"))
    assert f.proficiencia == prof and f.ataque(f.arma("Rapier"))[0] == 4 + prof


@pytest.mark.parametrize("ruim", [b"", b"[1]", b"\x89PNG\r\n", b'{"character": {"details"', b"{}"])
def test_mestre_enviar_arquivo_ruim_nao_mexe_nas_fichas(mesa, ruim):
    antes = {k: f.dados for k, f in mesa.fichas.items()}
    with pytest.raises(ErroDeFicha):
        asyncio.run(bot.mestre_enviar.callback(interacao(9, mestre=True), SimpleNamespace(size=len(ruim), read=AsyncMock(return_value=ruim))))
    assert {k: f.dados for k, f in mesa.fichas.items()} == antes


@pytest.mark.parametrize("nivel, feixes", [(4, 0), (5, 2), (11, 3), (17, 4)])
def test_raio_mistico_lembra_dos_outros_feixes(tmp_path, monkeypatch, nivel, feixes):
    f = _com_classes(("Warlock", nivel, "d8"), conjura="charisma", magias=("Eldritch Blast", "Chill Touch"))
    monkeypatch.setattr(bot, "minha_ficha", lambda it: f)
    monkeypatch.setattr(bot, "historico", bot.Historico(tmp_path / "h.jsonl"))

    def rolar(nome):
        it = interacao()
        asyncio.run(bot.cmd_ataque.callback(it, nome))
        return it.response.send_message.call_args.kwargs["embed"].description
    texto = rolar("Eldritch Blast")
    assert (f"{feixes} feixes" in texto) if feixes else ("feixes" not in texto)
    assert "feixes" not in rolar("Chill Touch")


def test_ataque_lembra_do_ataque_extra(tmp_path, monkeypatch):
    f = _com_classes(("Paladin", 5, "d10"), conjura="charisma", magias=("Chill Touch",))
    monkeypatch.setattr(bot, "minha_ficha", lambda it: f)
    monkeypatch.setattr(bot, "historico", bot.Historico(tmp_path / "h.jsonl"))

    def rolar(nome, **opcoes):
        it = interacao()
        asyncio.run(bot.cmd_ataque.callback(it, nome, **opcoes))
        return it.response.send_message.call_args.kwargs["embed"].description
    assert "Ataque Extra" not in rolar("Rapier")
    f.c["traits"]["class"] = [{"name": "Extra Attack"}]
    assert "Ataque Extra" in rolar("Rapier")
    assert "Ataque Extra" not in rolar("Rapier", outra_mao=True)  # ação bônus não ganha outro ataque
    assert "Ataque Extra" not in rolar("Chill Touch")  # truque é Conjurar Magia, não a ação Atacar


# --- não depender da lista do Discord, que leva meio segundo a cada letra ---
def _titulo(comando, *args, **kw):
    it = interacao()
    asyncio.run(comando.callback(it, *args, **kw))
    return it.response.send_message.call_args.kwargs["embed"].title


@pytest.fixture
def ana(tmp_path, monkeypatch):
    f = Ficha(dados_ficha())
    monkeypatch.setattr(bot, "minha_ficha", lambda it: f)
    monkeypatch.setattr(bot, "historico", bot.Historico(tmp_path / "h.jsonl"))
    return f


@pytest.mark.parametrize("digitado", ["rapi", "rapeira", "RAPIEIRA", "rapier"])
def test_ataque_aceita_digitado_sem_escolher_da_lista(ana, digitado):
    assert "Rapieira" in _titulo(bot.cmd_ataque, digitado)


def test_ataque_digitado_que_serve_para_varias_armas_pergunta(ana):
    ana.combate["weapons"] = [{**ana.armas[0], "name": n} for n in ("Longsword", "Shortsword", "Dagger")]
    with pytest.raises(ErroDeFicha, match="Espada.*Espada"):
        _titulo(bot.cmd_ataque, "espada")
    assert "Adaga" in _titulo(bot.cmd_ataque, "ada")
    with pytest.raises(ErroDeFicha, match="não está na sua ficha"):
        _titulo(bot.cmd_ataque, "bazuca")


def test_lista_do_teste_aparece_na_hora():
    """Opções fixas ficam guardadas no Discord de cada pessoa: abrem sem perguntar ao bot."""
    qual = next(p for p in bot.cmd_teste.parameters if p.name == "qual")
    nomes = {c.name for c in qual.choices}
    assert set(bot.TESTES.values()) <= nomes and len(nomes) <= 25 and not qual.autocomplete


def test_ferramenta_tem_campo_proprio(ana, monkeypatch):
    monkeypatch.setattr(type(ana), "ferramentas", {"Thieves' Tools": 2, "Herbalism Kit": 2})
    ladrao = bot.traducao.item("Thieves' Tools")
    assert ladrao in _titulo(bot.cmd_teste, "ferramenta", ferramenta="Thieves' Tools")
    assert ladrao in _titulo(bot.cmd_teste, "p:stealth", ferramenta=ladrao)  # o campo preenchido vale mais
    with pytest.raises(ErroDeFicha, match="ferramenta"):
        _titulo(bot.cmd_teste, "ferramenta")
    with pytest.raises(ErroDeFicha, match="ferramenta"):
        _titulo(bot.cmd_teste, "ferramenta", ferramenta="xqzw")


def test_busca_de_monstro_e_rapida():
    import time
    t = time.perf_counter()
    for q in ("", "l", "lobo", "dragão", "nd 1/4", "esqeuleto", "giant spi") * 5:
        bot.monstros.buscar(q, 25)
    assert (time.perf_counter() - t) / 35 < 0.006


def test_historia_ausente_no_link_nao_e_acusada(mesa):
    sem = copy.deepcopy(dados_ficha("Ana"))
    sem["character"]["personality"] = {"backstory": ""}
    exportada, pelo_link = Ficha(sem), Ficha(sem | {"calculated": {}})
    assert "história" in str(bot.analisar(exportada)) and "história" not in str(bot.analisar(pelo_link))


def test_ataque_varias_vezes(mesa):
    it = interacao()
    asyncio.run(bot.cmd_ataque.callback(it, "Rapier", vezes=3))
    texto = it.response.send_message.call_args.kwargs["embed"].description
    assert texto.count("**Ataque: ") == 3 and "**3º ataque**" in texto and it.response.send_message.await_count == 1
    it = interacao()
    asyncio.run(bot.cmd_ataque.callback(it, "Rapier", vezes=2, dano_extra="1d6"))
    assert "em cada" in it.response.send_message.call_args.kwargs["embed"].description
    it = interacao()
    asyncio.run(bot.cmd_ataque.callback(it, "Rapier"))
    assert "º ataque" not in it.response.send_message.call_args.kwargs["embed"].description


def test_arquivo_em_disco_que_nao_grava(tmp_path, monkeypatch):
    """No Vercel, a pasta do projeto é só leitura e as fichas não estão lá."""
    monkeypatch.setattr("pathlib.Path.mkdir", lambda *a, **k: (_ for _ in ()).throw(OSError("só leitura")))
    assert bot.Arquivo(tmp_path / "nada", tmp_path / "v.json").fichas == {}


@pytest.mark.parametrize("classe, nivel, traco, quantos", [("Rogue", 5, False, 1), ("Barbarian", 5, True, 2), ("Fighter", 5, True, 2), ("Fighter", 10, True, 2),
                                                           ("Fighter", 11, True, 3), ("Fighter", 20, True, 4), ("Paladin", 20, True, 2)])
def test_quantos_ataques_o_jogador_tem(classe, nivel, traco, quantos):
    f = Ficha(dados_ficha())
    f.c["details"]["classes"] = [{"name": classe, "level": nivel}]
    f.c["traits"]["class"] = [{"name": "Extra Attack"}] * traco
    assert f.ataques == quantos


@pytest.mark.parametrize("iso, esperado", [
    ("2026-12-28T23:17:38.123Z", "28/12/2026 às 20:17"),
    ("2026-12-29T01:30:00+00:00", "28/12/2026 às 22:30"),  # vira o dia
    ("2026-12-28T23:17:38", "28/12/2026 às 20:17"),  # sem fuso: o Ice5e escreve em UTC
    ("", "sem data"),
])
def test_hora_e_a_de_brasilia_em_qualquer_servidor(iso, esperado):
    """O Vercel roda em UTC: a data da ficha saía 3 horas adiantada no site. Um processo à parte imita o servidor."""
    r = subprocess.run([sys.executable, "-X", "utf8", "-c", f"import bot; print(bot.hora({iso!r}))"], capture_output=True, encoding="utf8",
                       env={**os.environ, "TZ": "UTC0"}, cwd=Path(bot.__file__).parent)
    assert r.stdout.strip() == esperado, r.stderr[-300:]


@pytest.mark.parametrize("classe,nivel,magias,avisa", [
    ("Ranger", 2, [], True), ("Paladin", 2, [], True), ("Wizard", 1, [], True), ("Ranger", 1, [], False), ("Paladin", 1, [], False),
    ("Fighter", 5, [], False), ("Ranger", 2, [("Hunter's Mark", 1)], False), ("Warlock", 1, [("Eldritch Blast", 0)], True)])
def test_conjurador_sem_magia_nenhuma_e_avisado(classe, nivel, magias, avisa):
    """Visto numa ficha de verdade: a classe já conjurava, e a lista de magias estava vazia."""
    d = dados_ficha()
    d["character"]["details"]["classes"] = [{"name": classe, "level": nivel, "hitDie": "d8", "isStartingClass": True}]
    d["character"]["magic"] = {"spells": [{"name": n, "level": v} for n, v in magias]}
    corrigir, confirmar = analisar(Ficha(d))
    assert any("magia de 1º nível" in t for t in confirmar) == avisa and not any("magia de 1º nível" in t for t in corrigir)


def test_magias_estragadas_nao_derrubam_a_conferencia():
    for ruim in (None, [], {"spells": None}, {"spells": ["x", None, {"level": "a"}]}):
        d = dados_ficha()
        d["character"]["details"]["classes"][0].update(name="Wizard")
        d["character"]["magic"] = ruim
        analisar(Ficha(d))
