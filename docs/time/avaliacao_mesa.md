# Avaliação da Mesa do Mestre

Feita em 29/12/2026, com a mesa inventada do servidor local, por alguém que nunca tinha usado a tela. Foram 7 personagens de 5º nível e 5 monstros (3 lobos em grupo, 1 esqueleto e 1 espectro disfarçado de "Vulto"). Cada passo foi clicado de verdade num Chrome sem janela, e cada "não existe" foi conferido em `web/src/mesa/` e `icebot/painel.py`.

**Como contei:** abrir uma lista e escolher vale 2 cliques. "Rolar a tela" é quando o botão estava fora da vista. Uma letra digitada é 1 tecla.

**O que não testei:** o envio ao Discord (o servidor local não tem), dedo em aparelho de verdade e as fichas reais.

## Resumo

O básico está rápido: montar tudo e começar custa 5 cliques, um ataque custa 3 e a regra sai só pelo teclado. O tempo se perde em quatro lugares: **teste de resistência de monstro, dano em área, vida que se apaga ao encerrar e controle de duração e concentração**.

## Cliques medidos (1366x768)

| Tarefa | Cliques | Teclas | Observação |
|---|---|---|---|
| Montar 7 jogadores e 5 monstros, rolar e começar | 5 | 37 | "Rolar iniciativa" fica fora da vista |
| Monstro ataca jogador e aplica | 3 | 0 | bom |
| Jogador ataca monstro com resistência | 3 | 0 | a metade entra sozinha |
| 3 lobos atacam o mesmo alvo | 10 | 0 | 3 por lobo |
| Rodada 1 inteira, um ataque por criatura (10 turnos) | 34 | 0 | 5 ataques erraram |
| Rodada 2 inteira (8 turnos) | 26 | 0 | 2 ataques erraram |
| Truque com teste, 1 alvo | 4 | 0 | sem contar o teste do monstro |
| Bola de Fogo em 4 alvos | 10 | 0 | sem contar os 4 testes |
| Sopro de dragão em 4 jogadores | 21 | 13 | a metade é conta de cabeça |
| Magia com condição em 2 alvos | 13 | 0 | rolou a tela 4 vezes |
| Ver o bônus de Destreza de um monstro | 3 | 0 | e mais 2 para voltar; apaga o dano pendente |
| Salvaguarda de um jogador pela tela | 4 | 0 | |
| Pôr uma condição | 3 | 0 | com o alvo já escolhido |
| Teste contra a morte | 1 | 0 | bom, marca sozinho |
| Curar quem caiu, digitando | 3 | 1 | zera as marcas da morte sozinho |
| Curar por magia | 4 | 0 | |
| Passivas e CD de todos | 1 | 0 | 1 para ir, 1 para voltar; 5 das 7 linhas cabem na tela |
| Achar uma regra ("agarrar") | 0 | 9 | `/`, a palavra e Enter |
| Preparar um grupo de monstros | 4 | 27 | |
| Anotar no meio da luta | 3 | o texto | com a sessão já criada; na primeira vez, 4 |

## Achados

### Prioridade alta

