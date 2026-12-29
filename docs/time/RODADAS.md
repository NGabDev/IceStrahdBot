# Rodadas do time

**Regra do dono (29/12):** sem pressa. Os 15 minutos são o ritmo de conferir, não o prazo de entregar: uma rodada pode ser só analisar uma informação. Horário: até as 12h; das 11h em diante, só teste, correção e relatório. O foco é a experiência do jogador.

## Rodada 1 · 29/12/2026, 01:47
- Li o projeto, criei o ramo `time-autonomo` a partir de `teste-vercel` (no ar: `ce3a66c`, é para ele que se volta).
- Pesquisas abertas: RPG e Strahd, Owlbear e Discord, e uma avaliação da Mesa por quem não conhece o projeto.
- Montei o backlog e o desenho da `/ficha`.
- Bateria inicial: 1156 de 1156. Entraram mais duas pesquisas: experiência do jogador e velocidade. O Dev começou a `/ficha`.

## Rodada 2 · 01:54
- Pesquisa de RPG entregue (35 fontes). Entraram os itens 8 a 12 no backlog. As fontes com spoiler ficaram fora do repositório.
- Não funcionou: nenhum vídeo com transcrição sobre o assunto, e a documentação do Owlbear recusou leitura automática. A pesquisa técnica cuida do segundo ponto.

## Rodada 3 · 01:55
- Só análise: como o jogador fica sabendo que é a vez dele. Desenho pronto (`DESENHO_VEZ.md`).
- Descoberta: as fichas trazem os traços e os usos de cada habilidade, e a base tem a página em português de quase todas as de classe. Viraram os itens 13 e 14.
- Esperando: Dev (`/ficha`), pesquisa técnica, experiência do jogador, velocidade e avaliação da Mesa.

## Rodada 4 · 01:57
- Pesquisa técnica entregue. A extensão do Owlbear é possível, só de leitura, e a tela nova do Discord cabe na biblioteca instalada (2.7.1).
- Achou um defeito que ainda ia acontecer: com o bot dormindo, a tela nova chegaria sem a marca que o Discord exige. O Dev foi avisado, com teste pedido.
- Conta importante: uma aba do Owlbear esquecida o mês todo gastaria 180 CU-horas do banco, e o plano grátis dá 100. A página tem de parar sozinha.
- Não confirmado: a documentação do Owlbear recusou leitura automática. O teste na sala de verdade depende da conta do Mestre.

## Rodada 5 · 02:00
- Avaliação da Mesa entregue: 23 achados, 7 altos. O mais grave é perda de informação: encerrar o combate apaga PV e condições sem aviso nem Desfazer.
- Dividi em duas partes para dois Devs não mexerem no mesmo arquivo: primeiro só a tela (cópia separada, ramo `mesa-tela`), depois o motor.
- Pesquisa do jogador entregue (cerca de 45 fontes). Achou um erro de regra no meu desenho: Bênção e Orientação estavam no mesmo botão. Conferi na base e corrigi antes de virar código.
- Limites: o Reddit recusou leitura, os vídeos do YouTube só deram título e descrição, e a RPGpédia veio quase vazia.
- Medidas de velocidade quase prontas: acordado, o código de cada comando leva menos de 1 ms; o que se sente é o bot acordando.

## Rodada 6 · 02:09
- Item 14 pronto, com teste antes: a conferência avisa quando a classe já conjura e não há nenhuma magia na ficha. Conferido, só lendo, nas sete fichas: aviso em uma, a que tinha o problema. Bateria: 1109 de 1109. Está no ramo `motor`, ainda não publicado.
- `/ficha`: código e testes em andamento. Mesa: o dano pendente (A3) já está resolvido no ramo `mesa-tela`.

## Rodada 7 · 02:19
- `/ficha` entregue pelo Dev em cinco commits: bateria completa com 1242 de 1242, e 900 jogadas iguais às dos comandos antigos. Publicação só depois do QA.
- Revisão do Gerente: o código não guarda nada na memória e as telas couberam em 393 pontos de largura (imitação do Discord). Um defeito confirmado na leitura: "Todos (descanso)" grava uma vez por nível de magia e pode parar no meio.
- Em andamento: QA tentando quebrar; avaliador sem contexto jogando como iniciante; Infra com as cinco mudanças de velocidade; Dev da Mesa nos itens só de tela.

