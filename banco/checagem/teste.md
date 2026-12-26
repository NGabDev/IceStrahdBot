# Teste da busca e das bases de /regra

Rodado em 26/12/2026 sobre `regras_banco.json` das 16:07 e `regras.py` das 16:05. Só leitura; bot não foi ligado. **375 certas em 433 = 86.6%.**
Das 58 erradas, 38 não devolvem nada e 20 mostram outra página. Em perguntas em forma de frase, 1 de 19 acerta.
O resultado esperado foi definido antes de rodar. Depois da 1ª rodada corrigi 7 gabaritos: aceitei a página do item em inglês (longsword, dagger, armadura de couro) e a regra Cone, passei `pular` e `escudo arcano` para erro, e em `flanquear` deixei só "não encontrei".

## Consultas erradas
| Consulta | Veio | Deveria vir | Posição |
|---|---|---|---|
| exaustao nivel 3 | nada | Exhaustion | fora dos 6 |
| paralizado | nada | Paralyzed | fora dos 6 |
| envenenados | nada | Poisoned | fora dos 6 |
| o que acontece quando estou envenenado | nada | Poisoned | fora dos 6 |
| estou caído, como levanto | nada | Being Prone / Prone | fora dos 6 |
| como agarrar alguém | nada | Grappling | fora dos 6 |
| como funciona agarrar | nada | Grappling | fora dos 6 |
| derrubar inimigo | nada | Shoving a Creature | fora dos 6 |
| como me esconder | nada | Hide / Hiding | fora dos 6 |
| ataques de oportunidade | Ações em combate e ação improvisada (Actions in Combat) [Regra] | Opportunity Attack | fora dos 6 |
| como funciona crítico | nada | Critical Hit | fora dos 6 |
| lutar com duas armas | Ambidestro (Dual Wielder) [Talento] | Two-Weapon Fighting | fora dos 6 |
| flanquear | Ajudar (Help) [Regra] | não encontrei | fora dos 6 |
| o que acontece com 0 pv | nada | Dropping to 0 Hit Points | fora dos 6 |
| resistência a dano | Proteção contra Lâminas (Blade Ward) [Magia] | Damage Resistance and Vulnerability | 2 |
| lutar debaixo d'água | nada | Underwater Combat | fora dos 6 |
| percepção passiva | Surpresa (Surprise) [Regra] | Passive Checks | 2 |
| quanto peso posso carregar | nada | Carrying Capacity | fora dos 6 |
| quanto tempo dura um descanso longo | nada | Long Rest | fora dos 6 |
| pular | Salto (Jump) [Magia] | Long Jump / High Jump / Jumping | 2 |
| quanto eu pulo | nada | Long Jump / High Jump | fora dos 6 |
| aumento de atributo | Subir de nível (Gaining a Level) [Regra] | Ability Score Improvement | 2 |
| como funciona concentração | nada | Concentration | fora dos 6 |
| componentes materiais | Bolsa de componentes (Component Pouch) [Equipamento] | Components: V, S, M | 2 |
| cd das magias | Artífice, níveis 1–3 (Artificer) · TCE [Suplemento] | Spell Save DC | 3 |
| persepção | nada | Perception | fora dos 6 |
| investigar | Pesquisar (Researching) [Regra] | Investigation / Search | fora dos 6 |
| mentir | Disputas (Contests) [Regra] | Deception | 2 |
| persuadir | nada | Persuasion | fora dos 6 |
| diferença entre percepção e investigação | nada | Perception / Investigation | fora dos 6 |
| quantas fúrias por dia | nada | Rage | fora dos 6 |
| totem | Totem [Equipamento] | Path of the Totem Warrior | 2 |
| círculo dos esporos | nada | Druid Circles | fora dos 6 |
| copiar magia para o grimório | nada | Spellbook | fora dos 6 |
| ataque extra | Atacar (Attack Action) [Regra] | Barbarian Extra Attack / Paladin Extra Attack / Ranger Extra Attack / Extra Attack | 2 |
| guerreiro | Estilos de luta novos (Fighting Styles) · TCE [Suplemento] | Fighter / Second Wind / Fighting Style (não há visão geral dessa classe) | fora dos 6 |
| clérigo | Andarilho Astral (Astral Drifter) · AAG [Suplemento] | Cleric / Divine Domain / Spellcasting (não há visão geral dessa classe) | fora dos 6 |
| elfa | nada | Elf | fora dos 6 |
| tifling | nada | Tiefling | fora dos 6 |
| robusto | Pequenino (Halfling) [Raça] | Tough | 2 |
| quanto custa espada longa | nada | Martial Melee Weapons, One-Handed | fora dos 6 |
| dano da adaga | nada | Simple Weapons | fora dos 6 |
| ca | Jogada de ataque, modificadores e 1 ou 20 natural (Attack Rolls) [Regra] | Armor Table / Armor Proficiency | fora dos 6 |
| classe de armadura | Jogada de ataque, modificadores e 1 ou 20 natural (Attack Rolls) [Regra] | Armor Table / Armor Proficiency | fora dos 6 |
| quanto tempo pra vestir armadura | nada | Donning and Doffing Armor | fora dos 6 |
| poções de cura | nada | Potion of Healing | fora dos 6 |
| quantas peças de prata vale uma de ouro | nada | Coinage | fora dos 6 |
| bolas de fogo | nada | Fireball | fora dos 6 |
| bola de fgo | nada | Fireball | fora dos 6 |
| maldição | Danação (Hex) [Magia] | Bestow Curse / Remove Curse | 2 |
| escudo arcano | Escudo (Shield) [Equipamento] | Égide (Shield), a magia | 2 |
| polimorfar | nada | Polymorph | fora dos 6 |
| polimorfia | nada | Polymorph | fora dos 6 |
| muralha de fogo | nada | Wall of Fire | fora dos 6 |
| porta dimensional | nada | Dimension Door | fora dos 6 |
| cone de frio | nada | Cone of Cold | fora dos 6 |
| banimento | nada | Banishment | fora dos 6 |
| magia fireball dano | nada | Fireball | fora dos 6 |