| # | Problema | Como ver | Medido | Sugestão pequena | Pronto quando |
|---|---|---|---|---|---|
| A1 | **Encerrar apaga a vida de todos, sem aviso nem volta.** Quem saiu ferido começa a luta seguinte com os PV da ficha. Numa sessão com várias lutas, os PV vão para o papel. Os espaços de magia já ficam guardados; os PV e as condições, não | Dê dano em alguém, clique em Encerrar e em "Acabou mesmo?", depois em Montar combate | 0/55 virou 55/55; "Desfazer" some | Guardar os PV entre lutas, como `gastos` em `icebot/combate.py`. A ficha nova volta a mandar | Personagem com 20/55 continua 20/55 depois de encerrar e montar outra luta, e na Visão geral; atualizar a ficha volta ao valor dela |
| A2 | **Monstro não rola teste de resistência.** A tela diz "Quem testa é 3 lobos (1º)" e só oferece Falhou ou Passou. O bônus está no texto da aba Ficha | Role Bola de Fogo e mire nos lobos | 3 cliques para achar o bônus, mais o d20 e a soma, por monstro | Botão "Rolar o teste (+2)" no quadro, com o bônus lido do texto, usando "Testes de resistência" quando houver. Destacar Falhou ou Passou | Com um alvo monstro, 1 clique mostra d20, bônus, total e resultado contra a CD; um dragão jovem usa CON +9, e não +5 |
| A3 | **Abrir a ficha do alvo joga fora o dano que faltava aplicar.** É justo o que o Mestre faz para achar o bônus do A2 | Role Bola de Fogo, mire nos lobos, clique em "Abrir ficha e agir" e volte para quem conjurou | O quadro some, e a aba volta para Ataques. É preciso rolar de novo | Não limpar `golpes` em `agirCom` (`App.jsx`); limpar só na troca de turno ou em Dispensar. Pôr também "Ver ficha" do alvo sem trocar quem age | Depois de abrir a ficha do alvo e voltar, o mesmo dano ainda pode ser aplicado |
| A4 | **Dano em área é um alvo por vez** | Role Bola de Fogo e aplique em 3 lobos e no Vulto | 10 cliques, sem os testes | Botão "Vários alvos": lista com caixinhas (cada lobo separado), Falhou ou Passou em cada um e um só Aplicar | 4 alvos em até 7 cliques, com a resistência certa em cada um; um Desfazer volta todos |
| A5 | **Ação de monstro que pede teste não tem botão.** Sopro, olhar e teia só aparecem como texto na aba Ficha. O dano é digitado de novo em cada alvo; escrever "16d6" no alvo rolaria dados diferentes para cada um | Ponha um dragão vermelho jovem. A aba Ataques mostra Mordida e Garra, sem o Sopro | 21 cliques e 13 teclas em 4 jogadores | Ler do texto "teste de resistência de X CD N" com os dados, e mandar para o mesmo quadro das magias, com Falhou e Passou | O Sopro de Fogo aparece na aba Ataques com 16d6 e CD 17; rola uma vez e vale para todos os alvos |
| A6 | **Concentração não é acompanhada.** A palavra aparece na magia e some depois. Ninguém lembra do teste quando quem conjurou sofre dano | Role Bênção com o clérigo e olhe a faixa. Depois dê dano nele | Nada na tela | Ao conjurar, marcar "concentra: Bênção". Ao sofrer dano, avisar a CD: 10 ou metade do dano, o que for maior. Com 0 PV, tirar a marca | Clérigo com Bênção que sofre 30 de dano mostra "Constituição CD 15"; com 0 PV a marca some; outra magia de concentração troca a marca |
| A7 | **Os ataques ficam cortados no notebook.** O nome grande, as 7 abas em duas linhas e os seletores empurram os botões para baixo | Abra um turno de jogador em 1366x768 e em 1024x768 | Área visível acaba em 656 px. O botão vai de 634 a 716. Com 650 px de altura (navegador com barras), ela acaba em 538. No tablet o botão começa em 799 | Na luta, mostrar só Ataques, Magias, Testes e Ficha; o resto já mora na área Fichas. Em tela baixa, encolher o retrato e pôr os ataques antes de "Somar no d20" | Em 1366x650 e 1024x768, o primeiro ataque aparece inteiro sem rolar, no turno de jogador e de monstro |

### Prioridade média

| # | Problema | Como ver | Medido | Sugestão pequena | Pronto quando |
|---|---|---|---|---|---|
| M1 | **Condição não tem duração.** Nada conta rodadas nem lembra do teste no fim do turno | Ponha "paralisado" num lobo e passe os turnos | A marca fica até alguém lembrar | Campo opcional "por N rodadas" ao pôr a condição; aviso quando acabar, sem tirar sozinho | "paralisado, 10 rodadas" mostra 9 na rodada seguinte e avisa no fim |
| M2 | **Magia que só põe condição não ajuda a pôr.** O quadro mostra a CD e "Dispensar" | Conjure Fogo das Fadas ou Imobilizar Pessoa e mire num monstro | 13 cliques para 2 alvos | No quadro, "Falhou: pôr paralisado", quando a magia cita uma condição | Imobilizar Pessoa põe paralisado com 1 clique por alvo; imune continua recusado |
| M3 | **Não dá para digitar a iniciativa do jogador.** Monstro tem o campo em Mudar; jogador só rola pelo sistema. Quem usa dado de verdade fica de fora | Procure onde pôr "17" num jogador | Não existe: `jogador_editar` só aceita PV e marcas da morte | Clicar no número da iniciativa e editar, para todos | Escrever 17 num jogador reordena a faixa e não muda de quem é a vez |
| M4 | **O alvo do turno passado continua escolhido, até para cura** | A guerreira ataca o Vulto; no turno seguinte, o clérigo rola Curar Ferimentos | O quadro oferece "Curar 11" no inimigo | Em cura, não aproveitar alvo inimigo: perguntar "Em quem?" com os aliados | Depois de atacar um monstro, rolar cura não mostra botão que cure o monstro |
| M5 | **Quem está com 0 PV não aparece como inconsciente.** Sem aviso de vantagem nem de crítico de perto. Para paralisado, o aviso ao lado do ataque fala da vantagem, mas não do crítico | Leve um jogador a 0 e mire nele com um monstro | Aviso vazio | Tratar 0 PV de jogador como inconsciente no aviso (`pesa`), e somar "acerto a até 5 pés é crítico" | Alvo com 0 PV mostra vantagem e crítico de perto; ao curar, o aviso some |
| M6 | **Não há descanso.** Depois do longo, os espaços voltam um a um, em cada conjurador | Gaste espaços e procure "descanso" | 1 clique por espaço, até 9 num conjurador de 5º nível | Na Visão geral, "Descanso longo": PV cheios e espaços de volta, com segundo clique. O curto fica para depois | Um descanso longo devolve PV e espaços de todos em 2 cliques e pode ser desfeito |
| M7 | **A aba Ficha contradiz o topo no meio da luta.** Mostra os PV e os espaços do Ice5e | Dê 10 de dano na maga, depois de ela gastar um espaço, e abra Ficha | Topo 22/32; Ficha 32/32 e 3º nível "2 de 2", quando resta 1 | Tirar PV e espaços dessa aba na luta, ou usar os valores da Mesa | Nenhuma aba mostra PV ou espaço diferente do topo e da aba Magias |
| M8 | **No celular, o resultado do ataque nasce fora da vista, e faltam dados e Desfazer** | Em 390x844, mire num alvo na faixa e ataque | A tela pula para o alvo, é preciso subir para atacar, e o quadro nasce em 856, abaixo da tela. `mesa.css` esconde dados, Desfazer e Voltar turno | Depois de rolar, levar a tela ao quadro. Pôr Desfazer num botão pequeno na barra | Rolar o ataque deixa Acertou ou Errou visível sem rolar; existe Desfazer em 390 px |
| M9 | **Anotar obriga a sair da luta.** Ao voltar, a aba volta para Ataques e o que estava digitado se perde | Digite 9 em Dano, vá à Visão geral e volte | 3 cliques; o 9 some | "Anotar" na barra de baixo: uma linha que entra no fim da sessão de hoje | Anotar sem sair da luta em até 2 cliques; o texto aparece na área Sessão |
| M10 | **Reação, recarga e ação lendária ficam na memória** | Ponha um dragão vermelho adulto e abra Ataques | As lendárias só aparecem no texto da Ficha | Uma marca "reação usada" por criatura, que limpa no turno dela. Na aba Ataques, uma linha com as lendárias e as recargas | A marca some quando chega a vez da criatura; o dragão adulto cita as lendárias em Ataques |
| M11 | **A faixa não cabe com mais gente.** Em grupo, a vida de cada um é só uma barrinha, sem número | 7 jogadores e 5 entradas de monstro | Cabem 8 de 12 cartas em 1366, 6 em 1024 e 1 em 390 | Cartas mais estreitas quando passam de 8; jogar os caídos para o fim | Em 1366x768 aparecem 12 cartas sem rolar, com nome legível |

