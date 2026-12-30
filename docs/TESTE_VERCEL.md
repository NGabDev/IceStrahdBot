# Teste do /regras no Vercel

Feito em 28/12/2026 com o próprio IceStrahdBot. **Passou:** o limite do Discord é 3 segundos.

| | Dormindo (15 min parado) | Acordado |
|---|---|---|
| Autofill no Discord | 1,83 s | 0,11 s |
| Resposta no Discord | não medida | 0,09 a 0,19 s |
| Página | 1,58 a 1,78 s | 0,3 s |

O tempo do Discord conta desde que ele criou o pedido. Foi uma medida só dormindo no Discord e três na página.

## Como está montado
- Projeto `ice-strahd-bot` no Vercel, plano Hobby. Ramo de produção: `main`. Região `iad1`.
- Variáveis: `DISCORD_PUBLIC_KEY`, `DISCORD_TOKEN` e as do banco Neon. Só o Mestre coloca tokens.
- No Discord, **Interactions Endpoint URL** aponta para `https://ice-strahd-bot.vercel.app/api`.
- Os comandos já estavam registrados pelo bot do PC. A página pública não registra nada, de propósito.

## Ramos
- `main`: o que está no ar. Cada envio publica o site.
- `develop`: onde as mudanças se juntam e são testadas.
- Ramo de trabalho: sai do `develop`, volta para ele e é apagado.
- O ramo `teste-vercel`, citado em anotações antigas, virou o `main` em 29/12/2026.

## Voltar para o bot do PC
Apague o **Interactions Endpoint URL** no Discord Developer Portal, salve e ligue o bot no PC.

## No PC
- Motor: `python testes/extras/nuvem_local.py`
- Página: na pasta `web`, `npm install` e `npm run dev`

O que ainda não existe: login, uso do banco, fichas, combate e os outros comandos.

## Todos os comandos, com banco (28/12)

- `icebot/nuvem.py` entrega cada pedido do Discord aos mesmos comandos do `bot.py`. Só mudam a saída da resposta e o lugar dos dados.
- `icebot/banco.py` guarda cada arquivo da mesa numa linha do Postgres, com o número da versão. Quem partiu de uma versão velha não grava, e o jogador lê "tente de novo".
- O autofill de `/regra` e `/regras` não toca no banco.
- A primeira resposta volta no próprio pedido. Só sai pela rede quando o comando avisa que vai demorar ou manda uma segunda mensagem.
- O painel do combate é montado de novo a cada clique, porque quem recebe o clique pode ser outra cópia do bot. Por isso os botões e a janela têm nomes fixos.
- `python ferramentas/copiar_mesa.py` leva os dados do PC ao banco, sem trocar o que já está lá. Com `--guardar pasta`, baixa uma cópia de segurança.
- Medido no Discord, acordado: `/rolar` 151 ms, `/combate` 113 ms, `/mestre fichas` 220 ms. Ler o banco leva de 2 a 15 ms.

## Mesa do Mestre no navegador

- `/mestre painel`, no Discord, manda um link que só o Mestre vê. Ele vale 5 minutos e abre a mesa já dentro; o navegador fica lembrado por 30 dias.
- A chave vai depois do `#`, que o navegador não manda ao servidor. A sessão fica num cookie que a página não consegue ler. Trocar o token do bot encerra todas as sessões.
- A tela é React (`web/src/mesa`). O servidor é o mesmo painel do PC (`icebot/painel.py`), que no Vercel só escuta dentro da própria cópia; quem confere a sessão é `icebot/nuvem.py`.
- A tela relê a mesa a cada 10 segundos, só quando está à vista e alguém mexeu nela nos últimos 5 minutos: assim o banco grátis pode dormir.
- Para experimentar sem dados reais: `npm run build --prefix web` e `python testes/extras/nuvem_local.py`.
- Comando novo no bot? Rode `python ferramentas/registrar_comandos.py` no PC, para o Discord mostrar.