## Rodada 8 · 02:24
- **QA não aprovou a `/ficha`:** 5 achados graves, 6 médios e 7 leves. Os piores: nenhuma magia abre numa ficha com magias e sem atributo de conjuração (acontece em uma das sete); toque duplo em duas cópias do bot marca duas vezes o teste contra a morte; falha do banco mostra um gasto que não houve. Resistiram: 3.444 jogadas iguais às antigas, 4.962 telas dentro dos limites do Discord, cerca de 45 mil toques ao acaso e as tentativas de mexer no personagem de outro.
- **Avaliador iniciante, sem contexto:** clareza 8, rapidez 8,5, beleza 8, segurança contra engano 6. Ataque com vantagem e Furtivo em 5 toques; teste contra a morte em 1. Achado principal: magia usada num espaço maior rola o dano do nível de origem, e Mísseis Mágicos rola um dardo só.
- Os dois relatórios viraram uma lista única de 19 itens para o Dev. Publicação espera por ela.
- **Item 4b, A1 e M6 prontos** (ramo `vida`, já junto): encerrar o combate guarda PV e condições e pode ser desfeito; dá para curar fora da luta; descanso longo do grupo na Visão geral. Testado clicando no navegador, com mesa inventada, em 1366 e 390 pontos. Bateria: 1262 de 1262.
- **Problema do PC, resolvido:** os testes simultâneos esgotaram as 16 mil portas do Windows, e tudo travava. `testes/portas.py` solta as portas na hora (de 101 presas para 3 em cem voltas).

## Rodada 9 · 02:35, interrompida pelo limite de uso
- **Pronto no ramo `vida`** (já com `mesa-tela` dentro; bateria 1245 de 1245): o monstro rola o teste de resistência (A2), dano em área com um Desfazer (A4), sopro e olhar com botão (A5), revisão da tela de combate (A3, A7, M4, M7, M8, M9, M11, B2, B3, B4) e a área Monstros numa mesa sem monstros guardados. Clicado no navegador com mesa inventada: `luta.mjs area pendente` e `entre_lutas.mjs`. Os outros roteiros não foram repetidos depois da junção.
- **`motor`:** cinco commits de velocidade e o aviso de magias. Falta medir antes e depois, e o Gerente revisar.
- **`/ficha`:** o Dev parou no meio dos 19 consertos. Conferir o último commit e continuar a lista. **Não publicar antes disso.**
- **Nada foi publicado.** No ar continua ce3a66c.
- **Retomar assim:** 1) terminar os 19 consertos e o QA conferir de novo; 2) juntar `vida` e `motor` em `time-autonomo`; 3) `rodar.py --tudo`; 4) cópia do banco, publicar e registrar os comandos; 5) seguir o BACKLOG (A6, M3, M1, habilidades, `/combate`).

## Rodada 10 · até 06:15
- Junto num ramo só (`time-autonomo`): `/ficha`, Mesa, motor e velocidade, Owlbear, `/combate` com botões, aviso da vez com **Meu turno** e **Terminei**, **Habilidades** com usos e descanso, somar depois o dado esquecido, crítico dourado.
- **QA, segunda passagem:** 18 de 19 achados antigos fechados e 11 novos. Todos os 11 consertados, com teste que falhava antes (`testes/test_qa2.py`): a sugestão oferecia magia que não cabe num turno; magia de ataque não avisava a troca de concentração; dano que mata na hora mandava fazer teste de morte; voltar a vez não chamava ninguém.
- Bateria completa: 1731 de 1731. Roteiros de clique no navegador sem erro.

## Rodada 11 · 06:18, primeira publicação
- Cópia do banco guardada fora do repositório antes de publicar. Busca por dado privado nos commits da noite: só exemplos inventados.
- **No ar: 51c01c2** (antes: ce3a66c). Comandos registrados. Conferido no ar: páginas, cabeçalhos, busca e recusa de pedido sem assinatura.
- **Testado no Discord de verdade**, no canal de teste, só abrindo telas: `/ficha`, escolher personagem, Meu turno, Me dê uma ideia, Habilidades e Voltar. Nenhum dado foi rolado nem gasto.
- O uso real mostrou o que a imitação não mostrava: "Fighting Style" e "Spellcasting" em inglês, como se não houvesse página. Havia, com a classe no nome. Corrigido.

## Rodada 12 · 06:28
- Quem joga ganhou: tela de 0 PV sem nada competindo com o teste; "O +5 do ataque é +3 de Destreza e +2 de proficiência", só para quem rolou; festa ao subir de nível, contada à mesa só se a pessoa quiser; **Ajuda**; e **Pausa** sem dizer quem pediu (item 11).
- Dúvida resolvida do jeito mais simples: "jogadas recentes" ficou de fora. **Repetir** já cobre a última, e a arma está a dois toques; guardar três exigiria mais uma ida ao banco a cada tela.
- Em andamento, em cópias separadas: QA, terceira passagem; Dev da Mesa nos itens 10 e 12; Designer no item 7.

## Rodada 13 · 06:28 às 10:05, com parada
- O limite de uso parou tudo das 06:31 às 09:50.
- **QA, terceira passagem:** 8 de 11 achados antigos fechados, 3 pela metade, e erros novos de regra. Consertados com teste antes: PV temporários caem primeiro, um teste contra a morte por rodada, descanso com a frase certa, Bênção que não rola ao ser conjurada.
- **Avaliador sem contexto do projeto:** jogador, clareza 8, rapidez 9, beleza 7, segurança 5. Mesa no notebook, 8, 8, 9 e 6; no celular, 5, 5, 8 e 6.

