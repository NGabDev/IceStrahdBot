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
| Buscar informação da campanha | ✅ | `test_bot.py` |
| `/morte` rolado de verdade no Discord | ⬜ | só testado no código |
| `/ficha atualizar` do pedido até a troca, a partir do Discord | 🟡 | o pedido foi colocado à mão na lista |

## Mestre

| Cenário | Situação | Onde |
|---|---|---|
| Jogador comum tentando usar `/mestre` | ✅ | `test_bot.py` |
| Trocar o dono de um personagem | ✅ | `test_bot.py` |
| Enviar arquivo errado, cortado, vazio ou antigo | 🟡 | antigo em `test_bot.py`; os outros foram testados à parte |
| Ficha com engano de digitação | ✅ | `test_bot.py` |

## Ficha e níveis

| Cenário | Situação | Onde |
|---|---|---|
| Várias fichas chegando juntas, com cópias e lixo | ✅ | `test_historico_ice5e.py` |
| Ficha estragada em qualquer campo | ✅ | `extras/estrago.py` |
| Subir ao nível 3 e ao 5 | 🟡 | simulado à parte; em teste fixo, só a subclasse |
| Duas classes | 🟡 | simulado à parte |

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
| Números das magias de nível 0 a 3, armas, armaduras e das 7 classes da mesa | 🟡 | comparados uma vez com o SRD 5.1, sem teste fixo |
| Magias que não estão no SRD | ⬜ | falta conferir com o livro |
