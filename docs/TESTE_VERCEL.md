# Teste do /regras no Vercel

Feito em 28/12/2026 com o próprio IceStrahdBot. **Passou:** o limite do Discord é 3 segundos.

| | Dormindo (15 min parado) | Acordado |
|---|---|---|
| Autofill no Discord | 1,83 s | 0,11 s |
| Resposta no Discord | não medida | 0,09 a 0,19 s |
| Página | 1,58 a 1,78 s | 0,3 s |

O tempo do Discord conta desde que ele criou o pedido. Foi uma medida só dormindo no Discord e três na página.

## Como está montado
- Projeto `ice-strahd-bot` no Vercel, plano Hobby. Ramo de produção: `teste-vercel`. Região `iad1`.
- Variáveis: `DISCORD_PUBLIC_KEY`, `DISCORD_TOKEN` e as do banco Neon. Só o Mestre coloca tokens.
- No Discord, **Interactions Endpoint URL** aponta para `https://ice-strahd-bot.vercel.app/api`.
- Os comandos já estavam registrados pelo bot do PC. A página pública não registra nada, de propósito.

## Voltar para o bot do PC
Apague o **Interactions Endpoint URL** no Discord Developer Portal, salve e ligue o bot no PC.

## No PC
- Motor: `python testes/extras/nuvem_local.py`
- Página: na pasta `web`, `npm install` e `npm run dev`

O que ainda não existe: login, uso do banco, fichas, combate e os outros comandos.
