# O que os testes ensinaram

Cada item diz o que aconteceu, por quê, e o que impede de voltar. Acrescente os novos no fim da seção certa.

## Busca de regras

- **O comando que não existe parece lentidão.** Quem digitava `/regras` ficava esperando, porque só havia `/regra`. A busca leva uns 15 ms; quase todo o tempo (0,2 a 0,4 s) é a ida e volta ao Discord. *Hoje:* os dois comandos existem, e há teste de tempo da busca.
- **Lista que pergunta ao bot nunca é instantânea.** O Discord leva uns 220 ms só para receber a resposta, mais a ida do pedido, a cada pausa de quem digita; o bot gasta menos de 20 ms. *Hoje:* onde cabem 25 opções, elas são fixas e abrem na hora (`/teste`); no resto, dá para digitar e apertar Enter sem esperar. *Guarda:* `test_lista_do_teste_aparece_na_hora` e `test_ataque_aceita_digitado_sem_escolher_da_lista`.
- **Chave repetida num dicionário apaga a anterior sem avisar.** Três grupos de sinônimos sumiram assim. *Guarda:* `test_nenhum_sinonimo_apaga_outro`.
- **Sinônimo que aponta para página inexistente nunca funciona, e ninguém percebe.** Havia dois. *Guarda:* `test_todo_sinonimo_aponta_para_uma_pagina`.
- **Sinônimo largo demais estraga outra busca.** "Guardar arma" roubou "guardar minha ação", e "dormindo" roubou "matar inimigo dormindo". Use a frase estreita. *Guarda:* todas as perguntas antigas rodam de novo a cada mudança.
- **Em palavra curta, letra trocada engana a comparação por semelhança** ("simte", "qeuda"). *Hoje:* primeiro procuro as mesmas letras em outra ordem. *Guarda:* `test_palavra_curta_com_letras_trocadas`.

## Fichas

- **Só confira o que alguém plantou errado.** Ao pôr erros de propósito nas fichas, oito tipos passavam em silêncio (dado de vida, atributo de conjuração, especialização sem proficiência, moeda negativa e outros). *Guarda:* `test_analise_pega_engano_de_digitacao`.
- **Aviso dispensado no Ice5e some da ficha exportada.** Subclasse e Estilo de Luta podiam faltar sem ninguém saber. *Hoje:* a análise olha a escolha em si, não só o aviso. *Guarda:* `test_subclasse_faltando_no_nivel_certo`.
- **Lista vazia também é engano.** Uma ficha de verdade estava sem nenhuma magia, embora a classe já conjurasse, e nada avisava. *Guarda:* `test_conjurador_sem_magia_nenhuma_e_avisado`.
- **Separe "corrigir" de "confirmar".** Atributo acima de 20 pode vir de item mágico. Alarme falso faz as pessoas ignorarem os avisos.
- **Ajuste manual vence o cálculo.** PV máximo fixado à mão não sobe com o nível; o bot tem de avisar.
- **Cada ficha escolhe se as moedas pesam.** O bot ignorava isso. *Guarda:* `test_peso_das_moedas_segue_a_ficha`.
- **Teste com dados reais pode mexer no que é real.** Com um link cadastrado, os testes longos consultariam o Ice5e e trocariam a ficha de alguém. *Hoje:* todos importam `testes/extras/isolar.py`. *Guarda:* `test_testes_longos_nunca_usam_os_links_de_verdade`.
- **Antes de apagar um teste, veja o que ele protegia.** Ao trocar a vigia de Downloads pelo link, os testes passados para o caminho novo acharam dois defeitos: ficha sem data era anunciada como trocada, e resposta atrasada descrevia uma mudança que não valeu.
- **O link de dados não traz a história do personagem.** A análise diria "história sem preencher" por engano. *Hoje:* ela não cobra a história quando a ficha veio pelo link.
- **Ficha igual também precisa da data nova.** Sem isso, uma resposta atrasada passava por cima da mais recente. *Guarda:* `test_resposta_atrasada_nao_passa_por_cima_da_mais_nova`.
- **O formato do Ice5e pode mudar sem aviso.** Fichas estragadas quebravam comandos. *Hoje:* a ficha nova é ensaiada em tudo antes de valer; se falhar, a anterior continua. *Guarda:* `testes/extras/estrago.py`.
- **Ficha antiga pode chegar depois da nova.** Pelo link, a nova continua valendo. Por `/mestre enviar`, a troca acontece, mas com aviso. *Guarda:* `test_mestre_e_avisado_ao_enviar_ficha_antiga`.