## Problemas por gravidade
**Alta**
- Frase não funciona: a busca exige que toda palavra com mais de 2 letras esteja no nome ou nas chaves de uma página. "como funciona concentração" e "quanto custa espada longa" dizem "Não encontrei". Falta ignorar palavras vazias (como, funciona, quanto, custa, dano, magia).

**Média**
- Plural ("envenenados", "poções de cura", "bolas de fogo") e erro leve ("paralizado", "tifling", "bola de fgo") não acham nada. "ataques de oportunidade" abre a página errada.
- 146 das 158 magias que só existem em inglês não têm nome em português na busca (quase todas de 4º nível ou mais): porta dimensional, banimento, muralha de fogo, cone de frio. "metamorfose", "desintegrar" e "praga" abrem a errata, não a magia.
- "escudo arcano" abre o escudo equipamento; a magia Égide é o 2º. Causa: "escudo arcano, escudo" é apelido de "Shield", e as duas páginas têm esse nome.
- Texto do SRD em inglês anterior à errata, sem aviso, contradiz a página de errata: Contagion (doença logo no acerto), Phantasmal Killer (teste no começo do turno; o certo é no fim), Disintegrate ("reduces"), Mass Cure Wounds e Mass Heal (conjuração; o certo é evocação), Polymorph (não exclui alvo com 0 PV).
- "Ataque corpo a corpo" se contradiz: o aviso diz que o ataque desarmado saiu da tabela de armas, e a regra embaixo diz "como mostra a tabela de armas". "Tamanho, espaço e espremer-se": o aviso diz quatro criaturas Grandes, a regra ainda diz cinco.
- "VERIFICAR" aparece para o jogador em 4 páginas, 5 vezes: Artífice, Druida (2), Eladrin, Estilos de luta novos.

**Baixa**
- 9 páginas do SRD têm tabela com `|`, que o Discord não desenha: Size Categories, Standard Exchange Rates, Animate Objects, Confusion, Control Weather, Creation, Reincarnate, Scrying, Teleport (1/2). Animate Objects e Control Weather têm também `#####`.
- "Errata: Magias e exaustão" tem asteriscos soltos nos nomes das magias (`**Respingo ácido* (`). "Cura" tem "cap. 8PDF 187".
- Páginas repetidas em português e inglês sobre o mesmo assunto: Jumping, Reactions, Instant Death, Critical Hits, Hideous Laughter, Lifting and Carrying, Components.
- Nomes diferentes para a mesma coisa: Haste é "Celeridade" na página e "velocidade" no Círculo da Terra (buscar "velocidade" abre Deslocamento). "Aumento no Valor de Atributo" e "de Habilidade".
- `#` seguido de 5000 dígitos dá ValueError; o jogador vê "Algo deu errado aqui". `#-1` e `# 5` viram busca pelo número e mostram uma regra qualquer.
- Páginas do Notion citam "liberado pelo Mestre em 25/12/2026" e "Decisão da mesa". Não é enredo, mas é bastidor.

## Vazamento
- Nenhum nome, lugar, item, monstro ou enredo da aventura nas três bases, e nenhum dos 7 nomes da mesa. Procurei cerca de 260 termos no texto bruto e uns 40 na busca.
- Ponto a decidir: "Assombrado (Haunted One) · VRGR". A sigla é do livro Van Richten's Guide to Ravenloft. Não conta enredo, mas aponta para o cenário. Dá para trocar a sigla.
- Falsos alarmes: Toque Vampírico; "vampires" num exemplo de uma magia do SRD; "amber" e "âmbar" como componente de Relâmpago; "Mordenkainen's Tome of Foes" como nome de livro.

## Limites do Discord: tudo passou
1343 entradas: título até 102, descrição até 3491, rodapé até 239, total até 3588. Em 4.726 consultas (nomes, chaves e as deste teste): campo "Veja também" até 378, total até 3754, no máximo 25 opções, todas com nome de 1 a 100. Dois rótulos saem cortados no limite de 100. Nenhum negrito aberto e nenhum HTML.

