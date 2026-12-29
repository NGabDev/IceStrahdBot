# Backlog

Prioridade: 1 é o que mais ajuda na próxima sessão. Todo item tem evidência e critério de aceite.

| # | Item | Quem sofre e por quê (evidência) | Pronto quando | Situação |
|---|---|---|---|---|
| 1 | `/ficha` vira uma tela | Jogador iniciante precisa decorar 12 comandos e até 9 campos (`/ataque` em `bot.py`) | Atacar, testar, resistir e usar magia em até 3 toques, sem digitar; igual ao comando antigo; funciona no PC e no Vercel | No ar |
| 2 | Botão de jogador aceito na nuvem | `Mesa._painel` recusa quem não é Mestre | Jogador usa os dele; os do Mestre continuam fechados | No ar |
| 3 | `/combate` com a mesma ideia | O painel velho para de funcionar no PC quando o bot reinicia, e monstro só entra digitando | Painel de ontem funciona; grupos prontos entram com um toque | No ar |
| 4a | Mesa, só a tela: não perder dano pendente (A3), ataques visíveis no notebook (A7), cura sem mirar inimigo (M4), celular (M8), pequenos (B2 a B4) | Medido em `avaliacao_mesa.md` | O de cada linha da avaliação | No ar |
| 4b | Mesa, com o motor: guardar PV entre lutas (A1), teste do monstro (A2), área e sopro (A4, A5), concentração (A6), iniciativa digitada (M3), descanso (M6), duração (M1) | Encerrar apaga PV sem volta; área custa 21 cliques | O de cada linha da avaliação | No ar |
| 5 | Guia Owlbear, Discord e Mesa | O Mestre usa três ferramentas na mesma sessão | Uma página, sem passo em dobro | Pronto: `docs/OWLBEAR.md` |
| 6 | Extensão do Owlbear: ordem e vez | A ordem some no chat do Discord durante a luta | Jogador vê a vez no Owlbear; nada do Mestre sai; só `/owlbear/` abre dentro do Owlbear | No ar; falta testar numa sala de verdade |
| 7 | Tela web dos jogadores | Pedido para o futuro | Só a proposta desenhada, sem código | Proposta pronta, fora do repositório; espera a decisão do Mestre |
| 8 | Chamar quem joga e avisar o próximo | O bot escreve de quem é a vez, mas ninguém recebe aviso (`allowed_mentions` em `none()`); o Avrae menciona | Só o jogador da vez e o seguinte são mencionados; monstro nunca denuncia o nome verdadeiro | No ar |
| 9 | "Minha vez" e "Terminei" | Novato congela sem saber o que pode fazer; com sete, o Mestre passa a vez à mão o tempo todo | Cartão com andar, ação, ação bônus e reação da própria ficha; só quem está na vez (ou o Mestre) termina o turno | No ar |
| 10 | Aviso de combate perigoso | Primeira vez do Mestre nesta aventura, sete personagens de nível baixo | Conta das Regras Básicas de 2014, já com sete; avisa e não proíbe | No ar |
| 11 | Pausa sem dizer quem pediu | Sinal escrito passa despercebido no jogo online | A mesa vê o aviso; nem o histórico guarda o nome | No ar |
| 12 | Turno rápido dos monstros | Muitos inimigos deixam a luta lenta | Dano médio e sorteio entre alvos marcados, opcionais | No ar |
| 13 | Habilidades em português na ficha, com usos | É a maior falta apontada na pesquisa do jogador: Fúria e Forma Selvagem não têm lugar. A ficha já traz os usos (`classResources`); a base já explica quase todos os de classe | Lista de habilidades com usos restantes e a página em português; sem página, só o nome, sem inventar | No ar |
| 14 | Avisar conjurador sem magia | Visto numa ficha de verdade: a classe devia conhecer 2 magias e não tem nenhuma. A conferência não olha magias, e um personagem que conjura pode ficar sem nenhuma escolhida sem ninguém saber | A conferência pede para confirmar; classe que ainda não conjura no nível não gera aviso | No ar |
| 15 | Velocidade: busca, lista inicial do `/regra` pronta, servidor mais leve, arquivos guardados no navegador | `medidas_velocidade.md`: a primeira lista do `/regra` leva 164 ms de código e o bot leva 1,7 s para acordar | Zero diferença nos resultados da busca; tempo medido antes e depois | No ar |
| 16 | Jogadas recentes, somar o dado depois, conta aberta, crítico com cor | Ideias 1, 4, 6 e 7 de `pesquisa_jogador.md` | O de cada ideia | Pronto; jogadas recentes ficou de fora (ver rodada 12) |
| 17 | 0 PV, descanso com prévia, subida de nível | Ideias 8 a 10 da mesma pesquisa | O de cada ideia | No ar |
| 18 | Mandar PV e condições para o Ice5e | Depois da luta, cada jogador redigitava tudo na ficha. O Ice5e abriu o link de escrita em 29/12, a nosso pedido | A ficha recebe a sugestão, e o jogador aceita; o endereço nunca aparece | No ar; falta um envio de verdade, com o link ligado pelo dono |
| 19 | Sobras do QA | Contar reenviado depois de 30 s anuncia de novo | O de cada uma | A fazer |
| 20 | Sobras da avaliação da Mesa | Anunciar o descanso à mesa; o rodapé em 390 pontos já aparece inteiro (foto de 29/12, 10h47) | O de cada uma | Pronto |
| 21 | Sobras do link de escrita | Cartão ignorado por engano não pode ser repetido; o teste de concentração pela Mesa fala antes de gravar | Botão "mandar de novo"; nada aparece sem estar gravado | A fazer |

## Dúvidas para o Mestre (já resolvidas do jeito mais simples)

| Dúvida | O que vai ser feito | Para trocar |
|---|---|---|
| Quem recebe notificação na vez | Só quem joga agora; o próximo aparece pelo nome | Mencionar os dois |
| Monstro na ordem mostrada no Owlbear | A mesma lista e os mesmos nomes que o Discord já mostra | Criar um "oculto" por monstro |
| Quem caiu, na ordem do Owlbear | Continua na lista, sem marca: dizer que caiu já conta o PV | Mostrar a marca |
