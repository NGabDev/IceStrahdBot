# Medidas de velocidade

29/12/2026, sobre o commit `b49437b`. As medidas no PC usaram uma cópia separada, sem `.env`, fichas nem dados da mesa. Nada do projeto foi alterado além deste arquivo.

**Resumo:** acordado, o bot já é rápido: cada comando gasta menos de 1 ms de código no PC. O que o jogador sente é o bot **acordando** (1,7 a 2,1 s) e, bem menos, a primeira busca de cada texto novo no `/regra`. Só a lista inicial do `/regra` custou 266 ms no Vercel ao acordar. As duas primeiras mudanças da lista são pequenas e atacam isso.

## O que foi medido

"Mediana" é o valor do meio. No PC, cada repetição é um programa novo, com os arquivos já no cache do Windows. O PC não é o Vercel: use os números para comparar partes, não para prever segundos exatos.

### No site, só leitura (curl, do Brasil)

| O quê | Tempo | Vezes |
|---|---|---|
| Dormindo, busca "agarrar" | 1,66 s | 1 |
| Dormindo, busca vazia, 19 min depois da última visita minha | **2,15 s** (266 ms no código) | 1 |
| Acordado, busca vazia repetida | 0,30 e 0,34 s (0 ms no código) | 2 |
| Acordado, busca "agarrar" | 0,29 s (0,28 a 0,33) | 5 |
| Abrir uma regra, acordado | 0,30 s | 3 |
| Página, primeira visita / seguintes | 0,38 s / 0,15 s | 1 / 3 |
| Busca de um texto novo, só o código, no Vercel | 23 ms | 1 |

- Dos 0,29 s, cerca de 0,10 s é abrir a conexão. O resto é quase todo viagem até os EUA (`iad1`) e volta.
- Na visita de 2,15 s o próprio servidor confirmou que tinha acabado de acordar. Na de 1,66 s não guardei esse campo: concluí pelo tempo, que bate com o 1,58 a 1,78 s de `TESTE_VERCEL.md`.
- São só duas amostras dormindo. A diferença entre elas não é toda explicada pela lista inicial.
- O tempo dentro do Discord não foi medido de novo. Valem os de `TESTE_VERCEL.md`: 1,83 s dormindo, 0,09 a 0,19 s acordado.

### Acordar, no PC (7 vezes)

| Parte | Mediana |
|---|---|
| Carregar `psycopg` (banco) | 200 ms |
| Montar as regras (1.201 páginas) | 151 ms |
| Carregar `aiohttp` | 150 ms |
| Carregar `discord` | 83 ms |
| Carregar `aiohttp.web` (só a Mesa do Mestre usa) | 41 ms |
| Módulos do `icebot`, sem dados | 17 ms |
| Montar os monstros | 6 ms |
| **Total** | **662 ms** |
| Total sem os `.pyc` (Python já traduzido), 3 vezes | 1.712 ms |

- Das regras, só 9 ms são ler os arquivos. O resto é preparar o índice, quase tudo na função `raiz`, chamada 152 mil vezes.
- O Vercel diz que já inclui os `.pyc` "quando há espaço". Não confirmei se isso acontece neste projeto.

### Pedidos, no PC, com banco falso (5 programas; cada comando 20 vezes em cada)

| Pedido | Mediana |
|---|---|
| Criar a Mesa | 5 ms |
| Primeiro pedido (lê 6 arquivos) | 17 ms |
| **Abrir o `/regra` sem digitar nada, primeira vez** | **164 ms** |
| `/regra`, cada texto novo digitado | 10 a 20 ms |
| `/regra`, texto já buscado | 0,2 ms |
| `/rolar`, `/teste`, `/salvaguarda`, `/ataque`, `/morte`, `/iniciativa` | 0,3 a 0,4 ms |
| `/ficha ver`, `/ficha analisar`, `/inventario`, `/regra`, `/historico`, `/ajuda` | 0,3 a 0,4 ms |
| `/combate`, `/mestre fichas`, `/mestre painel` | 0,3 a 0,4 ms |
| `/mestre monstro` | 1,0 ms |
| Conferir a assinatura do Discord | 0,1 ms |
| Mesa do Mestre, ler o estado (primeira / depois) | 3,4 / 1,5 ms |