- **O bot rola um ataque por vez, e o jogador pode não saber que tem outros.** A partir do nível 5, o Raio Místico tem mais de um feixe. O Ataque Extra tem o mesmo problema. *Hoje:* a resposta lembra dos dois. *Guarda:* `test_raio_mistico_lembra_dos_outros_feixes` e `test_ataque_lembra_do_ataque_extra`.

## Monstros

- **Número certo sem a condição é informação errada.** "3 de dano se o enxame tiver metade dos PV" virou só "ou 3". Todos os números batiam, e o teste passava. *Hoje:* o dano só é separado do resto no fim da frase. *Guarda:* `test_trechos_traduzidos`.
- **O dado pode estar num campo que ninguém olhou.** "Recarga 5-6" e "3 por dia" vêm fora do texto, e 117 habilidades apareciam sem limite de uso. Antes de converter uma fonte, liste todos os campos dela. *Guarda:* `test_limite_de_uso_aparece`.
- **Contar os números não basta: a ordem também importa.** Numa frase traduzida, a CD pode ir para o lugar da distância sem faltar nenhum número. *Guarda:* `test_numero_de_distancia_nao_troca_de_lugar`.
- **Digite no Discord como o Mestre digita.** `vampiro` + Enter abria a Cria de Vampiro (ND 5), e todos os testes passavam, porque só usavam o nome completo. *Guarda:* `test_nome_sem_a_forma_abre_o_proprio_monstro`.
- **Leia amostras difíceis, não só o resultado do teste.** Esse erro só apareceu lendo a ficha do enxame.

- **A fonte repete palavra no lugar de outra.** Em 6 monstros, a imunidade dizia "cego, cego", e o segundo era "surdo". *Guarda:* `test_imunidade_a_condicao_nao_repete`.
- **"…, mais 3 de fogo" depois de "ou" vale nos dois casos.** O fogo do Azer só entrava com duas mãos. *Guarda:* `test_dano_que_vale_nos_dois_jeitos_de_segurar`.
- **Lista livre não cobre a mesa.** O SRD tem só parte dos monstros, e o Mestre parava no "não achei" no meio do preparo. Agora a mesa guarda os seus, com apelidos, fora do repositório. *Guarda:* `test_monstros_da_mesa.py`, que usa só monstros inventados.
- **Regra que só está na ficha some na hora do turno.** A aba Ataques mostrava um golpe só, e os Ataques Múltiplos ficavam escondidos na outra aba. O Mestre preferiu um ataque por vez, com o mesmo seletor "1º, 2º" dos grupos, a um botão que rola todos. *Guarda:* `test_quantos_ataques_no_turno`.
- **A letra dos títulos não tem todo sinal.** O "×" virou um quadradinho, e só a tela aberta mostrou.

## Painel

- **Os testes do servidor não abrem a página.** Todos passavam, e a ficha do monstro não abria, porque o código usava algo definido mais abaixo. *Hoje:* defeito da página vira aviso vermelho. *Falta:* teste automático que abra a página; por enquanto, clique numa cópia antes de cada commit.

## Quedas e arquivos

- **Uma queda no meio da gravação deixa meia linha,** e a próxima emendava nela. *Hoje:* o histórico começa linha nova, e os vínculos têm cópia `.bak`. *Guarda:* `testes/extras/quedas.py`.
- **Limite conhecido:** esse teste mata o programa, não desliga o PC. Queda de luz não foi testada.
- **Arquivo de cópia também tem dado pessoal.** O `.bak` dos vínculos guarda os IDs dos jogadores, e por isso está no `.gitignore`.
- **O bot é leve; quem caiu foi o PC.** Ele fica perto de 65 MB e não cresce em 4.800 comandos. As quedas vieram de memória cheia com um jogo aberto.

## Discord

- **Duas cópias ligadas respondem em dobro.** *Hoje:* a segunda avisa e não abre. *Guarda:* `test_segunda_copia_do_bot_nao_liga`.
- **Responder a um comando já expirado gera um segundo erro.** *Guarda:* `test_interacao_expirada_nao_vira_erro_novo`.
- **O Mestre digita só um pedaço do nome, e pode escolher um bot na lista de pessoas.** *Guarda:* `test_mestre_acha_personagem_por_pedaco_do_nome` e `test_mestre_nao_vincula_um_bot`.

