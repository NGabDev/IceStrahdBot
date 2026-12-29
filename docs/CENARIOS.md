# Cenários de teste

✅ coberto · 🟡 coberto em parte · ⬜ falta

## Jogador

| Cenário | Situação | Onde |
|---|---|---|
| Perguntar uma regra com gíria, plural ou erro de digitação | ✅ | `perguntas.txt` |
| Atacar, testar perícia, salvaguarda, iniciativa, morte | ✅ | `test_bot.py`, `extras/caos.py` |
| Conta dos dados e dos bônus refeita por outro código | ✅ | `extras/contas.py` |
| Ver ou usar algo de outro jogador | ✅ | `extras/privacidade.py` |
| Usar comando sem ter ficha ligada | ✅ | `test_bot.py`, `extras/privacidade.py` |
| Digitar e apertar Enter sem esperar a lista | ✅ | `test_bot.py`, `perguntas.txt` |
| Buscar informação da campanha | ✅ | `test_bot.py` |
| `/teste`, `/regra` e `/mestre monstro` no Discord | ✅ | à mão, 27/12: lista fixa, erro de digitação e Enter sem esperar |
| `/morte` rolado de verdade no Discord | 🟡 | sem ficha ligada, recusa certo; falta rolar com uma ficha |
| Link de dados: cadastro, troca, sem mudança, link de outra pessoa, link desligado | ✅ | `test_link.py`, `test_comandos_link.py` e à mão com um link real, 27/12 |
| Link com site malcomportado, fichas embaralhadas, 105 atualizações juntas e queda ao gravar | ✅ | `extras/link_caos.py` |
| Tela da `/ficha`: cada jogada dá o mesmo resultado do comando antigo, com vantagem e bônus | ✅ | `test_telas.py` |
| Tela da `/ficha`: toque duplo, tela antiga, banco dormindo, outra cópia gravando junto | ✅ | `test_telas.py`, `test_cliques.py` |
| Tela da `/ficha`: toques ao acaso com fichas esquisitas, dentro dos limites do Discord | ✅ | `extras/ficha_caos.py` |
| Tela da `/ficha`: banco fora do ar, gravação recusada, duas cópias no mesmo toque, resposta recusada pelo Discord | ✅ | `test_gravar.py`, `test_toque_duplo.py`, `test_telas.py` |
| Tela da `/ficha`: condição e exaustão do Mestre, 0 PV fora do combate, segredo por uma jogada, Repetir | ✅ | `test_telas.py` |
| Magia num espaço maior: todas as magias com dado, em todos os espaços | ✅ | `test_magias.py`; três o texto não deixa calcular e saem com aviso |
| Meu turno, sugestões, Terminei, aviso só para quem vai jogar | ✅ | `test_sua_vez.py`, `test_qa2.py` |
| Habilidades com usos, pontos, descanso curto e longo, toque duplo | ✅ | `test_habilidades.py` |
| Somar depois a Bênção ou a Orientação, uma vez só; crítico dourado | ✅ | `test_esqueci.py` |
| 0 PV, de onde vem o bônus, subida de nível, Ajuda e Pausa sem nome | ✅ | `test_cuidado.py` |
| Dano que mata na hora: PV máximo, metade pela exaustão | ✅ | `test_avaliacao.py` |
| `/ficha` aberta no Discord de verdade (computador): início, Meu turno, ideia, Habilidades | ✅ | à mão, 29/12, só leitura |
| Tela da `/ficha` vista num celular de verdade | ⬜ | os testes usam um Discord de mentira; falta abrir no aplicativo |
| Colar o link e atualizar pela `/ficha`, por um jogador no Discord | ⬜ | falta alguém da mesa usar |

## Mestre