O banco falso não tem rede. No de verdade, `TESTE_VERCEL.md` registra 2 a 15 ms por leitura.

### Tamanho

| O quê | Tamanho |
|---|---|
| Página de regras: JavaScript | 221 KB (69 KB comprimido) |
| Mesa do Mestre: JavaScript | 420 KB (149 KB comprimido), mais 111 KB de letras |
| Bibliotecas de teste que vão junto para o servidor (`pytest`, `pygments`) | cerca de 13 MB no PC |
| `dados/regras.json`, que o bot não lê | 0,7 MB |

## Onde o tempo é gasto

- **Dormindo (1,7 a 2,1 s):** uns 0,3 s são viagem. Sobram de 1,4 a 1,8 s para o Vercel ligar a cópia e o Python carregar. **Não sei a divisão entre os dois:** o PC sugere 0,7 s de Python, mas isso é estimativa.
- **Primeiro `/regra` depois de acordar:** soma montar as regras (151 ms no PC) e a lista inicial (164 ms no PC, **266 ms medidos no Vercel**). No PC, `bot.py` prepara essa lista ao ligar. No Vercel ninguém prepara, então o primeiro jogador espera.
- **Banco dormindo:** o Neon grátis dorme após 5 minutos sem uso, e acordar leva "algumas centenas de milissegundos" (número oficial, não medido aqui). Numa sessão, conversar 6 minutos já basta para isso acontecer com o Vercel ainda acordado.
- **Página pública:** cada visita pergunta de novo ao servidor se o JavaScript mudou (`max-age=0`), embora o nome do arquivo mude a cada versão.

## Mudanças propostas, por ganho e risco

"Medido" vem de protótipo na cópia. "Estimado" é conta minha.

| # | Mudança | Ganho | Tamanho | Risco |
|---|---|---|---|---|
| 1 | Lista inicial do `/regra` já pronta | Tira do primeiro `/regra` os **266 ms medidos** no Vercel ao acordar | Pequeno | Baixo |
| 2 | Busca mais rápida | **Medido no PC:** texto novo 17 → 7 ms; lista inicial 164 → 64 ms; montar 155 → 124 ms | 4 linhas | Muito baixo |
| 3 | Uma linha de registro com os tempos de acordar | Nenhum direto; mostra para onde vai o tempo de acordar | 5 linhas | Muito baixo |
| 4 | Tirar o `pytest` do servidor | **Medido:** 13 MB a menos. Tempo desconhecido, talvez nenhum | 2 arquivos | Baixo |
| 5 | Navegador guardar os arquivos de `/assets/` | **Estimado:** 0,15 a 0,3 s por visita repetida | 1 regra no `vercel.json` | Muito baixo |
| 6 | Acordar o banco enquanto o jogador digita no `/regra` | **Estimado:** algumas centenas de ms no primeiro `/regra` após 5 min | Pequeno | Médio |
| 7 | Índice de regras pronto em arquivo (JSON) | **Medido:** com a 2 já feita, acordar 601 → 533 ms | Médio | Médio |
| 8 | Carregar `aiohttp.web` só na Mesa do Mestre | **Estimado:** até 41 ms ao acordar | Médio | Médio |
| 9 | Guardar as buscas públicas perto do Brasil | **Estimado:** 0,29 → 0,15 s quando repetida, sem acordar o bot | Pequeno | Baixo |
| 10 | Mesa do Mestre: perguntar ao Discord e ao banco ao mesmo tempo | Não medido; só na primeira abertura e a cada 10 min | Pequeno | Médio |

Ordem sugerida: **1, 2, 3, 4 e 5** agora. Depois de ver os tempos da 3, decidir 7 e 8. A 6 vale um teste à parte.

### Como fazer e como provar