## Conferência das regras

- **A referência também erra.** O arquivo do SRD dizia 3 Invocações para o Bruxo de nível 4; o livro diz 2, e o bot estava certo. Diferença se resolve no livro, e a exceção fica escrita no teste com a página (`LIVRO_VENCE`).
- **Comparar por nome parecido engana.** Uma magia foi comparada com outra de final igual. Olhe cada diferença antes de mudar a página.
- **Página do livro tem mais de uma magia.** Procurar o dado de dano na página inteira traz o da vizinha. Recorte só o trecho da magia e olhe as duas leituras do PDF, porque cada uma erra em lugares diferentes.
- **Número igual não garante texto certo.** A comparação automática só cobre dano, alcance, duração, custo e afins. *Guarda dos números:* `testes/test_numeros_srd.py`.

## Sobre os próprios testes

- **O teste também tem defeito.** Mais de uma "falha" era do teste: interação incompleta, gabarito errado, ponto de milhar em "1.500".
- **Medição com um ponto só não prova nada.** O primeiro teste de memória ficou tão lento que mediu uma vez; foi refeito.
- **Prove que o alarme toca.** Plante uma falha e veja o comando acusar.
- **Rode as partes ao mesmo tempo.** A bateria caiu de 1 minuto para 20 segundos sem tirar nenhum teste.
- O Discord quebra a linha depois de um negrito que começa com "1." (parece título de lista). Use `1º **Nome**`. Nenhum teste no código mostra isso: mudou o visual, olhe no Discord.
- O que se digita num comando de resposta pública pode ficar visível para a mesa. Segredo do Mestre entra por janela (modal), nunca por campo do comando.
- **Duas rolagens no mesmo segundo saíam trocadas no histórico.** A hora só vai até o segundo. *Guarda:* `test_no_mesmo_segundo_o_ultimo_vem_primeiro`.
- **O painel chama os comandos do Discord em vez de repetir as contas.** Um `Pedido` faz o papel da interação. Assim não existem duas versões da mesma regra. *Guarda:* `test_todo_comando_do_mestre_existe_no_painel`.
- **Página local também precisa de tranca.** Qualquer site aberto no navegador pode tentar falar com `127.0.0.1`. *Guarda:* `test_site_de_fora_nao_le_nem_manda_no_painel`.

## Usabilidade (28/12/2026)

Como foi feito: medição automática da tela, comparação com rastreadores de combate abertos e do mercado, e um avaliador (agente de IA) sem nenhum contexto do projeto fazendo 12 tarefas de Mestre com dados inventados. **Ninguém de carne e osso testou ainda**: a prova final é uma sessão de verdade.

- **Aviso que só conta o que aconteceu não ajuda.** O Mestre leu "esta rolagem não mexeu nele" e não entendeu. Aviso bom diz o que aconteceu e o próximo passo. *Guarda:* `test_rolagem_avulsa_explica_o_que_aconteceu_e_o_que_fazer`.
- **Quem fez a tela não vê o que falta nela.** O avaliador achou em 6 minutos que dava para ferir monstro, mas não jogador. *Guarda:* `test_jogador_perde_pv_no_combate_e_a_ficha_nao_muda`. O PV do combate fica separado da ficha do Ice5e.
- **"Acerto: 19" parece dizer que acertou.** Agora é "Ataque: 19". *Guarda:* `test_resultado_do_ataque_nao_parece_veredito`.
- **Conta que ignora uma regra tem de avisar.** Dano sem tipo pulava a resistência calado. *Guarda:* `test_dano_sem_tipo_avisa_que_ha_resistencia`.
- **Cortar em silêncio engana.** "99 lobos" virava 20. *Guarda:* `test_limite_e_avisado`.
- **Lista que age enquanto se digita erra.** Digitar "ca" punha "cego" antes de "caído". Agora há o botão "Pôr condição".
- **Largura do meio não é a largura da tela.** Num notebook de 1366 px o texto dos atributos se sobrepunha, e em 390 e 1920 px não. Meça vários tamanhos: `testes/extras/telas.mjs`.
- **Trocar só o que vem depois do # no endereço não recarrega a página.** Depois de reconstruir a tela, recarregue de verdade antes de conferir.

