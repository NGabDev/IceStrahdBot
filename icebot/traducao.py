"""Mostra em português o que o Ice5e exporta em inglês. O que não conhece (texto do jogador) fica como está."""
import re

from .fichas import normalizar

DANOS = {
    "Acid": "ácido", "Bludgeoning": "concussão", "Cold": "frio", "Fire": "fogo", "Force": "energia",
    "Lightning": "elétrico", "Necrotic": "necrótico", "Piercing": "perfuração", "Poison": "veneno",
    "Psychic": "psíquico", "Radiant": "radiante", "Slashing": "corte", "Thunder": "trovejante",
}
CLASSES = {
    "Artificer": "Artífice", "Barbarian": "Bárbaro", "Bard": "Bardo", "Cleric": "Clérigo", "Druid": "Druida",
    "Fighter": "Guerreiro", "Monk": "Monge", "Paladin": "Paladino", "Ranger": "Patrulheiro", "Rogue": "Ladino",
    "Sorcerer": "Feiticeiro", "Warlock": "Bruxo", "Wizard": "Mago",
}
ESPECIES = {
    "Dwarf": "Anão", "Elf": "Elfo", "Halfling": "Pequenino", "Human": "Humano", "Dragonborn": "Draconato",
    "Gnome": "Gnomo", "Half-Elf": "Meio-Elfo", "Half-Orc": "Meio-Orc", "Satyr": "Sátiro", "Plasmoid": "Plasmoide",
    "Goliath": "Golias", "Fairy": "Fada", "Lizardfolk": "Povo Lagarto", "Shifter": "Metamorfo",
    "Changeling": "Changeling", "Orc": "Orc", "Triton": "Tritão",
}
ANTECEDENTES = {
    "Acolyte": "Acólito", "Charlatan": "Charlatão", "Criminal": "Criminoso", "Entertainer": "Artista",
    "Folk Hero": "Herói do Povo", "Guild Artisan": "Artesão da Guilda", "Hermit": "Eremita", "Noble": "Nobre",
    "Outlander": "Forasteiro", "Sage": "Sábio", "Sailor": "Marinheiro", "Soldier": "Soldado", "Urchin": "Órfão",
    "Haunted One": "Assombrado", "Astral Drifter": "Andarilho Astral", "Custom Background": "Antecedente Personalizado",
}
# itens como o Ice5e escreve, sem a parte entre parênteses
ITENS = {
    # armas
    "Club": "Porrete", "Dagger": "Adaga", "Greatclub": "Clava Grande", "Handaxe": "Machadinha", "Javelin": "Azagaia",
    "Light Hammer": "Martelo Leve", "Mace": "Maça", "Quarterstaff": "Bordão", "Sickle": "Foice Curta", "Spear": "Lança",
    "Light Crossbow": "Besta Leve", "Dart": "Dardo", "Shortbow": "Arco Curto", "Sling": "Funda",
    "Battleaxe": "Machado de Batalha", "Flail": "Mangual", "Glaive": "Glaive", "Greataxe": "Machado Grande",
    "Greatsword": "Espada Grande", "Halberd": "Alabarda", "Lance": "Lança de Montaria", "Longsword": "Espada Longa",
    "Maul": "Malho", "Morningstar": "Maça Estrela", "Pike": "Pique", "Rapier": "Rapieira", "Scimitar": "Cimitarra",
    "Shortsword": "Espada Curta", "Trident": "Tridente", "War Pick": "Picareta de Guerra",
    "Warhammer": "Martelo de Guerra", "Whip": "Chicote", "Blowgun": "Zarabatana", "Hand Crossbow": "Besta de Mão",
    "Heavy Crossbow": "Besta Pesada", "Longbow": "Arco Longo", "Net": "Rede",
    "Unarmed Strike": "Ataque Desarmado", "Claws": "Garras", "Ram": "Chifrada", "Bite": "Mordida", "Horns": "Chifres",
    # armaduras
    "Padded": "Armadura Acolchoada", "Leather": "Armadura de Couro", "Leather Armor": "Armadura de Couro",
    "Studded Leather": "Armadura de Couro Batido", "Hide": "Gibão de Peles", "Chain Shirt": "Camisão de Malha",
    "Scale Mail": "Brunea", "Breastplate": "Peitoral", "Half Plate": "Meia-Armadura", "Ring Mail": "Cota de Anéis",
    "Chain Mail": "Cota de Malha", "Splint": "Cota de Talas", "Plate": "Armadura de Placas", "Shield": "Escudo",
    # equipamento
    "Abacus": "Ábaco", "Acid": "Ácido", "Alchemist's Fire": "Fogo Alquímico", "Amulet": "Amuleto",
    "Antitoxin": "Antídoto", "Arcane Focus": "Foco Arcano", "Arrows": "Flechas", "Backpack": "Mochila",
    "Ball Bearings": "Esferas de Metal", "Barrel": "Barril", "Basket": "Cesto", "Bedroll": "Saco de Dormir",
    "Bell": "Sino", "Blanket": "Cobertor", "Block and Tackle": "Roldana e Polia", "Bolts": "Virotes",
    "Crossbow Bolts": "Virotes de Besta", "Book": "Livro", "Bucket": "Balde", "Caltrops": "Estrepes", "Candle": "Vela",
    "Chain": "Corrente", "Chalk": "Giz", "Chest": "Baú", "Climber's Kit": "Kit de Escalada",
    "Common Clothes": "Roupas Comuns", "Costume Clothes": "Roupas de Fantasia", "Fine Clothes": "Roupas Finas",
    "Traveler's Clothes": "Roupas de Viajante", "Component Pouch": "Bolsa de Componentes", "Crowbar": "Pé de Cabra",
    "Crystal": "Cristal", "Diary": "Diário", "Dice Set": "Jogo de Dados", "Disguise Kit": "Kit de Disfarce",
    "Druidic Focus": "Foco Druídico", "Fishing Tackle": "Equipamento de Pesca", "Flask": "Frasco",
    "Forgery Kit": "Kit de Falsificação", "Grappling Hook": "Arpéu", "Hammer": "Martelo",
    "Healer's Kit": "Kit de Curandeiro", "Hempen Rope": "Corda de Cânhamo", "Silk Rope": "Corda de Seda",
    "Herbalism Kit": "Kit de Herbalismo", "Holy Symbol": "Símbolo Sagrado", "Holy Water": "Água Benta",
    "Hooded Lantern": "Lanterna Coberta", "Bullseye Lantern": "Lanterna Furta-Fogo", "Hourglass": "Ampulheta",
    "Hunting Trap": "Armadilha de Caça", "Ink": "Tinta", "Ink Pen": "Caneta Tinteiro", "Ladder": "Escada de Mão",
    "Lamp": "Lamparina", "Lock": "Fechadura", "Lute": "Alaúde", "Magnifying Glass": "Lupa", "Manacles": "Algemas",
    "Map or Scroll Case": "Estojo de Mapas ou Pergaminhos", "Mess Kit": "Kit de Refeição", "Steel Mirror": "Espelho de Aço",
    "Oil": "Óleo", "Orb": "Orbe", "Paper": "Papel", "Parchment": "Pergaminho", "Perfume": "Perfume", "Piton": "Píton",
    "Playing Card Set": "Baralho", "Poisoner's Kit": "Kit de Venenos", "Basic Poison": "Veneno Básico",
    "Pole": "Vara", "Potion of Healing": "Poção de Cura", "Pouch": "Algibeira", "Quill": "Pena de Escrever",
    "Quiver": "Aljava", "Rations": "Rações de Viagem", "Robes": "Robe", "Rod": "Bastão", "Rope": "Corda", "Sack": "Saco",
    "Sealing Wax": "Cera para Lacre", "Shovel": "Pá", "Signal Whistle": "Apito", "Signet Ring": "Anel de Sinete",
    "Small knife": "Faca Pequena", "Soap": "Sabão", "Spellbook": "Grimório", "Spyglass": "Luneta", "Staff": "Cajado",
    "String": "Barbante", "Tent": "Tenda", "Thieves' Tools": "Ferramentas de Ladrão", "Tinderbox": "Caixa de Fogo",
    "Torch": "Tocha", "Totem": "Totem", "Vestments": "Vestes Religiosas", "Vial": "Frasco Pequeno", "Wand": "Varinha",
    "Waterskin": "Odre", "Whetstone": "Pedra de Amolar", "Wooden Stake": "Estaca de Madeira",
    # itens de antecedente
    "Letter from a late colleague that poses a question you still cannot answer":
        "Carta de um colega falecido com uma pergunta que você ainda não sabe responder",
    "Trophy from an animal you killed": "Troféu de um animal que você abateu",
}
PARENTESES = {
    "Holy Symbol": "símbolo sagrado", "flask": "frasco", "vial": "frasco pequeno", "1 day": "1 dia",
    "50 feet": "50 pés, 15 m", "10 feet": "10 pés, 3 m", "bag of 1,000": "saco com 1.000",
    "1-ounce bottle": "frasco de 1 onça", "one sheet": "uma folha",
}
DESCRICOES = {
    "Holds 1 cubic foot or 30 lbs of gear. Can strap items to outside.":
        "Leva 30 lb (13,5 kg) ou 1 pé cúbico de equipamento. Dá para prender itens do lado de fora.",
    "Tin box with cup, cutlery, cooking pan with clamp.": "Caixa de lata com copo, talheres e panela, presa por um fecho.",
    "Flint, firesteel, tinder. Light a torch as an action or fire in 1 minute.":
        "Pederneira, aço e material inflamável. Acende uma tocha com uma ação, ou outro fogo em 1 minuto.",
    "Bright light 20 ft, dim light +20 ft. Burns 1 hour. 1 fire dmg as improvised weapon.":
        "Luz plena em 20 pés (6 m) e penumbra por mais 20 pés (6 m). Queima 1 hora. Acertar um ataque com ela acesa causa 1 de dano de fogo.",
    "Dried food suitable for extended travel.": "Comida seca para viagens longas.",
    "Holds 4 pints of liquid.": "Leva 4 pintas (quase 2 litros) de líquido.",
    "2 HP. Can be burst with DC 17 STR check.": "2 PV. Pode ser arrebentada com um teste de Força CD 17.",
    "Holds 1/5 cubic foot or 6 lbs of gear.": "Leva 6 lb (2,7 kg) ou 1/5 de pé cúbico de equipamento.",
    "Holds 12 cubic feet or 300 lbs of gear.": "Leva 300 lb (135 kg) ou 12 pés cúbicos de equipamento.",
    "Advantage on STR checks where leverage can be applied.": "Vantagem nos testes de Força em que a alavanca possa ser usada.",
    "A holy symbol depicting a deity. Can be used as a spellcasting focus for divine spells.":
        "Símbolo sagrado de um deus. Clérigo e Paladino podem usá-lo como foco de conjuração.",
    "DC 20 STR to break or DC 15 to pick. AC 19, 15 HP.":
        "Quebrar: Força CD 20. Escapar: Destreza CD 20. Abrir com ferramentas de ladrão: Destreza CD 15. 15 PV.",
    "Cover 5 ft square or creature. If ignited, 5 fire damage for 2 rounds.":
        "Cobre uma criatura ou uma área de 5 pés (1,5 m) de lado. Se pegar fogo, causa 5 de dano de fogo; no chão, queima por 2 rodadas.",
    "Splash or throw 20 ft. 2d6 radiant to fiends/undead on hit.":
        "Com uma ação, jogue em alguém a até 5 pés (1,5 m) ou arremesse a até 20 pés (6 m). Se acertar corruptor ou morto-vivo, causa 2d6 de dano radiante.",
    "DC 13 DEX save or take 1d4 piercing, can't move. DC 13 STR to escape.":
        "Teste de resistência de Destreza CD 13; se falhar, 1d4 de dano de perfuração e fica presa. Soltar-se: Força CD 13.",
    "An arcane focus that can be used to cast spells. Can also be used as a quarterstaff.":
        "Foco arcano, usado para conjurar magias. Também serve como bordão.",
    "Arrows for longbows and shortbows.": "Flechas para arco longo e arco curto.",
    "100 pages, essential for wizards.": "100 páginas. Essencial para o Mago.",
    "Holds up to 10 rolled sheets of paper or 5 parchment sheets.": "Leva até 10 folhas de papel ou 5 de pergaminho, enroladas.",
    "Clippers, mortar and pestle, pouches, vials. Create antitoxin and potions of healing.":
        "Tesouras, pilão, bolsinhas e frascos. Usado para criar antídoto e poções de cura.",
    "Small file, lockpicks, small mirror, scissors, pliers. Required to pick locks and disarm traps.":
        "Lima, gazuas, espelhinho, tesoura e alicate. Usadas para abrir fechaduras e desarmar armadilhas.",
    "Cover 10 ft square area. DC 10 DEX save or fall prone.":
        "Cobrem uma área de 10 pés (3 m) de lado. Teste de resistência de Destreza CD 10; se falhar, fica caído.",
    "Dim light 5 ft radius for 1 hour.": "Por 1 hora, luz plena em 5 pés (1,5 m) e penumbra por mais 5 pés (1,5 m).",
    "Bright light 30 ft, dim light +30 ft. Burns 6 hours. Hood reduces to dim 5 ft.":
        "Luz plena em 30 pés (9 m) e penumbra por mais 30 pés (9 m). Queima 6 horas. Coberta, só penumbra em 5 pés (1,5 m).",
    "Holds up to 20 arrows.": "Leva até 20 flechas.",
}
AVISOS = {
    "choose-fighting-style": "escolher o Estilo de Luta", "choose-invocations": "escolher as Invocações Místicas",
    "choose-subclass": "escolher a subclasse", "choose-feat": "escolher o talento",
    "choose-asi": "escolher o aumento de atributo ou talento", "choose-expertise": "escolher a Especialização",
    "choose-skills": "escolher as perícias", "choose-languages": "escolher os idiomas",
}
_ITENS = {normalizar(k): v for k, v in ITENS.items()}


