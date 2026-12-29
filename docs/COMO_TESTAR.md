# Como testar

## A regra

**Nenhuma mudança de comportamento entra no código sem um teste escrito antes.**

1. **Escreva o teste** do que deveria acontecer, em `testes/`.
2. **Rode e veja falhar.** Teste que já nasce passando não prova nada: ou o problema não existe, ou o teste não olha para ele.
3. **Mude o código** só o necessário para o teste passar.
4. **Rode a bateria** (abaixo). Tudo tem de passar.
5. **Faça um commit** só desse assunto, com o teste e o código juntos.
6. **Anote** em `APRENDIZADOS.md` o que o problema ensinou, e em `CENARIOS.md` o cenário novo.

Antes de enviar ao GitHub, rode com `--tudo`. Só envie se terminar com `TUDO PASSOU`.

Texto de documento, comentário e correção de ortografia não precisam de teste novo, mas a bateria tem de continuar passando.

## Comandos

Em computador novo, antes: `.venv\Scripts\pip install -r requirements-dev.txt`. Ele traz o que o bot usa e o `pytest`. O Vercel instala só o `requirements.txt`: biblioteca que serve só para testar não entra nele.

| Quando | Comando | Tempo |
|---|---|---|
| A cada commit | `.venv\Scripts\python testes/rodar.py` | uns 20 segundos |
| Antes de enviar ao GitHub | `.venv\Scripts\python testes/rodar.py --tudo` | 1 minuto e meio |
| Um teste só | `.venv\Scripts\python -m pytest testes/test_bot.py -k "parte do nome"` | segundos |

O comando roda as partes ao mesmo tempo, termina com erro se alguma falhar e confere se nenhum teste ficou de fora.

## Onde pôr cada teste

| O que mudou | Onde |
|---|---|
| Uma pergunta que a busca errou | uma linha em `testes/perguntas.txt`: `pergunta = trecho do nome em inglês` |
| Comando, conta, análise, permissão | `testes/test_bot.py`, com a ficha inventada de `dados_ficha()` |
| Link de dados do Ice5e (com um site de mentira, sem internet) | `testes/test_link.py`, `testes/test_comandos_link.py` |
| Painel do Mestre no navegador | `testes/test_painel.py`, com um Discord de mentira; mudou o visual, olhe no navegador |
| Janelinha do Owlbear | `testes/test_owlbear.py` (o que pode sair), `test_owlbear_codigo.py`, `test_owlbear_rota.py`, `test_owlbear_pagina.py` e `testes/owlbear_ritmo.mjs` (quando reler) |
| Tela da `/ficha` e do `/combate` | `testes/celular.py` é um celular de mentira: `cel.abrir().tocar("Atacar")`. Ele acusa o que o Discord recusaria. Use em `test_telas.py`, `test_sua_vez.py`, `test_habilidades.py`, `test_cuidado.py`, `test_tela_combate.py` |
| Histórico e vínculos | `testes/test_historico.py` |
| Número de magia, arma ou armadura | já é comparado com o SRD em `testes/test_numeros_srd.py` |
| Algo que só aparece com as fichas reais | `testes/test_mesa_local.py` (fica só neste PC, fora do Git) |
| Muitos comandos aleatórios, quedas, fichas estragadas | `testes/extras/` |

## Cuidados

- Teste nunca mexe nos dados de verdade: use pasta temporária ou memória.
- Não ponha nome de jogador, ficha real nem nada da campanha em arquivo que vai para o Git.
- Não use `/mestre vincular` no Discord para testar: tira a ficha do jogador. Use `/mestre ver`.
- Quando o teste acusar um erro, confira primeiro se o errado não é o próprio teste.

## Medir a tela da Mesa do Mestre

Com o Chrome instalado: `npm run build --prefix web`, depois `python testes/extras/nuvem_local.py` (mostra um link com dados inventados) e, em outra janela, `node testes/extras/telas.mjs "<link>" <pasta>`. Ele monta um combate, fotografa cinco tamanhos de tela e acusa texto fraco, botão pequeno, texto cortado e tela que estoura para o lado. Para os espaços de magia, `node testes/extras/espacos.mjs "<link>" <pasta>` conjura, devolve e desfaz clicando na tela.
- `testes/extras/monstros.mjs` e `testes/extras/sessao.mjs` clicam nas áreas Monstros e Sessão, como o `telas.mjs`. O da Sessão confere que trocar de sessão no meio da digitação não perde texto.
- `testes/extras/luta.mjs` joga pedaços de uma luta (`navegador.mjs` tem as peças). Um nome no fim roda só aquela parte: `node testes/extras/luta.mjs "<link>" <pasta> pendente`. Partes: `pendente`, `ataques`, `cura`, `numeros`, `celular`, `digitado`, `somar`, `tipo`, `faixa`, `area`, `concentra`, `iniciativa`, `duracao`, `perigo` e `rapido`. Tudo junto passa de dois minutos: rode em duas metades, em portas diferentes.
- `testes/extras/owlbear.mjs` abre a janelinha do Owlbear dentro de um Owlbear de mentira, com o endereço e os cabeçalhos de verdade, e passa por todos os estados: sem código, combate, pausa, queda, código trocado (2 minutos). Com `--ver` no fim, o Chrome fica aberto para mexer à mão. `owlbear_mesa.mjs` clica na aba Owlbear da Mesa.
- `testes/extras/montar.mjs` monta o combate pelo celular, com grupo pronto, e confere os PV e as condições depois de encerrar.
