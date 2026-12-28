# Teste do /regras no Vercel

Serve para medir se o Vercel responde a tempo. Usa um **bot de teste**: o bot da mesa não muda.

**Nunca use aqui o bot da mesa.** Ao colocar o endereço do Vercel nele, o Discord para de mandar os comandos para o bot do PC.

## 1. Bot de teste
1. Em https://discord.com/developers/applications, crie um aplicativo, por exemplo `IceStrahdTeste`.
2. Em **General Information**, copie a **Public Key**.
3. Em **Bot**, clique em **Reset Token** e copie o token. Ele é uma senha: cole só no Vercel.
4. Em **OAuth2**, marque `applications.commands`, abra o endereço gerado e adicione ao servidor.

## 2. Vercel
1. Entre em https://vercel.com com o GitHub, no plano Hobby (grátis, só para uso pessoal).
2. **Add New > Project** e importe `IceStrahdBot`.
3. Em **Settings > Environment Variables**, crie para todos os ambientes:
   - `DISCORD_PUBLIC_KEY`: a Public Key do bot de teste
   - `DISCORD_TOKEN`: o token do bot de teste
4. Publique o ramo `teste-vercel`. Em **Settings > Git**, ele pode ser o ramo de produção durante o teste.
   O endereço de um ramo que não é o de produção pode pedir login do Vercel, e aí o Discord não entra.

## 3. Ligar os dois
1. Abra o endereço do projeto e clique em **Registrar comandos no bot de teste**.
2. No Discord Developer Portal, em **General Information > Interactions Endpoint URL**, cole `https://SEU-PROJETO.vercel.app/api` e salve.
   O Discord testa na hora. Se recusar, confira a Public Key e publique de novo.

## 4. Medir
1. Deixe parado por uns 20 minutos, para o servidor dormir.
2. No Discord, digite `/regras` e umas letras. A lista apareceu?
3. Mande o comando. O rodapé mostra o tempo da resposta e o da última lista, e se o servidor estava dormindo.
4. Repita acordado, e depois dormindo de novo, umas 5 vezes.

O tempo conta desde que o Discord criou o pedido. O limite do Discord é 3 segundos.

- **Lista dormindo sempre abaixo de uns 2 segundos:** dá para passar o resto.
- **Perto de 3 segundos ou lista vazia:** o Vercel não serve para o autofill.

## No PC
- Motor: `python testes/extras/nuvem_local.py`
- Página: na pasta `web`, `npm install` e `npm run dev`

O que ainda não existe: login, banco de dados, fichas, combate e os outros comandos.