### Segunda rodada: a tela refeita (28/12/2026)

O Mestre achou a primeira versão com "cara de IA". Trocar cor e letra não resolveu: foi preciso mudar a organização. Outro avaliador sem contexto deu 8 em usabilidade, 8,5 em visual e 8 em originalidade (antes: 7,5 e 8,5). As correções abaixo vieram depois dessas notas.

- **Desfazer tem de cobrir tudo o que se faz com um clique.** Tirar um jogador não entrava na pilha, e o Desfazer mexia num dano antigo. O botão agora diz o que vai desfazer. *Guarda:* `test_desfazer_traz_de_volta_quem_saiu_e_nao_o_dano_antigo`.
- **Um teste pode proteger um defeito.** Havia um teste que exigia aquele comportamento. Quando a avaliação contradiz o teste, confira quem está certo.
- **Teste que depende da sorte falha um dia.** Um 1 natural não dá dano, e o teste esperava dano. Fixe o dado.
- **Erro sem campo nem limite não ajuda.** "Esse valor não serve" virou "A CA vai de 0 a 99", ao lado do campo, sem apagar o que foi digitado. *Guarda:* `test_erro_diz_o_campo_e_o_limite`.
- **Clique duplo não é confirmação.** O segundo clique em menos de meio segundo é ignorado.
- **Barra de rolagem num corte diagonal vira uma lasca.** Ela foi para a beira esquerda.

Desenhos: game-icons.net (CC BY 3.0, com crédito na Ajuda). Letra: Londrina Solid (licença OFL).

Referências (só ideias, nenhum código copiado): dnd-battle-tracker, dnd-character-sheet e dm-dashboard-oss, no GitHub; reclamações do rastreador no fórum do D&D Beyond; heurísticas do Nielsen Norman Group.

- **Magias saem do texto da base** (`icebot/magias.py`): os dados e o teste são lidos da página da regra. "Vantagem em testes de resistência de Força" não é um teste pedido, e espaço de nível maior varia: ver "Espaço de nível maior", abaixo.
- **Um clique não é uma conjuração.** Algumas magias atacam e depois rolam o dano. O gasto do espaço vai no primeiro clique; os seguintes do mesmo turno passam para "Não gasta", à vista de quem usa.
- **O gasto de espaços guarda a versão da ficha** (`exportedAt`). Chegou uma versão nova, o gasto antigo deixa de valer sozinho, sem ninguém precisar limpar.

- **O mesmo pedido pode passar no PC e ser recusado na nuvem.** A proteção do Ice5e barrou o nome genérico do aiohttp vindo do Vercel; com o nome do bot, passou. Aviso de erro deve dizer o código, não adivinhar a causa.
- **Arquivo estragado não pode ser gravado por cima.** Monstros e caderno abrem vazios quando o arquivo não dá para ler. Se o próximo clique gravasse, apagaria o que ainda dava para salvar: agora a gravação é recusada com aviso.
- **Texto longo grava sozinho.** Anotação gravada só ao sair do campo se perde ao fechar a aba. Agora grava após 1,5 s sem digitar, um pedido por vez, e o texto continua na tela se falhar.

## A tela da /ficha (29/12/2026)

