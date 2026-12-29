"""Conferência automática da ficha. Só aponta correções: nada de dicas nem de campanha."""
from . import traducao
from .fichas import ATRIBUTOS, PERICIAS, Ficha, inteiro, normalizar

MEDIA_PV = {"d6": 4, "d8": 5, "d10": 6, "d12": 7}  # decisão da mesa: média fixa
SALVAGUARDAS = {
    "Artificer": "constitution intelligence", "Barbarian": "strength constitution",
    "Bard": "dexterity charisma", "Cleric": "wisdom charisma", "Druid": "intelligence wisdom",
    "Fighter": "strength constitution", "Monk": "strength dexterity", "Paladin": "wisdom charisma",
    "Ranger": "strength dexterity", "Rogue": "dexterity intelligence",
    "Sorcerer": "constitution charisma", "Warlock": "wisdom charisma", "Wizard": "intelligence wisdom",
}
# avisos do Ice5e que não são pendência de verdade
AVISOS_IGNORADOS = {"review-features", "learn-spells", "choose-lineage-abilities"}
NAO_CONFERIDO = ("atributos (compra de pontos), quantidade de perícias e idiomas, escolha das magias, equipamento inicial, "
                 "limite da mochila e contadores de recursos")
# SRD 5.1: dado de vida e atributo de conjuração (o Artífice não está lá, então não é conferido)
DADO_DE_VIDA = {"Barbarian": "d12", "Bard": "d8", "Cleric": "d8", "Druid": "d8", "Fighter": "d10", "Monk": "d8", "Paladin": "d10",
                "Ranger": "d10", "Rogue": "d8", "Sorcerer": "d6", "Warlock": "d8", "Wizard": "d6"}
CONJURA_COM = {"Bard": "charisma", "Cleric": "wisdom", "Druid": "wisdom", "Paladin": "charisma", "Ranger": "wisdom",
               "Sorcerer": "charisma", "Warlock": "charisma", "Wizard": "intelligence"}
MARCIAIS = {"Barbarian", "Fighter", "Paladin", "Ranger"}  # têm proficiência com todas as armas do livro
MOEDAS = {"copper": "cobre", "silver": "prata", "electrum": "electro", "gold": "ouro", "platinum": "platina"}
# nível em que cada classe de 2014 escolhe a subclasse; as outras escolhem no 3º
NIVEL_SUBCLASSE = {"Cleric": 1, "Sorcerer": 1, "Warlock": 1, "Druid": 2, "Wizard": 2}
CONJURA_NO_NIVEL = {"Paladin": 2, "Ranger": 2}  # as outras classes de CONJURA_COM conjuram desde o 1º (PDF 84 e 91)
INVOCACOES = {2: 2, 5: 3, 7: 4, 9: 5, 12: 6, 15: 7, 18: 8}  # nível de Bruxo: quantas invocações


def pv_esperado(f: Ficha) -> int | None:
    classes = f.classes
    if not classes or any(k.get("hitDie") not in MEDIA_PV for k in classes):
        return None
    inicial = next((k for k in classes if k.get("isStartingClass")), classes[0])
    total = int(inicial["hitDie"][1:]) - MEDIA_PV[inicial["hitDie"]]
    total += sum(MEDIA_PV[k["hitDie"]] * inteiro(k.get("level")) for k in classes)
    total += f.mod("constitution") * f.nivel
    if f.tem_traco("Dwarven Toughness"):
        total += f.nivel
    if f.tem_traco("Tough", "feats"):
        total += 2 * f.nivel
    if f.tem_traco("Draconic Resilience"):
        total += sum(inteiro(k.get("level")) for k in classes if k.get("name") == "Sorcerer")
    return total


def cas_possiveis(f: Ficha) -> set[int]:
    des = f.mod("dexterity")
    vestidas = [a for a in f.armaduras if a.get("equipped")]
    escudo = max((inteiro(a.get("baseAC"), 2) + inteiro(a.get("magicBonus"))
                  for a in vestidas if a.get("type") == "shield"), default=0)
    corpo = [a for a in vestidas if a.get("type") != "shield"]
    bases = set()
    for a in corpo:
        limite = {"medium": min(des, 2), "heavy": 0}.get(a.get("type"), des)
        bases.add(inteiro(a.get("baseAC"), 10) + limite + inteiro(a.get("magicBonus"))
                  + (1 if f.tem_estilo("Defense") else 0))
    classes = {k.get("name") for k in f.classes}
    especie = str(f.c["details"].get("species"))
    if not corpo:
        bases.add(10 + des)
        if "Barbarian" in classes:  # Defesa sem Armadura é sempre a melhor conta
            bases = {10 + des + max(0, f.mod("constitution"))}
        if "Monk" in classes and not escudo:
            bases.add(10 + des + f.mod("wisdom"))
        if f.tem_traco("Draconic Resilience"):
            bases.add(13 + des)
    if especie in ("Thri-kreen", "Lizardfolk"):
        bases.add(13 + des)
    if especie == "Tortle":
        bases = {17}
    bonus = inteiro(f.combate.get("armorClassBonus"))
    return {b + escudo + bonus for b in bases}