## Rodada 14 · 10:05
- **O Ice5e abriu o link de escrita.** A Mesa sugere PV, PV temporários, condições e exaustão, e o jogador aceita na ficha dele. Testado só com um Ice5e de mentira: ligar o link é decisão do dono da ficha.
- **QA, quarta passagem.** Consertados: temporários que voltavam no dano em área, `/ataque` recusado que trocava a concentração, teste contra a morte de quem já tem três falhas, e o botão da pausa, que levava a última jogada. O resto virou o item 19.
- **Limite da pausa:** o registro de toques do banco guarda por um dia quem tocou, para barrar o toque duplo. Só quem abre o banco vê.
- **Itens 10 e 12** juntos: aviso de combate perigoso e turno rápido.
- **Mesa, achados do avaliador:** depois da luta a tela mostra os PV de agora; montar combate fica a um toque; no celular, quem entra vem antes da ficha; grupos prontos na tela de montar.
- Bateria completa: 1856 de 1856. Roteiros de clique sem erro. Caos: sementes 51 e 52 da `/ficha` e 5 da nuvem, tudo certo.

## Rodada 15 · 10:18
- Cópia do banco guardada fora do repositório. **No ar: 118d852** (antes: 51c01c2). Conferido no ar: páginas, busca (0,41 a 0,46 s) e recusa de pedido sem assinatura.
- **Testado no Discord de verdade**, no canal de teste, só abrindo telas: `/ficha`, Pausa (sem avisar), Ficha, Link do Ice5e com o link de escrita, e `/combate` no combate que já estava aberto. Nada foi rolado nem mudado.
- O uso real mostrou uma habilidade de subclasse com o nome em inglês. A base explica essas habilidades dentro da página da subclasse; o bot agora procura lá.
- Sobras do QA consertadas: sair da exaustão 4 não devolve PV, e quem não tem ficha também acha a Pausa.

## Rodada 16 (29/12, 10h30): o que o QA achou no link de escrita

- **Só vai o que a Mesa mudou desde o último envio.** Antes, um PV já mandado podia ir de novo por cima da poção que o jogador bebeu no Ice5e, e quem ficava fora da luta nova recebia pedido para tirar condição que ainda valia.
- **Primeiro grava, depois fala.** O cartão do Ice5e e a mensagem do canal só saem com a mudança guardada. Antes, se o banco caísse, a tela dizia "nada mudou" com o cartão já enviado.
- **Dano:** quem estava estável volta a testar do zero (PDF 198 e 199); quem se curou não cai com as marcas velhas; petrificado sofre metade também na área e no turno rápido.
- O link de escrita de uma ficha não entra em outra.
- Quem ignora um cartão não recebe o mesmo valor de novo: o bot não sabe se a pessoa ignorou ou aceitou e depois mudou. Um valor novo vai normalmente.

## Rodada 17 (29/12, 10h45): segunda conferência do QA e teste de verdade no Ice5e

- O QA achou que a exaustão tirada podia voltar no envio seguinte. Agora o bot guarda o que era do próprio jogador, e só isso serve de base. De 400 sequências sorteadas, sobraram 4 com um cartão que não muda nada ("23 → 23").
- O espaço de magia é gravado antes de a mesa ver a magia. Quem está fora da luta e atualiza a ficha passa a valer pela ficha nova.
- **Teste de verdade, com um personagem de teste e autorização do Mestre:** PV, caído e exaustão foram como cartão, foram aceitos, a ficha foi atualizada, e o segundo envio desfez tudo. O link foi desligado no fim. Saiu deste PC, e não do Vercel.
- No Ice5e, a aba dos links agora se chama **Ferramentas**, e não Avançado: todos os passo a passo foram trocados.
- O descanso longo avisa a mesa, quando há um canal escolhido.

- Às 11h07: o teste de concentração rolado pela Mesa também grava antes de aparecer.
- Às 11h20, última conferência do QA: 1.000 sequências sorteadas do envio, sem repetir cartão nem tirar condição que valia. Dois consertos dali: Desfazer não traz de volta a ficha antiga de quem saiu e atualizou, e um ataque recusado no PC não troca mais a concentração.

**Ficou para depois:** repetir de propósito um cartão que o jogador ignorou. Se o jogador marca sozinho a mesma exaustão que a Mesa já mandou, o bot acha que é a da Mesa (raro).

## Rodada 19 (29/12, à tarde): visual novo da Mesa, escolhido pelo Mestre

A Mesa virou uma cena: a ordem é uma estrada no alto, os personagens ficam à esquerda e os monstros à direita, e a mesa escura embaixo tem quem age, o alvo e o turno. Num grupo de até quatro, dá para clicar em um deles direto na cena. Nenhuma função saiu. **Luz baixa** agora vira noite.