- **Botão que depende da memória morre com o bot.** O estado vai no nome do botão, e a tela é refeita a cada toque. *Guarda:* `test_painel_de_ontem_funciona_em_outra_copia` e `test_cliques.py`. A tela precisa sair "parada" (`stop()`), senão a biblioteca guarda e responde também, em dobro.
- **Lista por posição ataca com a arma errada.** Se a ficha muda com a tela aberta, a posição 2 passa a ser outra arma. O botão leva um código do nome. *Guarda:* `test_arma_que_saiu_da_ficha_nao_ataca_com_outra`.
- **Magia de nível na tela de atacar saía de graça.** Agora o botão ali abre a magia, e é lá que o espaço é gasto. *Guarda:* `test_magia_de_ataque_com_nivel_nao_sai_de_graca_pela_tela_de_atacar`.
- **O espaço é gasto antes dos dados.** Se a gravação falhar, nada foi rolado. O botão leva quantos restavam: o segundo toque não gasta outro. *Guarda:* `test_clique_duplo_na_magia_gasta_um_espaco_so`.
- **Opção ligada e escondida engana.** O Secreto valia nas telas em que não aparecia. Agora há um aviso em todas. *Guarda:* `test_secreto_esquecido_ligado_fica_a_vista_em_toda_tela`.
- **"Voltar" tem de dizer para onde.** Dois botões de voltar na mesma tela confundiam: um passo atrás leva o nome da tela, e o outro é "Início".
- **Buscar uma ficha igual devolvia os espaços gastos**, porque a data do arquivo muda sempre. O gasto agora segue a data do conteúdo. *Guarda:* `test_buscar_uma_ficha_igual_nao_devolve_os_espacos_gastos`.
- **Janela não abre depois do "pensando…".** Ela é montada só com o que está no botão, antes de falar com o banco. *Guarda:* `test_janelas_abrem_sem_esperar_o_banco`.
- **Tela nova (Components V2) precisa do sinal 32768 também ao editar o "pensando…"**, e não aceita quadro nem texto solto junto. *Guarda:* `test_banco_dormindo_a_tela_troca_sozinha`.
- **Bênção e Orientação não são a mesma coisa.** Bênção vale em ataque e resistência; Orientação, em teste de atributo; Ataque Furtivo e Fúria, no dano. *Guarda:* `test_cada_tela_so_oferece_o_que_a_regra_permite`.
- **O Discord não avisa que uma janela foi fechada.** "Outro valor" era uma opção de menu: quem fechava a janela via a opção marcada sem valer, e não conseguia abrir de novo. Virou botão. *Guarda:* `test_outro_valor_reabre_quantas_vezes_quiser_e_guarda_a_bencao`.
- **Segredo esquecido é pior que segredo repetido.** Ele vale para uma jogada, como a vantagem. O aviso de que a iniciativa é sempre pública vem antes de rolar: depois, chega tarde. *Guarda:* `test_segredo_vale_para_uma_jogada_so`, `test_iniciativa_avisa_antes_que_todos_veem`.
- **Repetir não pode levar o que se gastou.** Vão a vantagem, a Bênção, a Fúria e a marca; não vão o Furtivo, o dado do Bardo nem o valor digitado. A linha acima do botão diz o que vai. *Guarda:* `test_repetir_leva_vantagem_e_bencao_e_diz_isso_antes`.
- **Regra que o bot sabe conferir, ele confere.** Furtivo pede arma de acuidade ou à distância; Fúria, corpo a corpo com Força. Não somar calado confunde: a tela diz por quê. *Guarda:* `test_furia_e_furtivo_so_entram_na_arma_certa`.
- **Espaço de nível maior é lido da frase "Em níveis superiores".** O leitor só aceita o que está escrito com todas as letras; na dúvida, a tela avisa para somar à mão. O teste refaz a conta de todas as magias por outro caminho e mostra as que ficaram de fora: `pytest testes/test_magias.py -k todos_os_espacos -s`.
- **Um número sozinho não diz nada.** Sono mostrava só "20". Agora vem a frase da regra que explica o dado. *Guarda:* `test_sono_diz_o_que_o_numero_e`.
- **Nome igual não quer dizer coisa igual.** Uma arma chamada como uma magia rolava a magia, e a segunda espada, com outro bônus, sumia da lista. O botão leva a arma, não o nome.

### Gravar na nuvem

- **O que não gravou não pode ficar na memória.** A cópia do bot continuava achando que o espaço foi gasto. Agora as mudanças de um pedido ficam num lote (`icebot/lote.py`), vão numa ida só, e a memória só muda depois que o banco confirma. *Guarda:* `test_gravar.py`.
- **Trava em memória não segura duas cópias.** O toque é reservado no banco, na mesma ida que lê as novidades, e solto se nada foi rolado. *Guarda:* `test_toque_duplo.py`.
- **Tentar de novo não pode dar outro número.** Se outra cópia gravou no meio, a segunda tentativa usa os mesmos dados (`dados.Fita`).
- **O Discord pode recusar até a primeira resposta.** A jogada vai direto ao canal e, se nem isso der, fica no histórico com um aviso.
- **O que a tela mostra depois de um erro tem de voltar inteiro.** Com a gravação recusada, o botão dizia "Usar de novo" sem nada ter sido usado. Quem pegou foi um teste antigo, da gravação.

## Aprendido na noite de 29/12/2026