def ca(f: Ficha) -> int:
    """CA da ficha. O Ice5e mostra o +1 do estilo Defesa na tela, mas esquece dele no arquivo exportado."""
    anotada = inteiro(f.combate.get("armorClass"))
    possiveis = cas_possiveis(f)
    if f.tem_estilo("Defense") and anotada not in possiveis and anotada + 1 in possiveis:
        return anotada + 1
    return anotada


def escolhas_faltando(f: Ficha) -> list[str]:
    """Escolhas vazias mesmo quando o jogador dispensou o aviso do Ice5e."""
    abertas = {p.get("type") for p in f.c.get("pendingActions") or [] if isinstance(p, dict) and not p.get("dismissedAt")}
    faltam = []
    if "choose-fighting-style" not in abertas and any(
            isinstance(t, dict) and t.get("name") == "Fighting Style" and not t.get("choicesMade")
            for t in (f.c.get("traits") or {}).get("class") or []):
        faltam.append("Falta escolher o Estilo de Luta.")
    if "choose-subclass" not in abertas and any(
            k.get("name") in SALVAGUARDAS and not k.get("subclass")
            and inteiro(k.get("level")) >= NIVEL_SUBCLASSE.get(k["name"], 3) for k in f.classes):
        faltam.append("Falta escolher a subclasse.")
    bruxo = sum(inteiro(k.get("level")) for k in f.classes if k.get("name") == "Warlock")
    devidas = max((n for nivel, n in INVOCACOES.items() if bruxo >= nivel), default=0)
    if "choose-invocations" not in abertas and len(f.invocacoes) < devidas:
        faltam.append(f"Há {len(f.invocacoes)} de {devidas} Invocações Místicas escolhidas.")
    return faltam


def sem_magias(f: Ficha) -> list[str]:
    """Classe que já conjura, com a lista de magias vazia. O Ice5e deixa dispensar o aviso, e ninguém percebe."""
    lista = (f.c.get("magic") or {}).get("spells") or []
    if any(isinstance(m, dict) and inteiro(m.get("level")) for m in lista):
        return []
    return [f"Não há nenhuma magia de 1º nível ou maior na ficha, e {traducao.classe(k['name'])} de nível {inteiro(k.get('level'))} já conjura."
            for k in f.classes if k.get("name") in CONJURA_COM and inteiro(k.get("level")) >= CONJURA_NO_NIVEL.get(k["name"], 1)]


def numeros_estranhos(f: Ficha) -> tuple[list[str], list[str]]:
    """Enganos de digitação: valores que a ficha aceita, mas que não combinam com a classe. (corrigir, confirmar)"""
    corrigir, confirmar = [], []
    nomes = {k.get("name") for k in f.classes}
    for k in f.classes:
        certo = DADO_DE_VIDA.get(k.get("name"))
        if certo and k.get("hitDie") != certo:
            corrigir.append(f"O dado de vida de {traducao.classe(k['name'])} é {certo}, e a ficha está com {k.get('hitDie') or 'nenhum'}.")
    atual = inteiro((f.combate.get("hitPoints") or {}).get("current"))
    if atual > f.pv_maximo:
        confirmar.append(f"PV atual ({atual}) está acima do máximo ({f.pv_maximo}).")
    usados = {CONJURA_COM.get(n) for n in nomes} - {None}
    anotado = (f.c.get("magic") or {}).get("spellcastingAbility")
    if anotado in ATRIBUTOS and nomes <= DADO_DE_VIDA.keys() and usados and anotado not in usados:
        corrigir.append(f"O atributo de conjuração está em {ATRIBUTOS[anotado]}; pela classe seria "
                        f"{' ou '.join(sorted(ATRIBUTOS[u] for u in usados))}.")
    for a, nome in ATRIBUTOS.items():
        if inteiro(f.c["attributes"][a].get("score")) > 20:
            confirmar.append(f"{nome} está acima de 20: confira se vem de um item ou característica.")
    inicial = next((k for k in f.classes if k.get("isStartingClass")), (f.classes or [{}])[0]).get("name")
    if inicial in SALVAGUARDAS and not f.tem_traco("Resilient"):
        sobra = [ATRIBUTOS[a] for a in ATRIBUTOS
                 if f.c["attributes"][a].get("savingThrowProficiency") and a not in SALVAGUARDAS[inicial].split()]
        if sobra:
            confirmar.append(f"Há proficiência a mais em salvaguarda ({', '.join(sobra)}): confira de onde vem.")
    for k, (nome, _) in PERICIAS.items():
        pericia = f.c["skills"].get(k) or {}
        if pericia.get("expertise") and not pericia.get("proficiency"):
            corrigir.append(f"{nome} está com especialização, mas sem proficiência.")
    if nomes & MARCIAIS:
        sem = [traducao.item(a["name"]) for a in f.armas if a.get("isProficient") is False]
        if sem:
            confirmar.append(f"Arma sem proficiência marcada: {', '.join(sem)}.")
    moedas = (f.c.get("equipment") or {}).get("currency") or {}
    if negativas := [pt for k, pt in MOEDAS.items() if inteiro(moedas.get(k)) < 0]:
        corrigir.append(f"Moedas negativas: {', '.join(negativas)}.")
    return corrigir, confirmar


