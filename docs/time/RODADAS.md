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