- **Encerrar não pode curar.** Os PV e as condições sumiam com o combate, e a luta seguinte começava com todos cheios. Agora ficam guardados até a ficha mudar no Ice5e, como os espaços de magia. *Guarda:* `test_entre_lutas.py`.
- **Apagar muita coisa num clique pede volta.** Encerrar guarda uma cópia do combate, e Desfazer traz tudo de volta: ordem, rodada, monstros.
- **Teste que trava pode ser o PC, não o código.** Cada `asyncio.run` prende uma porta do Windows por dois minutos. Com vários conjuntos ao mesmo tempo, as 16 mil acabaram, e tudo parou em `socket.accept`. `testes/portas.py` solta a porta na hora: de 101 presas para 3 em cem voltas.

- **`[algo()] * bool(x)` faz a conta mesmo quando x é falso.** Derrubou duas telas na mesma noite. Quando o conteúdo só existe em alguns casos, use `[algo()] if x else []`.
- **O Ice5e guarda o mesmo contador em dois lugares, e um deles fica parado.** Cura pelas Mãos aparecia cheia no traço (`uses`) e vazia no contador da classe (`classResources`). Vale o da classe, conferido comparando duas versões da mesma ficha. *Guarda:* `test_vale_o_contador_da_classe_e_nao_o_do_traco`.
- **Sugestão errada ensina errado.** "Me dê uma ideia" oferecia magia que leva um minuto para lançar. Agora lê o tempo na página e só sugere o que cabe no turno, com o espaço que gasta. *Guarda:* `test_qa2.py`.
- **Um traço pode ter a página com outro nome:** "Spellcasting" está como "Paladin Spellcasting", e "Defense", como "Fighting Style: Defense". *Guarda:* `test_conjuracao_e_estilo_de_luta_abrem_a_pagina_da_classe_certa`.
- **Pausa anônima não pode ser resposta ao toque.** O Discord liga a resposta à mensagem de onde ela saiu. Vai direto ao canal e não entra no histórico. *Guarda:* `test_pausa_vai_direto_ao_canal_e_nunca_como_resposta`.
- **Ver no Discord de verdade ainda acha coisa.** Com 1.700 testes passando, o nome em inglês no meio da tela só apareceu com uma ficha real aberta.

## A revisão da tela de combate (29/12/2026)

- **O que está pendente é da luta, não do alvo.** Clicar em outra pessoa apagava o dano por aplicar. Agora ele só some ao aplicar, dispensar ou mudar o turno. *Guarda:* `luta.mjs pendente`.
- **Rascunho mora fora do componente, com o turno na chave.** Trocar de área desmonta a tela e leva o que estava digitado; com `turnoDe` na chave, o que vale por um turno recomeça sozinho. *Guarda:* `luta.mjs digitado`.
- **Teste de tela que depende de dado repete até sair o que precisa, ou fixa PV e CA.** Um lobo que morria por sorte escondia o defeito.

## A janelinha do Owlbear (29/12/2026)

- **Parar para economizar pode mentir.** Aos 10 minutos sem mudança a janelinha parava, e uma conversa no meio da luta deixava a rodada antiga na tela, dizendo "Nada mudou". O teste simulado conferia que ela parava, não o que a pessoa via depois. Só a sala de verdade mostrou. Agora ela olha a cada 20 segundos e só para com 2 horas sem sinal de vida. *Guarda:* `owlbear_ritmo.mjs` e `owlbear.mjs`.
- **Resposta pública se monta campo a campo.** Copiar o estado e apagar o que é segredo deixa sair o campo que alguém criar amanhã. *Guarda:* `test_campo_novo_no_combate_nao_sai_sozinho`.
- **Duas regras "que não se cruzam" se cruzavam.** No Vercel, `/owlbear/:arquivo*` também pega `/owlbear`, sem barra, e a outra regra pegava o mesmo endereço. Conferido com a biblioteca oficial `@vercel/routing-utils`; ficou `/owlbear/(.*)` e `/((?!owlbear/).*)`. *Guarda:* `test_as_duas_regras_de_seguranca_nunca_se_cruzam`.
- **`frame-ancestors 'none'` num arquivo de `/assets/` não atrapalha o iframe:** só vale para a página. Conferido no Chrome, com os cabeçalhos de verdade.
- **Código trocado duas vezes no mesmo segundo ressuscitava o primeiro**, porque só o prazo muda de um para outro. Agora o prazo novo é sempre maior. *Guarda:* `test_trocar_faz_outro_mesmo_no_mesmo_segundo`.
- **O campo de texto tira as quebras de linha do que se cola.** O código do Discord chegava grudado na frase seguinte e era recusado. *Guarda:* `owlbear_ritmo.mjs`.
- **Parar de perguntar pede um jeito fácil de voltar.** Só o botão Atualizar deixaria todos olhando "Nenhum combate" com a luta começada. Passar o mouse também acorda, no máximo uma vez a cada 4 segundos.