1. **Lista inicial.** Guardar os números das 10 páginas, em vez de buscar na hora, ou buscar logo depois de montar a mesa. Cuidado: buscar em segundo plano disputa o processador com o primeiro pedido; guardar pronto é melhor. **Prova:** o autofill vazio não chama `regras.buscar`, e a lista guardada é igual à calculada.
2. **Busca.** Em `icebot/regras.py`: `@lru_cache(maxsize=None)` em `raiz`; juntar os nomes de cada página num texto só; e `_nota` devolver 0 quando a consulta não aparece nesse texto. **Prova:** comparar a ordem dos resultados antes e depois. No protótipo, 2.277 consultas (as 327 de `perguntas.txt`, começos de palavra e todos os títulos) deram **zero diferença**. No projeto, basta manter as perguntas atuais passando e testar que `raiz` guarda respostas.
3. **Registro.** Em `api/index.py`, marcar o relógio na primeira linha e depois dos `import`, e escrever uma vez "acordou: X ms". Sem dado de jogador. **Prova:** teste do texto da linha e leitura do registro do Vercel (o Hobby guarda 1 hora).
4. **`pytest`.** Passar para um `requirements-dev.txt` e pôr `dados/regras.json` em `excludeFiles`. Avisar em `COMO_TESTAR.md`. **Prova:** teste que lê `requirements.txt` e recusa `pytest`, e instalar só ele num ambiente novo e importar `api.index`.
5. **Arquivos da página.** Cabeçalho `Cache-Control: public, max-age=31536000, immutable` só para `/assets/(.*)`. As páginas `.html` continuam como estão. **Prova:** teste que lê o `vercel.json`, e `curl -I` depois de publicar.
6. **Banco.** No autofill do `/regra`, se o banco está parado há mais de 4 minutos, abrir a conexão em paralelo e responder sem esperar. Riscos: o Vercel pausa a cópia ao terminar a resposta, e a conexão pode ficar pela metade; `Banco` já reabre conexão caída nas leituras, mas `anotar` e `gravar` não repetem. **Prova:** banco falso lento; o autofill responde na hora, e o comando seguinte funciona mesmo com a conexão quebrada.
7. **Índice pronto.** Um arquivo de quase 4 MB feito por uma ferramenta. O formato `marshal` do Python é mais rápido (635 → 506 ms, sem a 2), mas pode quebrar quando o Python mudar. Prefiro JSON. O risco é o arquivo ficar velho. **Prova:** teste que refaz o índice e falha se for diferente.
8. **`aiohttp.web`.** `nuvem.py` e `painel.py` o carregam no topo. **Prova:** programa novo que importa `icebot.nuvem` e confere que `aiohttp.web` não foi carregado.
9. **Buscas públicas.** `s-maxage` só em `?busca=` e `?regra=`; nunca em `?rota=`. Cada publicação começa com cache novo. Com poucas visitas, o Vercel pode descartar antes do prazo. A tabela de medidas da página mostraria números antigos, então sairia dela. **Prova:** teste que `rota` continua `no-store`.
10. **Mesa do Mestre.** `sincronizar` e `_conhecer_servidor` juntos. Cuidado: o número do servidor pode vir do próprio banco no primeiro pedido. **Prova:** banco e Discord falsos lentos; o total fica perto do maior, não da soma.

## Manter acordado: não recomendo

Limites oficiais do plano grátis: Vercel, 4 h de processador, 360 GB-h de memória e 1 milhão de pedidos por mês. Neon, 100 CU-h por projeto por mês.

- **Neon o tempo todo:** 730 h × 0,25 CU = **183 CU-h, passa dos 100**. O banco parado seria suspenso até o mês seguinte.
- **Neon tocado a cada 15 min:** pelo menos 5 min acordado em cada, 243 h × 0,25 = 61 CU-h. Cabe, mas gasta mais da metade à toa.
- **Vercel Schedules** (em teste, liberado no grátis): no máximo um toque a cada 15 min, com atraso sorteado de até 15 min, então o intervalo pode chegar perto de 30 min. Seriam 2.976 toques num mês, dentro dos 5.000. Se todos acordassem o bot e gastassem de 1,4 a 1,8 s de processador cada, daria de 1,2 a 1,5 h das 4 h. **Cabe, mas não garante:** com 15 min parado ele já dormia. O tempo exato até dormir não está na documentação.
- Manter uma cópia sempre pronta ("scale to one") só aparece para os planos pagos.
- Já existe um jeito legítimo: com a Mesa do Mestre aberta e em uso, ela relê a cada 10 s e mantém os dois acordados. Uma sessão de 4 h são até 1.440 pedidos e cerca de 1 CU-h.