## Entradas estranhas
Vazio, espaços, emoji, `.*`, `(`, `\`, `**`, `#99999`, 6000 letras: "Não encontrei", sem erro. `#0` abre a primeira página. `@everyone` só vira busca.

## Regra de 2024 e contradições
- Nenhuma regra de 2024. As duas menções a 2024 são avisos de erro comum.
- Comparei por script as 168 magias do banco que existem no SRD: nível, escola, tempo, alcance, componentes, duração, dados, classes e números do corpo. As diferenças vistas eram de formato, da errata ou da lista de classes do SRD. As outras 37 não estão no SRD; não tive com o que comparar.
- Li lado a lado Notion e banco nos assuntos comuns (condições, morte, descanso, errata, esconder, duas armas). Fora os casos acima, os números batem. Preços, pesos e dano das armas e armaduras batem com o SRD. Não li lado a lado as perícias e os antecedentes.


## Consultas certas
| Consulta | 1º resultado |
|---|---|
| cego | Cego (Blinded) [Condição] |
| cegueira | Cego (Blinded) [Condição] |
| enfeiticado | Enfeitiçado (Charmed) [Condição] |
| surdo | Surdo (Deafened) [Condição] |
| amedrontado | Amedrontado (Frightened) [Condição] |
| assustado | Amedrontado (Frightened) [Condição] |
| agarrado | Agarrado (Grappled) [Condição] |
| incapacitado | Incapacitado (Incapacitated) [Condição] |
| invisivel | Invisível (Invisible) [Condição] |
| paralisado | Paralisado (Paralyzed) [Condição] |
| petrificado | Petrificado (Petrified) [Condição] |
| envenenado | Envenenado (Poisoned) [Condição] |
| caido | Caído (Prone) [Condição] |
| derrubado | Caído (Prone) [Condição] |
| contido | Contido (Restrained) [Condição] |
| impedido | Contido (Restrained) [Condição] |
| atordoado | Atordoado (Stunned) [Condição] |
| inconsciente | Inconsciente (Unconscious) [Condição] |
| exaustão | Exaustão (Exhaustion) [Condição] |
| niveis de exaustão | Exaustão (Exhaustion) [Condição] |
| condições | Como as condições funcionam (Conditions) [Regra] |
| stunned | Atordoado (Stunned) [Condição] |
| grappled | Agarrado (Grappled) [Condição] |
| restrained | Contido (Restrained) [Condição] |
| agarrar | Agarrar e disputas em combate (Grappling, Contests in Combat) [Regra] |
| empurrar | Empurrar uma criatura (Shoving a Creature) [Regra] |
| esquivar | Esquivar (Dodge) [Regra] |
| esquiva | Esquivar (Dodge) [Regra] |
| disparada | Disparada (Dash) [Regra] |
| correr | Disparada (Dash) [Regra] |
| desengajar | Desengajar (Disengage) [Regra] |
| ajudar | Ajudar (Help) [Regra] |
| ajuda | Ajudar (Help) [Regra] |
| esconder | Esconder (Hide) [Regra] |
| preparar ação | Preparar (Ready) [Regra] |
| usar um objeto | Usar um objeto (Use an Object) [Regra] |
| beber poção | Poção de cura (Potion of Healing) [Equipamento] |
| ataque de oportunidade | Ataque de oportunidade (Opportunity Attack) [Regra] |
| opportunity attack | Ataque de oportunidade (Opportunity Attack) [Regra] |
| reação | Reação (Reaction) [Regra] |
| reacao | Reação (Reaction) [Regra] |
| ação bônus | Ação bônus (Bonus Action) [Regra] |
| acao bonus | Ação bônus (Bonus Action) [Regra] |
| bonus action | Ação bônus (Bonus Action) [Regra] |
| iniciativa | Iniciativa (Initiative) [Regra] |
| surpresa | Surpresa (Surprise) [Regra] |
| surpreendido | Surpresa (Surprise) [Regra] |
| cobertura | Cobertura (Cover) [Regra] |
| meia cobertura | Cobertura (Cover) [Regra] |
| três quartos de cobertura | Cobertura (Cover) [Regra] |
| acerto crítico | Acerto crítico (Critical Hit) [Regra] |
| critico | Acerto crítico (Critical Hit) [Regra] |
| duas armas | Combate com duas armas (Two-Weapon Fighting) [Regra] |
| combate com duas armas | Combate com duas armas (Two-Weapon Fighting) [Regra] |
| ataque desarmado | Ataque corpo a corpo, alcance e ataque desarmado (Melee Attacks) [Regra] |
| soco | Ataque corpo a corpo, alcance e ataque desarmado (Melee Attacks) [Regra] |
| terreno difícil | Terreno difícil (Difficult Terrain) [Regra] |
| testes contra a morte | Testes de resistência contra a morte (Death Saving Throws) [Regra] |
| teste de morte | Testes de resistência contra a morte (Death Saving Throws) [Regra] |
| death save | Testes de resistência contra a morte (Death Saving Throws) [Regra] |
| morte instantânea | Cair a 0 PV: morte instantânea e inconsciência (Dropping to 0 Hit Points) [Regra] |
| estabilizar | Estabilizar uma criatura (Stabilizing a Creature) [Regra] |
| pv temporários | Pontos de vida temporários (Temporary Hit Points) [Regra] |
| pontos de vida temporarios | Pontos de vida temporários (Temporary Hit Points) [Regra] |
| nocautear | Nocautear uma criatura (Knocking a Creature Out) [Regra] |
| tipos de dano | Tipos de dano (Damage Types) [Regra] |
| vulnerabilidade | Resistência e vulnerabilidade a dano (Damage Resistance and Vulnerability) [Regra] |
| combate montado | Combate montado (Mounted Combat) [Regra] |
| combate subaquático | Combate subaquático (Underwater Combat) [Regra] |
| ataque à distância | Ataque à distância, alcance e inimigo ao lado (Ranged Attacks) [Regra] |
| dividir movimento | Deslocamento: dividir, entre ataques e várias velocidades (Movement) [Regra] |
| movimento | Deslocamento: dividir, entre ataques e várias velocidades (Movement) [Regra] |
| sacar arma | Interagir com objetos e outras atividades no turno (Other Activity on Your Turn) [Regra] |
| abrir fechadura | Abrir fechaduras e forçar portas (Pick a Lock, Force Open a Door) [Regra] |
| arrombar porta | Abrir fechaduras e forçar portas (Pick a Lock, Force Open a Door) [Regra] |
| atacar invisível | Atacantes e alvos não vistos (Unseen Attackers and Targets) [Regra] |
| grid | Variante: jogar em grade quadriculada (Playing on a Grid) [Regra] |
| levantar | Caído: deitar, levantar e rastejar (Being Prone) [Regra] |
| vantagem | Vantagem e desvantagem (Advantage and Disadvantage) [Regra] |
| desvantagem | Vantagem e desvantagem (Advantage and Disadvantage) [Regra] |
| bônus de proficiência | Bônus de proficiência (Proficiency Bonus) [Regra] |
| proficiencia | Bônus de proficiência (Proficiency Bonus) [Regra] |
| teste de resistência | Testes de resistência (Saving Throws) [Regra] |
| salvaguarda | Testes de resistência (Saving Throws) [Regra] |
| saving throw | Testes de resistência (Saving Throws) [Regra] |
| teste em grupo | Teste em grupo (Group Checks) [Regra] |
| capacidade de carga | Capacidade de carga (Carrying Capacity) [Regra] |
| descanso curto | Descanso curto (Short Rest) [Regra] |
| descanso longo | Descanso longo (Long Rest) [Regra] |
| descansar | Descanso curto (Short Rest) [Regra] |
| long rest | Descanso longo (Long Rest) [Regra] |
| dados de vida | Descanso curto (Short Rest) [Regra] |
| queda | Queda (Falling) [Regra] |
| dano de queda | Queda (Falling) [Regra] |
| cair de altura | Queda (Falling) [Regra] |
| sufocar | Prender a respiração e sufocar (Suffocating) [Regra] |
| prender a respiração | Prender a respiração e sufocar (Suffocating) [Regra] |
| afogar | Prender a respiração e sufocar (Suffocating) [Regra] |
| salto em distância | Salto em distância (Long Jump) [Regra] |
| visão no escuro | Visão no escuro (Darkvision) [Regra] |
| darkvision | Visão no escuro (Darkvision) [Regra] |
| penumbra | Luz plena, penumbra e escuridão (Bright Light, Dim Light, and Darkness) [Regra] |
| escalar | Escalar, nadar e rastejar (Climbing, Swimming, and Crawling) [Regra] |
| nadar | Escalar, nadar e rastejar (Climbing, Swimming, and Crawling) [Regra] |
| fome | Comida e fome (Food) [Regra] |
| ritmo de viagem | Ritmo de viagem (Travel Pace) [Regra] |
| inspiração | Inspiração (Inspiration) [Regra] |
| xp | Tabela de XP e bônus de proficiência (Character Advancement) [Regra] |
| subir de nível | Subir de nível (Gaining a Level) [Regra] |
| multiclasse | Multiclasse: regras gerais (Multiclassing) [Regra] |
| multiclass | Multiclasse: regras gerais (Multiclassing) [Regra] |
| modificador de atributo | Valores de atributo e modificadores (Ability Scores and Modifiers) [Regra] |
| concentração | Concentração (Concentration) [Regra] |
| concentracao | Concentração (Concentration) [Regra] |
| perder concentração | Concentração (Concentration) [Regra] |
| rituais | Rituais (Rituals) [Regra] |
| ritual | Rituais (Rituals) [Regra] |
| componentes | Componentes verbais, somáticos e materiais (Components: V, S, M) [Regra] |
| espaços de magia | Espaços de magia (Spell Slots) [Regra] |
| spell slots | Espaços de magia (Spell Slots) [Regra] |
| espaço de magia | Espaços de magia (Spell Slots) [Regra] |
| magias preparadas | Magias conhecidas e preparadas (Known and Prepared Spells) [Regra] |
| truques | Truques (Cantrips) [Regra] |
| truque | Truques (Cantrips) [Regra] |
| cd de magia | CD das suas magias (Spell Save DC) [Regra] |
| duas magias no mesmo turno | Magia de ação bônus e outra magia no turno (Bonus Action Spells) [Regra] |
| magia com armadura | Conjurar usando armadura (Casting in Armor) [Regra] |
| área de efeito | Áreas de efeito (Areas of Effect) [Regra] |
| cone | Cone [Regra] |
| furtividade | Furtividade (Stealth) [Perícia] |
| stealth | Furtividade (Stealth) [Perícia] |
| percepção | Percepção (Perception) [Perícia] |
| percepçao | Percepção (Perception) [Perícia] |
| atletismo | Atletismo (Athletics) [Perícia] |
| acrobacia | Acrobacia (Acrobatics) [Perícia] |
| prestidigitação | Prestidigitação (Sleight of Hand) [Perícia] |
| arcanismo | Arcanismo (Arcana) [Perícia] |
| história | História (History) [Perícia] |
| investigação | Investigação (Investigation) [Perícia] |
| natureza | Natureza (Nature) [Perícia] |
| religião | Religião (Religion) [Perícia] |
| adestrar animais | Adestrar Animais (Animal Handling) [Perícia] |
| lidar com animais | Adestrar Animais (Animal Handling) [Perícia] |
| intuição | Intuição (Insight) [Perícia] |
| insight | Intuição (Insight) [Perícia] |
| medicina | Medicina (Medicine) [Perícia] |
| sobrevivência | Sobrevivência (Survival) [Perícia] |
| enganação | Enganação (Deception) [Perícia] |
| intimidação | Intimidação (Intimidation) [Perícia] |
| intimidar | Intimidação (Intimidation) [Perícia] |
| atuação | Atuação (Performance) [Perícia] |
| persuasão | Persuasão (Persuasion) [Perícia] |
| bárbaro | Bárbaro, visão geral dos níveis 1 a 5 (Barbarian) [Bárbaro 1] |
| barbaro | Bárbaro, visão geral dos níveis 1 a 5 (Barbarian) [Bárbaro 1] |
| furia | Fúria (Rage) [Bárbaro 1] |
| fúria | Fúria (Rage) [Bárbaro 1] |
| rage | Fúria (Rage) [Bárbaro 1] |
| ataque descuidado | Ataque Descuidado (Reckless Attack) [Bárbaro 2] |
| sentido de perigo | Sentido de Perigo (Danger Sense) [Bárbaro 2] |
| berserker | Caminho do Berserker (Path of the Berserker) [Bárbaro 3] |
| paladino | Paladino, visão geral dos níveis 1 a 5 (Paladin) [Paladino 1] |
| cura pelas mãos | Cura pelas Mãos (Lay on Hands) [Paladino 1] |
| imposição de mãos | Cura pelas Mãos (Lay on Hands) [Paladino 1] |
| destruição divina | Destruição Divina (Divine Smite) [Paladino 2] |
| smite | Destruição Divina (Divine Smite) [Paladino 2] |
| divine smite | Destruição Divina (Divine Smite) [Paladino 2] |
| juramento de vingança | Juramento de Vingança (Oath of Vengeance) [Paladino 3] |
| canalizar divindade | Canalizar Divindade do Paladino (Paladin Channel Divinity) [Paladino 3] |
| patrulheiro | Patrulheiro, visão geral dos níveis 1 a 5 (Ranger) [Patrulheiro 1] |
| ranger | Patrulheiro, visão geral dos níveis 1 a 5 (Ranger) [Patrulheiro 1] |
| inimigo favorito | Inimigo Favorito (Favored Enemy) [Patrulheiro 1] |
| explorador natural | Explorador Natural (Natural Explorer) [Patrulheiro 1] |
| mestre das feras | Mestre das Feras (Beast Master) [Patrulheiro 3] |
| caçador | Caçador (Hunter) [Patrulheiro 3] |
| ladino | Ladino, visão geral dos níveis 1 a 5 (Rogue) [Ladino 1] |
| rogue | Ladino, visão geral dos níveis 1 a 5 (Rogue) [Ladino 1] |
| ataque furtivo | Ataque Furtivo (Sneak Attack) [Ladino 1] |
| sneak attack | Ataque Furtivo (Sneak Attack) [Ladino 1] |
| ataque furtiv | Ataque Furtivo (Sneak Attack) [Ladino 1] |
| quando posso usar ataque furtivo | Ataque Furtivo (Sneak Attack) [Ladino 1] |
| ação ardilosa | Ação Ardilosa (Cunning Action) [Ladino 2] |
| assassino | Assassino (Assassin) [Ladino 3] |
| trapaceiro arcano | Trapaceiro Arcano (Arcane Trickster) [Ladino 3] |
| esquiva sobrenatural | Esquiva Sobrenatural (Uncanny Dodge) [Ladino 5] |
| druida | Druida: visão geral, níveis 1 a 5 (Druid) [Druida 1] |
| forma selvagem | Forma Selvagem: usos, ND e duração (Wild Shape) [Druida 2] |
| wild shape | Forma Selvagem: usos, ND e duração (Wild Shape) [Druida 2] |
| círculo da lua | Círculo da Lua (Circle of the Moon) [Druida 2] |
| circulo da terra | Círculo da Terra (Circle of the Land) [Druida 2] |
| bruxo | Bruxo: visão geral, níveis 1 a 5 (Warlock) [Bruxo 1] |
| warlock | Bruxo: visão geral, níveis 1 a 5 (Warlock) [Bruxo 1] |
| magia de pacto | Magia de Pacto (Pact Magic) [Bruxo 1] |
| invocações místicas | Invocações Místicas: regra geral (Eldritch Invocations) [Bruxo 2] |
| arquifada | A Arquifada (The Archfey) [Bruxo 1] |
| grande antigo | O Grande Antigo (The Great Old One) [Bruxo 1] |
| pacto da lâmina | Pacto da Lâmina (Pact of the Blade) [Bruxo 3] |
| mago | Mago: visão geral, níveis 1 a 5 (Wizard) [Mago 1] |
| grimório | Grimório: aprender e copiar magias (Spellbook) [Mago 1] |
| recuperação arcana | Recuperação Arcana (Arcane Recovery) [Mago 1] |
| escola de evocação | Escola de Evocação (School of Evocation) [Mago 2] |
| evocação | Escola de Evocação (School of Evocation) [Mago 2] |
| estilo de luta | Estilo de Luta do Paladino (Paladin Fighting Style) [Paladino 2] |
| artífice | Artífice, níveis 1–3 (Artificer) · TCE [Suplemento] |
| especialização | Especialização do Ladino (Rogue Expertise) [Ladino 1] |
| elfo | Elfo (Elf) [Raça] |
| elf | Elfo (Elf) [Raça] |
| anão | Anão (Dwarf) [Raça] |
| anao | Anão (Dwarf) [Raça] |
| pequenino | Pequenino (Halfling) [Raça] |
| halfling | Pequenino (Halfling) [Raça] |
| humano | Humano (Human) [Raça] |
| humano variante | Humano Variante (Variant Human) [Raça] |
| tiefling | Tiefling (Tiefling) [Raça] |
| meio-elfo | Meio-Elfo (Half-Elf) [Raça] |
| meio elfo | Meio-Elfo (Half-Elf) [Raça] |
| meio-orc | Meio-Orc (Half-Orc) [Raça] |
| gnomo | Gnomo (Gnome) [Raça] |
| draconato | Draconato (Dragonborn) [Raça] |
| tabaxi | Tabaxi (Tabaxi) · MPMM [Suplemento] |
| sátiro | Sátiro (Satyr) · MPMM [Suplemento] |
| plasmoide | Plasmoide (Plasmoid) · AAG [Suplemento] |
| eladrin | Eladrin (Eladrin) · MPMM [Suplemento] |
| thri-kreen | Thri-kreen (Thri-kreen) · AAG [Suplemento] |
| acólito | Acólito (Acolyte) [Antecedente] |
| charlatão | Charlatão (Charlatan) [Antecedente] |
| criminoso | Criminoso (Criminal) [Antecedente] |
| artista | Artista (Entertainer) [Antecedente] |
| herói do povo | Herói do Povo (Folk Hero) [Antecedente] |
| eremita | Eremita (Hermit) [Antecedente] |
| nobre | Nobre (Noble) [Antecedente] |
| forasteiro | Forasteiro (Outlander) [Antecedente] |
| sábio | Sábio (Sage) [Antecedente] |
| marinheiro | Marinheiro (Sailor) [Antecedente] |
| soldado | Soldado (Soldier) [Antecedente] |
| órfão | Órfão (Urchin) [Antecedente] |
| antecedentes | Antecedentes: o que dão e proficiência repetida (Backgrounds) [Antecedente] |
| antecedente | Antecedentes: o que dão e proficiência repetida (Backgrounds) [Antecedente] |
| assombrado | Assombrado (Haunted One) · VRGR [Suplemento] |
| talentos | Talentos: como funcionam (Feats) [Regra] |
| talento | Talentos: como funcionam (Feats) [Regra] |
| sortudo | Sortudo, o talento (Lucky) [Talento] |
| lucky | Sortudo, o talento (Lucky) [Talento] |
| alerta | Alerta (Alert) [Talento] |
| atirador de elite | Atirador de Elite (Sharpshooter) [Talento] |
| sharpshooter | Atirador de Elite (Sharpshooter) [Talento] |
| mestre em armas grandes | Mestre em Armas Grandes (Great Weapon Master) [Talento] |
| gwm | Mestre em Armas Grandes (Great Weapon Master) [Talento] |
| sentinela | Sentinela (Sentinel) [Talento] |
| sentinel | Sentinela (Sentinel) [Talento] |
| conjurador de guerra | Conjurador de Guerra (War Caster) [Talento] |
| war caster | Conjurador de Guerra (War Caster) [Talento] |
| resiliente | Resiliente (Resilient) [Talento] |
| observador | Observador (Observant) [Talento] |
| curandeiro | Curandeiro (Healer) [Talento] |
| iniciado em magia | Iniciado em Magia (Magic Initiate) [Talento] |
| mestre em escudo | Mestre em Escudo (Shield Master) [Talento] |
| polearm master | Mestre em Armas de Haste (Polearm Master) [Talento] |
| ambidestro | Ambidestro (Dual Wielder) [Talento] |
| móvel | Móvel (Mobile) [Talento] |
| espada longa | Armas marciais de uma mão e versáteis (Martial Melee Weapons, One-Handed) [Equipamento] |
| espada curta | Armas marciais de uma mão e versáteis (Martial Melee Weapons, One-Handed) [Equipamento] |
| espada grande | Armas marciais de duas mãos e lança de montaria (Two-Handed Martial Melee Weapons) [Equipamento] |
| rapieira | Armas marciais de uma mão e versáteis (Martial Melee Weapons, One-Handed) [Equipamento] |
| longsword | Longsword [Equipamento] |
| adaga | Armas simples: lista completa (Simple Weapons) [Equipamento] |
| dagger | Dagger [Equipamento] |
| arco longo | Armas marciais à distância (Martial Ranged Weapons) [Equipamento] |
| arco curto | Armas simples: lista completa (Simple Weapons) [Equipamento] |
| besta leve | Armas simples: lista completa (Simple Weapons) [Equipamento] |
| besta pesada | Armas marciais à distância (Martial Ranged Weapons) [Equipamento] |
| machado grande | Armas marciais de duas mãos e lança de montaria (Two-Handed Martial Melee Weapons) [Equipamento] |
| bordão | Armas simples: lista completa (Simple Weapons) [Equipamento] |
| rede | Rede (Net) [Equipamento] |
| acuidade | Propriedade Acuidade (Finesse) [Equipamento] |
| finesse | Propriedade Acuidade (Finesse) [Equipamento] |
| versátil | Propriedade Versátil (Versatile) [Equipamento] |
| arremesso | Propriedade Arremesso (Thrown) [Equipamento] |
| arma improvisada | Armas improvisadas (Improvised Weapons) [Equipamento] |
| armas de prata | Armas prateadas (Silvered Weapons) [Equipamento] |
| armadura | Armaduras: tabela de CA, peso e preço (Armor Table) [Equipamento] |
| armaduras | Armaduras: tabela de CA, peso e preço (Armor Table) [Equipamento] |
| cota de malha | Armaduras: tabela de CA, peso e preço (Armor Table) [Equipamento] |
| armadura de couro | Leather Armor [Equipamento] |
| couro batido | Armaduras: tabela de CA, peso e preço (Armor Table) [Equipamento] |
| armadura de placas | Armaduras: tabela de CA, peso e preço (Armor Table) [Equipamento] |
| escudo | Escudo (Shield) [Equipamento] |
| escudos | Escudo (Shield) [Equipamento] |
| poção de cura | Poção de cura (Potion of Healing) [Equipamento] |
| pocao de cura | Poção de cura (Potion of Healing) [Equipamento] |
| kit de curandeiro | Kit de curandeiro (Healer's Kit) [Equipamento] |
| água benta | Água benta (Holy Water) [Equipamento] |
| fogo alquímico | Fogo alquímico (Alchemist's Fire) [Equipamento] |
| óleo | Óleo (Oil) [Equipamento] |
| tocha | Luz: tocha, vela, lamparina e lanternas (Light Sources) [Equipamento] |
| lanterna | Luz: tocha, vela, lamparina e lanternas (Light Sources) [Equipamento] |
| corda | Corda (Rope) [Equipamento] |
| ferramentas de ladrão | Ferramentas de ladrão (Thieves' Tools) [Equipamento] |
| moedas | Moedas e câmbio (Coinage) [Equipamento] |
| foco arcano | Foco arcano (Arcane Focus) [Equipamento] |
| pacote de aventureiro | Pacotes de equipamento (Equipment Packs) [Equipamento] |
| estalagem | Comida, bebida e hospedagem (Food, Drink, and Lodging) [Equipamento] |
| bola de fogo | Bola de Fogo (Fireball) [Magia] |
| fireball | Bola de Fogo (Fireball) [Magia] |
| fire ball | Bola de Fogo (Fireball) [Magia] |
| mísseis mágicos | Mísseis Mágicos (Magic Missile) [Magia] |
| missil magico | Mísseis Mágicos (Magic Missile) [Magia] |
| curar ferimentos | Curar Ferimentos (Cure Wounds) [Magia] |
| cure wounds | Curar Ferimentos (Cure Wounds) [Magia] |
| palavra curativa | Palavra Curativa (Healing Word) [Magia] |
| palavra de cura | Palavra Curativa (Healing Word) [Magia] |
| rajada mística | Raio Místico (Eldritch Blast) [Magia] |
| raio místico | Raio Místico (Eldritch Blast) [Magia] |
| eldritch blast | Raio Místico (Eldritch Blast) [Magia] |
| hex | Danação (Hex) [Magia] |
| marca do caçador | Marca do Predador (Hunter's Mark) [Magia] |
| armadura arcana | Armadura Arcana (Mage Armor) [Magia] |
| passo nebuloso | Passo Nebuloso (Misty Step) [Magia] |
| misty step | Passo Nebuloso (Misty Step) [Magia] |
| invisibilidade | Invisibilidade (Invisibility) [Magia] |
| voo | Voo (Fly) [Magia] |
| voar | Movimento de voo (Flying Movement) [Regra] |
| contramágica | Contramagia (Counterspell) [Magia] |
| counterspell | Contramagia (Counterspell) [Magia] |
| dissipar magia | Dissipar Magia (Dispel Magic) [Magia] |
| detectar magia | Detectar Magia (Detect Magic) [Magia] |
| identificar | Identificar (Identify) [Magia] |
| sono | Sono (Sleep) [Magia] |
| bênção | Bênção (Bless) [Magia] |
| bencao | Bênção (Bless) [Magia] |
| perdição | Perdição (Bane) [Magia] |
| orientação | Orientação (Guidance) [Magia] |
| mãos mágicas | Mãos Mágicas (Mage Hand) [Magia] |
| ilusão menor | Ilusão Menor (Minor Illusion) [Magia] |
| chama sagrada | Chama Sagrada (Sacred Flame) [Magia] |
| raio de fogo | Raio de Fogo (Fire Bolt) [Magia] |
| raio de gelo | Raio de Gelo (Ray of Frost) [Magia] |
| zombaria viciosa | Zombaria Perversa (Vicious Mockery) [Magia] |
| constrição | Emaranhar (Entangle) [Magia] |
| fogo das fadas | Fogo das Fadas (Faerie Fire) [Magia] |
| teia | Teia (Web) [Magia] |
| imobilizar pessoa | Imobilizar Pessoa (Hold Person) [Magia] |
| enfeitiçar pessoa | Enfeitiçar Pessoa (Charm Person) [Magia] |
| sugestão | Sugestão (Suggestion) [Magia] |
| escuridão | Escuridão (Darkness) [Magia] |
| arma espiritual | Arma Espiritual (Spiritual Weapon) [Magia] |
| guardiões espirituais | Guardiões Espirituais (Spirit Guardians) [Magia] |
| espíritos guardiões | Guardiões Espirituais (Spirit Guardians) [Magia] |
| revivificar | Revivificar (Revivify) [Magia] |
| ressurreição | Resurrection [Magia] |
| reviver os mortos | Raise Dead [Magia] |
| restauração menor | Restauração Menor (Lesser Restoration) [Magia] |
| convocar familiar | Convocar Familiar (Find Familiar) [Magia] |
| familiar | Convocar Familiar (Find Familiar) [Magia] |
| bom fruto | Bom Fruto (Goodberry) [Magia] |
| raio lunar | Raio Lunar (Moonbeam) [Magia] |
| relâmpago | Relâmpago (Lightning Bolt) [Magia] |
| velocidade | Deslocamento: dividir, entre ataques e várias velocidades (Movement) [Regra] |
| celeridade | Celeridade (Haste) [Magia] |
| haste | Celeridade (Haste) [Magia] |
| toque chocante | Toque Chocante (Shocking Grasp) [Magia] |
| onda trovejante | Onda Trovejante (Thunderwave) [Magia] |
| mãos flamejantes | Mãos Flamejantes (Burning Hands) [Magia] |
| absorver elementos | Absorver Elementos (Absorb Elements) [Magia] |
| lâmina trovejante | Lâmina Trovejante (Booming Blade) [Magia] |
| booming blade | Lâmina Trovejante (Booming Blade) [Magia] |
| toque vampírico | Toque Vampírico (Vampiric Touch) [Magia] |
| vampiric touch | Toque Vampírico (Vampiric Touch) [Magia] |
| falar com os mortos | Falar com os Mortos (Speak with Dead) [Magia] |
| falar com animais | Falar com Animais (Speak with Animals) [Magia] |
| animar mortos | Animar Mortos (Animate Dead) [Magia] |
| luz do dia | Luz do Dia (Daylight) [Magia] |
| ver o invisível | Ver o Invisível (See Invisibility) [Magia] |
| silêncio | Silêncio (Silence) [Magia] |
| teletransporte | Teleport (1/2) [Magia] |
| desejo | Wish [Magia] |