## Dano, estado e link de escrita (29/12/2026)

- **Conta repetida em três lugares erra em dois.** Dano comum, área e turno rápido tinham cada um a sua conta, e só uma sabia dos PV temporários. Agora todos passam por `como_esta_agora` e `ferir`. *Guarda:* `test_area_nao_devolve_os_temporarios_ja_gastos`.
- **Trocar o estado inteiro apaga o campo que ficou de fora.** Copie o que está guardado e mude só o que mudou.
- **Conferir tudo antes de mudar qualquer coisa.** O ataque recusado já tinha trocado a concentração. *Guarda:* `test_ataque_recusado_nao_troca_a_concentracao`.
- **Os dois links do Ice5e têm o mesmo formato de endereço.** Só dá para saber qual é pelo uso: o de dados responde 405 a um POST.
- **Para mandar, o valor de antes tem de ser o da ficha de agora.** O bot lê o link de dados sem guardar: guardar trocaria a versão e apagaria o que a luta anotou.
- **Há duas `mesa` nos testes:** a de `test_nuvem` e a de `test_bot`. No mesmo arquivo, uma esconde a outra.

- **"Código 0" não prova que o teste rodou.** Em 29/12, as partes de `luta.mjs` foram passadas juntas, entre aspas: nenhuma existia com aquele nome, nada foi testado, e a saída foi "sem erro". Agora parte desconhecida é falha. Confira sempre quantas verificações saíram.

### Terceira rodada: a cena (29/12/2026)

O Mestre esperava um visual novo, e a noite só tinha trazido funções. Função nova dentro do mesmo desenho parece "nada mudou". Três desenhos da mesma luta, lado a lado, resolveram a escolha em uma resposta: ele quis a cena, com névoa, castelo, jogadores de um lado e monstros do outro.

- **A letra do desenho pode não servir na tela.** A gótica trocava "Ilda" por "Nlda", então ficou só no título. Outra não tinha o "º", que sumia de "1º lobo" sem aviso nenhum. Veja nomes e números de verdade antes de decidir.
- **Quem mede contraste não vê o desenho atrás do texto.** Dê ao fundo uma cor parecida com a do desenho, e olhe a foto nos dois modos: à noite, a lua escondia um nome.
- **Compare a tela no ar com o desenho aprovado, na conta de verdade.** O Mestre abriu e viu outra coisa: a "Luz baixa" guardada no visual antigo mostrava a cena de noite, e para caber tudo eu tinha encolhido a cena. Preferência de um visual não vale para o próximo. *Guarda:* a parte `cena` de `luta.mjs`.
- **Nome de classe genérico bate com outro.** `.campo` já era da ficha. *Guarda:* a parte `numeros` de `luta.mjs`.

Letras: Grenze, Grenze Gotisch e Cabin (licença OFL).

## Descrição do ataque e Livro em duas abas (29/12, à tarde)

- A frase do ataque já estava na ficha do monstro, mas a tela só recebia o "Se acertar", e depois de rolar. Agora `luta.golpes` e `luta.acoes_com_teste` mandam a frase inteira em `texto`.
- Armas de jogador não têm descrição no Ice5e. O texto sai das propriedades (Acuidade, Leve, Pesada) com a primeira linha da página da base. Sem nada a dizer, não aparece quadro.
- `container-type` prende elementos `position:fixed` dentro do painel. Por isso o quadro da descrição é desenhado direto no `body`.
- O foco do teclado rola a tela até o botão. Fechar a descrição ao rolar escondia o texto de quem usa Tab: ela precisa acompanhar o botão.
- Botão travado não avisa que o mouse passou por ele. Quem escuta é a caixa em volta.
- No Livro, consulta e rolagens dividiam a mesma lista, e a regra se perdia no meio dos dados. Cada uma tem a sua aba, e rolar com uma regra aberta não a tira da tela.
