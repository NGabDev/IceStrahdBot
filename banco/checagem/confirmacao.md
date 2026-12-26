# Confirmação final

Base: 497 entradas em `dados/regras_banco.json`; os textos são iguais aos dos 7 pacotes. Nenhum pacote foi alterado. Validador: OK nos 7.
Fontes abertas: PH-Errata 3.0 (inteira), SCAG-Errata 2.2, Sage Advice Compendium 2.7 (SAC), PDF em `../texto` e SRD 5.1. Páginas da errata são as impressas; PDF = impressa + 1.

## 1. Correções dos conferentes
Os registros não usam os rótulos grave e médio; foram conferidas todas as que mudam regra, número ou exceção. **Todas certas e presentes no JSON atual.**

| Pacote | Entradas | Prova |
|---|---|---|
| 01 e 02 | Descanso curto, Alcance (toque e pessoal), Multiclasse (druida), Foco e bolsa | PDF 187, 203, 256, 165, 152 + errata p. 186 |
| 03 | Trapaceiro Arcano, Ação Ardilosa | Errata p. 98 e 177 |
| 03 | Ataque Descuidado, Estilo de Luta do Paladino, Destruição Divina, Ataque Furtivo, Ladrão, Assassino, Esquiva Sobrenatural | SAC 2.7 |
| 04 | Conjuração Menor, Magia de Pacto, Livro de Segredos Antigos, Forma Selvagem (ND 1) | Errata p. 116, 107, 110; PDF 111, 67 |
| 05 | Explorador de Masmorras, Mestre em Armadura Pesada, Mestre em Armas, Adepto Marcial, Conjurador de Guerra, Luz, Estilo de vida | Errata p. 166, 167, 170, 168; PDF 171, 154, 160, 188 |
| 06 | Servo Invisível, Lâmina Trovejante, Lâmina da Chama Verde, Convocar Familiar | Errata p. 284 e 240; SCAG 2.2 p. 142; PDF 241 |
| 07 | Detectar Pensamentos, Forma Gasosa, Falar com os Mortos, Mesclar-se às Rochas, Augúrio, Toque Vampírico | PDF 234, 245, 278, 260, 217, 286 |

## 2. Amostra de 50 (seed 26122026)
Conferida antes de ler os registros. **Graves: 0. Médios: 0. Leves: 3 (6%).**

| Entrada | Problema | Texto certo |
|---|---|---|
| Leque Cromático | "Cada criatura afetada fica cega até o fim do seu próximo turno": parece o turno da criatura; a errata diz "your next turn" | "até o fim do **próximo turno de quem conjurou** (você)" |
| Lasca Mental | Mesma ambiguidade em "antes do fim do seu próximo turno" | "antes do fim do **próximo turno de quem conjurou** (você)" |
| Levitação | 500 libras = 250 kg; Disco Flutuante diz 225 kg para o mesmo peso | "500 libras (cerca de 225 kg)" |

Fora da amostra: Criar Comida e Água usa 45 libras = 22,5 kg; o certo é cerca de 20 kg.

Limite: amostra de 50 em 497. Zero erros graves na amostra não prova zero no banco.

## 3. Errata que falta
Os 7 pacotes foram comparados com a errata inteira. Faltam 4 itens:

| Entrada | Errata | Peso | Texto a incluir |
|---|---|---|---|
| Visão no escuro (Darkvision), regra geral | p. 183 | médio | "Dentro do alcance, você enxerga na **penumbra como se fosse luz plena** e na escuridão como se fosse penumbra." Fonte: PHB 2014 + errata |
| Prender a respiração e sufocar | p. 183 | médio | A regra das rodadas vale também para quem está **engasgado ou sendo sufocado** (choking) |
| Truques; Multiclasse: magias e espaços | p. 164 | médio | "Truque que fica mais forte em níveis altos usa o **nível total do personagem**, não o de uma classe." Os truques de dano já dizem isso um a um |
| Vantagem e desvantagem | p. 173 | leve | "repetir **ou substituir** o d20": vale só para um dos dados |

Sem entrada no banco (não é falta): tendência, monge, clérigo, bardo, feiticeiro, guerreiro, magias de 4º nível ou mais e estatísticas de animais. Os itens de combate (Preparar, Agarrar, Empurrar, ataque desarmado) estão em `dados/regras_notion.json`.

## 4. Vereditos das dúvidas
| Dúvida | Veredito |
|---|---|
| Sufocar: "or is choking" | Está na errata oficial. Incluir |
| Magia de ação bônus + magia de reação no mesmo turno | Manter. O SAC diz que, no turno da magia de ação bônus, só cabe outra magia se for truque de 1 ação |
| Destruição Divina depois do acerto | Manter: PDF 86 ("when you hit"). O SAC não trata do crítico |
| Assassino de Colossos em alvo com PV cheios | Manter a leitura literal do PDF 94. O SAC não trata do caso |
| PV mínimo de 1 ao subir de nível | Já está em "Subir de nível". Opcional repetir nas visões gerais |
| Invocações no 4º nível de Bruxo | 2. O PDF 107 vale sobre o SRD local |
| Patrono e dádiva combinam livremente | Manter |
| Nome "raio de bruxa" | Manter, com o inglês ao lado; não há tradução oficial nas fontes locais |
| Profissão: vida pobre ou modesta | Contradição real do livro (PDF 160 e 188). O texto atual está certo |
| Trabalho braçal: 1 pp ou 2 pp | Contradição real (PDF 144 e tabela do PDF 160). Manter cada um com a sua página |
| Lâminas S, M | Confirmado na SCAG-Errata 2.2 |
| Absorver Elementos, Mistura Cáustica, Lasca Mental, Atração Relampejante, Explosão de Espadas | Números conferem em fontes não oficiais independentes e, nas duas últimas, em parte na SCAG-Errata 2.2. Manter |
| Artífice e Feiticeiro nas magias de suplemento | Sustentado só por fontes não oficiais. Manter |
| Luz do Dia não diz ser luz solar; Padrão Hipnótico sem novo teste; Línguas só fala | Manter: leitura literal do texto |
| Chaves iguais entre condição e magia | Não é erro de regra. Manter |
| `regras_notion.json` incompleto | Confirmado. Faltam: martelo leve do Anão, Trapaceiro Arcano, Conjuração Menor, Magia de Pacto, Livro de Segredos Antigos, Explorador de Masmorras, Mestre em Armadura Pesada, Mestre em Armas, Adepto Marcial, Convocar Montaria, Convocar Relâmpagos, Glifo, Nevasca, Lentidão e Servo Invisível, além dos 4 itens da seção 3 |