def analisar(f: Ficha) -> tuple[list[str], list[str]]:
    """Devolve (corrigir, confirmar)."""
    corrigir, confirmar = [], []
    if f.c.get("ruleset") not in (None, "2014"):
        corrigir.append("A ficha não está nas regras de 2014.")

    maximo = f.pv_maximo
    esperado = pv_esperado(f)
    if esperado is not None and maximo != esperado:
        corrigir.append(f"PV máximo está em {maximo}; pela média fixa da mesa seria **{esperado}**.")

    outros = sorted(set(f.ajustes) - {"hp.max"})
    if outros:
        confirmar.append(f"Há ajuste manual no Ice5e que eu não leio ({', '.join(outros)}): confira esse valor no app.")

    anotada, possiveis = ca(f), cas_possiveis(f)
    if anotada not in possiveis:
        contas = " ou ".join(map(str, sorted(possiveis)))
        confirmar.append(f"CA está em {anotada}; pela armadura equipada a conta dá **{contas}**.")
    if sum(1 for a in f.armaduras if a.get("equipped") and a.get("type") == "shield") > 1:
        corrigir.append("Há dois escudos equipados; só um conta para a CA.")

    inicial = next((k for k in f.classes if k.get("isStartingClass")), (f.classes or [{}])[0])
    for a in SALVAGUARDAS.get(inicial.get("name"), "").split():
        if not f.c["attributes"][a].get("savingThrowProficiency"):
            corrigir.append(f"Falta marcar a proficiência na salvaguarda de {ATRIBUTOS[a]}.")

    for p in f.c.get("pendingActions") or []:
        if isinstance(p, dict) and not p.get("dismissedAt") and p.get("type") not in AVISOS_IGNORADOS:
            corrigir.append(f"Escolha pendente no Ice5e: {traducao.aviso(p.get('type'), p.get('title'))}.")

    corrigir += escolhas_faltando(f)
    mais_corrigir, mais_confirmar = numeros_estranhos(f)
    corrigir += mais_corrigir
    confirmar += mais_confirmar + sem_magias(f)
    for a in f.armas:
        if a.get("abilityOverride") in ATRIBUTOS:
            confirmar.append(f"{traducao.item(a['name'])} está com {ATRIBUTOS[a['abilityOverride']]} fixada no Ice5e. "
                             "Isso só vale enquanto uma magia ou característica permitir; eu uso o atributo normal da arma.")
        if f.quantidade(a) == 0:
            confirmar.append(f"{traducao.item(a['name'])} aparece como arma, mas com quantidade 0 no inventário.")

    capacidade = f.capacidade
    if f.peso > capacidade:
        corrigir.append(f"Peso de {f.peso:g} lb passa da capacidade de {capacidade} lb.")
    if sum(1 for i in f.itens if i.get("attuned")) > 3:
        corrigir.append("Há mais de 3 itens sintonizados.")

    personalidade = f.c.get("personality") or {}
    campos = {"traits": "traços", "ideals": "ideais", "bonds": "vínculos", "flaws": "defeitos", "backstory": "história"}
    if "calculated" in f.dados:  # veio pelo link de dados, que não traz a história
        del campos["backstory"]
    vazios = [pt for k, pt in campos.items() if not normalizar(personalidade.get(k) or "")]
    if vazios:
        confirmar.append(f"Personalidade sem preencher: {', '.join(vazios)}.")
    return corrigir, confirmar