### Prioridade baixa

| # | Problema | Como ver | Medido | Sugestão pequena | Pronto quando |
|---|---|---|---|---|---|
| B1 | Grupo pronto não aparece em "Quem entra na briga" | Guarde um grupo e abra Montar combate | Obriga a ir à área Monstros: 2 cliques e a volta | Lista "Grupos prontos" junto do campo de monstros | O grupo entra sem sair do Combate |
| B2 | "Somar no dano" continua preenchido no ataque seguinte do mesmo turno. Bom para Fúria, errado para Ataque Furtivo | Ponha 3d6 e ataque duas vezes | O campo continua com 3d6 | Limpar depois de um acerto, com uma opção "manter" | Sem "manter", o segundo ataque sai sem o 3d6 |
| B3 | O motivo da metade do dano só aparece no livro | A guerreira causa 8 de corte no Vulto | A barra diz "Vulto sofre 4", sem o porquê | "8, metade por resistência" na barra | A barra cita resistência, imunidade ou vulnerabilidade |
| B4 | Tipo de dano digitado volta para "sem tipo" ao trocar de lobo | Dê 5 de fogo no 1º e depois no 2º | 5 cliques em cada um | Lembrar o último tipo no mesmo turno | O 2º lobo já vem com "fogo" |
| B5 | Não há lugar para a descrição que se lê em voz alta. Existem só as anotações da sessão | Procure onde guardar o texto de uma cena | Não existe | Campo opcional "Para ler" no grupo pronto | O texto aparece só para o Mestre quando o grupo entra |

## O que já funciona e não deve mudar

- Resistência, imunidade e vulnerabilidade certas, com a origem do golpe já em "Magia" para as magias.
- Iniciativa agrupada: "3 lobos" usa um dado e uma carta, com vida separada. Reforço entra no meio da luta já com iniciativa rolada.
- Teste contra a morte num clique, e uma falha marcada sozinha quando quem está a 0 PV sofre dano.
- Espaço de magia gasto ao conjurar, com aviso de que já foi gasto no turno.
- Condição recusada quando o monstro é imune.
- Anotações da sessão gravadas sozinhas, e nenhuma tela que estoura para o lado em 390, 1024 ou 1366.

## As 6 mudanças que mais ajudam na próxima sessão

1. **Guardar os PV entre lutas** (A1). É perda de informação, e acontece em toda sessão com mais de uma luta.
2. **Não perder o dano pendente ao abrir uma ficha** (A3). Mudança pequena.
3. **Rolar o teste de resistência do monstro no quadro** (A2).
4. **Dano em área em vários alvos, valendo também para sopro de monstro** (A4 e A5). Fazer depois do item 3, porque usa o mesmo teste.
5. **Ataques visíveis sem rolar a tela no notebook e no tablet** (A7). Vale em todos os turnos.
6. **Marca de concentração com aviso da CD ao sofrer dano** (A6).
