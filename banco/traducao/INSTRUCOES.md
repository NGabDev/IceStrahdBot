# Tradução do SRD 5.1 (2014) para o IceStrahdBot

Público: jogadores brasileiros de D&D 5e (2014), lendo no Discord no meio da sessão. O SRD é CC-BY-4.0: aqui se **traduz fielmente**, sem resumir e sem cortar exceção.

## Limites
- Não abra: `../strahd/`, `../fichas/`, `../owlbear/`, `../CONTEXTO.md`, `fichas/`, `.env`, Notion. Não mexa em `bot.py`, `icebot/`, `dados/`, `testes/`, `banco/pacotes/`, git, nem no bot ligado. Não crie outros agentes.
- Escreva só `banco/traducao/prontos/<lote>.json`. Scripts temporários: prefixo com o nome do lote, no diretório temporário do sistema; apague só os seus.
- Nada de regra de 2024. Nada da campanha (Strahd, Baróvia, vampiros). Se o original citar vampiro, diga "certos mortos-vivos".

## Entrada e saída
Entrada: `banco/traducao/lotes/<lote>.json`, lista de `{id, nome, tipo, texto, pdf}`. Saída: lista JSON UTF-8 com **todos** os ids, cada um de um destes jeitos:
- `{"id": 12, "nome": "Banimento (Banishment)", "tipo": "Magia", "texto": "...", "chaves": ["banir", "banishment"]}`
- `{"id": 40, "coberto_por": "Caído (Prone)"}` — só se uma página já existente em português (campo `nome` em `banco/pacotes/*.json` ou `dados/regras_notion.json`) disser **tudo** o que esta diz. Leia as duas antes de decidir. Na dúvida, traduza. Não vale para magias.

## Como traduzir
- **Tudo em português**, inclusive cabeçalho da magia, materiais, classes e unidades. O inglês fica só no nome, entre parênteses. Nome de magia citada no texto: em português e itálico.
- Mantenha todos os números. Pés com metros: "60 pés (18 m)" (5 pés = 1,5 m). Milhas com km (1 milha = 1,6 km), libras com kg (1 lb = 0,45 kg).
- Cabeçalho de magia: `*Abjuração, 4º nível*` / `**Tempo:** 1 ação · **Alcance:** 60 pés (18 m)` / `**Componentes:** V, S, M (...)` / `**Duração:** Concentração, até 1 minuto` / `**Classes:** Clérigo, Mago`. Marque "ritual" se o original marcar.
- `tipo`: "Magia", "Regra", "Traço: Anão", "Bardo 3" (classe em português + nível).
- Se o texto já trouxer "Correção oficial (errata)", mantenha e faça o corpo concordar com ela. Magia corrigida pela errata do PHB (entradas "Errata: ..." em `dados/regras_notion.json`): use a regra corrigida e comece com `⚠️ **Correção oficial (errata):** ...`.
- Texto original com tabela `|`: vire lista. Frases quebradas ou truncadas no original: conserte pela página do livro em `../texto/*.txt`, sem copiar trechos longos dele.
- Nomes de magia: use os de `banco/pacotes/06*`, `07*`, `dados/regras_notion.json` ("apelidos") e `icebot/sinonimos.py` (`MAGIAS_PT`, o primeiro da lista); outras traduções vão em `chaves`. Nomes de característica: os de `banco/pacotes/03*` e `04*`.
- Termos: Força, Destreza, Constituição, Inteligência, Sabedoria, Carisma; teste de resistência (saving throw); teste de atributo; CA; CD; PV; ação bônus; reação; truque; espaço de magia; descanso curto/longo; vantagem/desvantagem; caído, agarrado, contido (restrained), amedrontado, enfeitiçado, atordoado, incapacitado, paralisado, petrificado, envenenado, inconsciente, invisível, cego, surdo. Danos: ácido, concussão, corte, perfuração, elétrico, energia (force), fogo, frio, necrótico, psíquico, radiante, trovejante, veneno. Escolas: Abjuração, Adivinhação, Conjuração, Encantamento, Evocação, Ilusão, Necromancia, Transmutação. Classes: Bárbaro, Bardo, Bruxo (Warlock), Clérigo, Druida, Feiticeiro (Sorcerer), Guerreiro, Ladino, Mago (Wizard), Monge, Paladino, Patrulheiro (Ranger). Raças: Anão, Elfo, Pequenino (Halfling), Humano, Draconato, Gnomo, Meio-Elfo, Meio-Orc, Tiefling.

## Checagem
`.venv/Scripts/python banco/traducao/conferir.py <lote>` precisa dar OK. Ela compara os números com o original; não acrescente número só para passar. Se o número do original estiver errado (OCR, SRD divergente do livro ou da errata), relate.