## O que não vale a pena

- **Mudar para São Paulo (`gru1`):** ajudaria a página pública, mas afastaria o bot do banco, que hoje responde em 2 a 15 ms. Não conferi a região do Neon, porque ela está no `.env`.
- **Driver HTTP do Neon:** o oficial é só para JavaScript. A conexão atual fica aberta entre pedidos.
- **Mais memória ou processador:** não dá para mudar no plano grátis.
- **Otimizar os comandos:** já gastam menos de 1 ms.

## Depois

29/12/2026, no PC, commits `557c287` (antes) e `00c321e` (depois). Foram 12 programas novos de cada, intercalados. Mediana, com o menor e o maior entre parênteses.

| O quê | Antes | Depois |
|---|---|---|
| Lista ao abrir o `/regra`, primeira vez | 174 ms (164 a 350) | **1 ms** (1,0 a 1,7) |
| Texto novo no `/regra` (40 perguntas) | 16,8 ms (16 a 31) | **6,1 ms** (5 a 12) |
| Começo de palavra novo (40) | 17,0 ms (17 a 34) | **6,9 ms** (5 a 12) |
| Carregar o servidor | 718 ms (641 a 994) | 686 ms (603 a 1.567) |
| Carregar e abrir o primeiro `/regra` | 891 ms (804 a 1.240) | **687 ms** (604 a 1.569) |
| Arquivos do projeto enviados | 2,70 MB | 2,00 MB |

- O PC estava dividido com outros trabalhos, por isso os máximos altos. O ganho em "carregar o servidor" cabe na oscilação: não conte com ele.
- O servidor deixa de instalar o `pytest`: 7 MB, ou cerca de 13 MB com os arquivos que o Python cria.
- A busca dá os mesmos resultados: 18.067 consultas comparadas, zero diferença.

**Só dá para medir depois de publicar:** quanto o jogador ganha quando o bot acorda (no Vercel, a lista custava 266 ms), quanto da demora é do Vercel e quanto é nosso (a linha `acordou:` do registro diz), e o ganho de guardar `/assets/`.

## Fontes

- Vercel: [Python](https://vercel.com/docs/functions/runtimes/python), [Fluid compute](https://vercel.com/docs/fluid-compute), [cobrança](https://vercel.com/docs/functions/usage-and-pricing), [plano Hobby](https://vercel.com/docs/plans/hobby), [limites do Schedules](https://vercel.com/docs/schedules/limits), [cache](https://vercel.com/docs/caching/cdn-cache), [chave do cache](https://vercel.com/docs/caching/cdn-cache/purge), [scale to one](https://vercel.com/blog/scale-to-one-how-fluid-solves-cold-starts)
- Neon: [demora para conectar](https://neon.com/docs/connect/connection-latency), [limites do grátis](https://neon.com/faqs/free-plan-limits-and-quotas), [driver HTTP](https://neon.com/docs/serverless/serverless-driver)

## No ar, depois de publicar (29/12/2026)

Medido deste PC com `curl`, na busca de regras, que não usa o banco. O total inclui a viagem pela internet.

| Quando | Total | No nosso código |
|---|---|---|
| Depois de muito tempo parado (09:54) | 1,98 s | 9 ms |
| Acordado, na madrugada | 0,28 a 0,30 s | 0 a 9 ms |
| Acordado, às 10:20 e 10:29 | 0,41 a 0,46 s | 0 a 9 ms |

Quando o bot acorda, quase toda a espera é do Vercel ligando o servidor, e não da busca.