def item(nome) -> str:
    """"Hempen Rope (50 feet)" vira "Corda de Cânhamo (50 pés, 15 m)"."""
    nome = str(nome)
    base, abre, resto = nome.partition(" (")
    pt = _ITENS.get(normalizar(base)) or _ITENS.get(normalizar(base).removesuffix(" armor"))  # "Hide Armor" = "Hide"
    if not pt:
        return nome
    dentro = resto.removesuffix(")")
    return f"{pt} ({PARENTESES.get(dentro, dentro)})" if abre else pt


def dano(tipo) -> str:
    return DANOS.get(str(tipo or "").strip().title(), str(tipo or ""))


def classe(nome) -> str:
    return CLASSES.get(nome, str(nome or "?"))


def especie(nome) -> str:
    return ESPECIES.get(nome, str(nome or "?"))


def descricao(texto) -> str:
    texto = str(texto or "").strip()
    if m := re.fullmatch(r"Starting equipment from (.+)", texto):
        return f"Equipamento inicial de {classe(m[1])}."
    if m := re.fullmatch(r"From (.+) background", texto):
        return f"Veio do antecedente {ANTECEDENTES.get(m[1], m[1])}."
    if texto.startswith("A sharpened stake of hardwood."):
        return "Estaca afiada de madeira dura. Em combate, conta como arma improvisada (1d4 de perfuração)."
    return DESCRICOES.get(texto, texto)


def aviso(tipo, titulo) -> str:
    return AVISOS.get(tipo) or str(titulo or tipo)[:100]