| Cenário | Situação | Onde |
|---|---|---|
| Iniciativa de todos: empate, faltas, inimigos e nome disfarçado | ✅ | `test_iniciativa.py` |
| Combate montado: entrar e sair no meio, cliques em qualquer ordem, queda do bot | ✅ | `test_combate.py`, `extras/combate_caos.py` |
| Tela do `/combate`: toque duplo, painel de ontem, duas cópias do bot, jogador tocando, mesa cheia | ✅ | `test_tela_combate.py` |
| Aviso de combate perigoso: tabela, exemplos do livro, seis ou mais, monstro sem XP, quem caiu | ✅ | `test_dificuldade.py`, `extras/luta.mjs perigo` |
| Turno rápido do grupo: sorteio, dano médio, condições dos dois lados, resistência, quem cai no meio, concentração, segredo no canal, Desfazer | ✅ | `test_turno_rapido.py`, `extras/luta.mjs rapido` |
| Painel no navegador: comandos, gravação, segredo, canal, site de fora, porta ocupada | ✅ | `test_painel.py` |
| Ficha do monstro do combate: abrir, editar, valor errado, queda do bot, segredo | ✅ | `test_ficha_monstro.py` |
| Ficha do monstro: atacar, iniciativa, dano com resistência, condições e imunidade | ✅ | `test_luta.py` (os 334 monstros), `test_luta_painel.py`; cliques à mão numa cópia, 27/12 |
| Condição marcada de verdade no Ice5e | ✅ | formato visto no Data link, em `test_condicoes.py` |
| Janelinha do Owlbear: segredo que não pode sair, código falso, trocado e vencido, banco fora do ar | ✅ | `test_owlbear.py`, `test_owlbear_codigo.py`, `test_owlbear_rota.py` |
| Janelinha do Owlbear no Chrome, num Owlbear de mentira: ligar, combate, pausa, queda, código trocado, nomes compridos | ✅ | `extras/owlbear.mjs` |
| Janelinha na sala de verdade do Owlbear, com a conta do Mestre e um jogador | ⬜ | falta publicar e instalar: `docs/OWLBEAR.md` |
| Jogador comum tentando usar `/mestre` | ✅ | `test_bot.py` |
| Trocar o dono de um personagem | ✅ | `test_bot.py` |
| Enviar arquivo errado, cortado, vazio ou antigo | ✅ | `test_bot.py` |
| Ficha com engano de digitação | ✅ | `test_bot.py` |

### Depois da luta, para o Ice5e

- Tocar em **Mandar para o Ice5e** leva só o que a Mesa mudou. PV que o jogador mexeu lá, sem a Mesa mexer, ficam como estão.
- Condição mandada e depois tirada na Mesa também é tirada lá.
- Uma ficha com erro não impede as outras, e o endereço do link nunca aparece.

## Ficha e níveis

| Cenário | Situação | Onde |
|---|---|---|
| Ficha estragada em qualquer campo | ✅ | `extras/estrago.py` |
| Subir de nível: PV, proficiência, subclasse e feixes | ✅ | `test_bot.py` |
| Ataque Extra: lembrar do próximo golpe | 🟡 | `test_bot.py`; falta ver numa ficha real de nível 5 |
| Duas classes: nível e PV | ✅ | `test_bot.py` |

## Monstros (só o Mestre)

| Cenário | Situação | Onde |
|---|---|---|
| Números dos 334 monstros iguais aos do SRD 5.1 | ✅ | `test_monstros.py` |
| Achar por português, inglês, erro de digitação, ND e tipo | ✅ | `test_monstros.py` |
| Jogador não vê monstro, nem pela lista nem pela `/regra` | ✅ | `test_monstros.py` |
| Textos em português | ✅ | `test_nenhuma_ficha_tem_trecho_em_ingles`; a tradução é própria e só os números são conferidos por código |

## Bot e PC

| Cenário | Situação | Onde |
|---|---|---|
| Bot morto à força no meio da sessão | ✅ | `extras/quedas.py` |
| Segunda cópia aberta | ✅ | `test_bot.py` |
| Memória ao longo do uso | 🟡 | medido uma vez, sem teste fixo |
| Discord oscilando | 🟡 | visto acontecer; reconectou sozinho |
| Queda de luz | ⬜ | |

## Regras

| Cenário | Situação | Onde |
|---|---|---|
| Toda página abre, cabe no Discord e é achada pelo nome | ✅ | `test_bot.py` |
| Números das magias conferidas, armas e armaduras iguais aos do SRD 5.1 | ✅ | `test_numeros_srd.py` (precisa da referência neste PC) |
| Níveis 1 a 5 das 7 classes da mesa: espaços, truques, magias, invocações, Fúria, Ataque Furtivo | ✅ | `test_numeros_srd.py` |
| XP de cada nível | ✅ | `test_xp.py`, comparado com o livro (só roda onde o livro está) |
| Números das 34 magias do livro que o SRD não tem | ✅ | `test_numeros_srd.py` |
| Números das 7 magias de suplemento (XGE e TCE) | 🟡 | só a conferência de quando foram escritas |
