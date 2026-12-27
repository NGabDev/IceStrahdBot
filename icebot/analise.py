"""Conferência automática da ficha. Só aponta correções: nada de dicas nem de campanha."""
from . import traducao
from .fichas import ATRIBUTOS, Ficha, inteiro, normalizar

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
NAO_CONFERIDO = "atributos (compra de pontos), quantidade de perícias e idiomas, magias e equipamento inicial"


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
        if "Barbarian" in classes:
            bases.add(10 + des + f.mod("constitution"))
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

    ca, possiveis = inteiro(f.combate.get("armorClass")), cas_possiveis(f)
    if ca not in possiveis:
        contas = " ou ".join(map(str, sorted(possiveis)))
        confirmar.append(f"CA está em {ca}; pela armadura equipada a conta dá **{contas}**.")
    if sum(1 for a in f.armaduras if a.get("equipped") and a.get("type") == "shield") > 1:
        corrigir.append("Há dois escudos equipados; só um conta para a CA.")

    inicial = next((k for k in f.classes if k.get("isStartingClass")), (f.classes or [{}])[0])
    for a in SALVAGUARDAS.get(inicial.get("name"), "").split():
        if not f.c["attributes"][a].get("savingThrowProficiency"):
            corrigir.append(f"Falta marcar a proficiência na salvaguarda de {ATRIBUTOS[a]}.")

    for p in f.c.get("pendingActions") or []:
        if isinstance(p, dict) and not p.get("dismissedAt") and p.get("type") not in AVISOS_IGNORADOS:
            corrigir.append(f"Escolha pendente no Ice5e: {traducao.aviso(p.get('type'), p.get('title'))}.")

    capacidade = inteiro(f.c["attributes"]["strength"]["score"]) * 15
    capacidade = max(capacidade, inteiro(f.c["equipment"].get("carryingCapacity")))
    if f.peso > capacidade:
        corrigir.append(f"Peso de {f.peso:g} lb passa da capacidade de {capacidade} lb.")
    if sum(1 for i in f.itens if i.get("attuned")) > 3:
        corrigir.append("Há mais de 3 itens sintonizados.")

    personalidade = f.c.get("personality") or {}
    campos = {"traits": "traços", "ideals": "ideais", "bonds": "vínculos", "flaws": "defeitos", "backstory": "história"}
    vazios = [pt for k, pt in campos.items() if not normalizar(personalidade.get(k) or "")]
    if vazios:
        confirmar.append(f"Personalidade sem preencher: {', '.join(vazios)}.")
    return corrigir, confirmar
