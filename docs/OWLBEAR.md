# A ordem do combate dentro do Owlbear

Uma janelinha no Owlbear Rodeo mostra a todos **de quem é a vez**, quem vem **depois**, a **rodada** e a **ordem**. Ela só mostra: não rola dado, não passa a vez e não muda nada no bot. Usar é opcional: sem ela, o Discord e a Mesa funcionam igual.

## Instalar (só o Mestre, uma vez)

Você vai precisar de duas coisas: o **link da extensão** e o **código da sala**. As duas estão na Mesa do Mestre, em **Sessão > Owlbear**, cada uma com o botão **Copiar**.

1. Entre no [Owlbear Rodeo](https://www.owlbear.rodeo) com a sua conta e abra o seu **perfil**.
2. Escolha **Add Extension** e cole o link da extensão: `https://ice-strahd-bot.vercel.app/owlbear/manifest.json`.
3. Entre na sala do jogo, abra o menu das extensões e ligue **Ordem do combate**. Aparece um botão novo, com o desenho de uma seta e três traços.
4. Clique nele. A janelinha pede o código: cole e clique em **Ligar**.
5. Pronto quando aparecer **"Nenhum combate agora"**.

Os jogadores não instalam nada e não precisam do código. Eles só clicam no botão da seta.

O código também sai no Discord, com `/mestre owlbear`: só você vê a resposta. Ele vale 180 dias.

**Teste antes da sessão:** monte um combate com um monstro qualquer, role a iniciativa, olhe a janelinha e encerre. Faça isso sem os jogadores na sala, porque eles também veriam.

## O que cada um vê

| Momento | Jogador | Mestre |
|---|---|---|
| Sala ainda sem código | "O Mestre precisa ligar a sala" | O campo para colar o código |
| Sem combate, ou antes da iniciativa | "Nenhum combate agora" | O mesmo |
| Iniciativa rolada | A ordem | O mesmo |
| Combate | Quem joga, em letra grande; "Depois: Fulano"; a rodada; a ordem | O mesmo |

A janelinha se atualiza a cada 5 segundos. Sem combate, ou com 10 minutos sem nada mudar, ela olha a cada 20 segundos. Só para depois de 2 horas sem nada mudar e sem ninguém passar o mouse, para não gastar o banco grátis. **Para acordar, basta passar o mouse nela**, tocar em **Atualizar** ou fechar e abrir.

## O que nunca aparece

- Vida, CA, condições, anotações, número da iniciativa e bônus.
- O nome verdadeiro de um monstro disfarçado: em `Vulto = vampiro`, aparece só **Vulto**.
- Que alguém caiu. Quem caiu continua na lista, sem marca nenhuma, e a vez pula, como no Discord.

**Cuidado com três coisas:**

- O disfarce é por sua conta. Se você escrever só `vampiro`, aparece "vampiro".
- A ordem aparece lá assim que a iniciativa é rolada, **mesmo com as rolagens da Mesa em "Só aqui"**.
- Monstro que entra no meio da luta aparece na hora. Para uma emboscada, só adicione quando ela acontecer.

O código fica guardado na sala do Owlbear, e um jogador curioso consegue achar. Não faz mal: ele mostra só o que está na janelinha e **não abre a Mesa do Mestre**.

## Se algo cair

| O que você vê | O que fazer |
|---|---|
| "Sem conexão. Última atualização há…" | Nada. A última ordem continua na tela, e ela tenta de novo sozinha |
| "Abrindo…" por alguns segundos | Nada. O bot estava dormindo |
| "Pausado" | Passe o mouse ou toque em **Atualizar** |
| "Cole o código novo" (Mestre) | O código foi trocado ou venceu. Copie o atual em **Sessão > Owlbear** e cole |
| "O Mestre precisa ligar a sala" (jogador) | Avise o Mestre |
| "O Owlbear não respondeu" | Feche e abra a janelinha. Se não adiantar, recarregue a página |
| O Owlbear inteiro fora do ar | Siga pelo Discord e pela Mesa: o combate está lá, inteiro |

A janelinha nunca grava nada no bot. Nenhuma queda dela estraga o combate.

**Cancelar o código:** em **Sessão > Owlbear**, use **Trocar código** (ou `/mestre owlbear` com **trocar**). O antigo para de valer em poucos segundos. Depois, cole o novo no Owlbear.

---

# Owlbear, Discord e Mesa na mesma sessão

**Cada lugar tem um trabalho.** Se você está fazendo a mesma coisa em dois deles, pode parar em um.

| Lugar | Serve para | Quem mexe |
|---|---|---|
| **Owlbear** | Mapa, peças e a janelinha da ordem | Todos movem as peças; ninguém rola dado aqui |
| **Discord** | Conversar por voz e rolar. `/ficha` ataca, testa e usa magia | Jogadores |
| **Mesa do Mestre** | Montar a luta, rolar pelos monstros, tirar vida, passar a vez, anotar | Só o Mestre |
| **Ice5e** | A ficha de verdade | Cada jogador, na dele |

## Antes (Mestre, 10 minutos)

1. No Owlbear, deixe a cena pronta.
2. No Discord, use `/mestre painel` e abra o link: é a Mesa.
3. Na Mesa, em **Rolagens**, escolha o canal da mesa. Sem isso, os jogadores não veem as suas rolagens nem o aviso da vez no Discord.
4. Em **Fichas**, busque todas no Ice5e.
5. Se quiser, deixe os monstros da noite guardados num grupo, em **Monstros**. **Não role a iniciativa antes da hora.**

**Jogadores:** abram o Discord e a sala do Owlbear. No Owlbear, cliquem no botão da seta e deixem a janelinha aberta.

## Durante o combate

| Passo | Mestre | Jogador |
|---|---|---|
| Começar | Na Mesa: **Montar combate**, monstros, iniciativa. O bot rola por todos | Espera; não precisa rolar iniciativa |
| Na vez do jogador | Diz o nome em voz alta | Move a peça no Owlbear e rola no Discord, com `/ficha` |
| Alguém se feriu | Tira a vida na Mesa | Diz quanto de dano causou, se o Mestre não viu |
| Na vez do monstro | Rola e aplica o dano na Mesa; move a peça | Pensa na próxima jogada: o nome dele pode estar em "Depois" |
| Fim da vez | **Próximo turno**, na Mesa. O Discord e a janelinha mudam sozinhos | Diz "terminei" |

**Não faça em dobro:**
- Não use o rastreador de iniciativa nem os dados do próprio Owlbear.
- Não passe a vez na Mesa e também pelo `/combate`: escolha um. A Mesa é mais completa.
- Não escreva a vida dos monstros nas peças do Owlbear: os jogadores conseguem ler.

## Depois

1. **Mestre:** encerre o combate na Mesa. A vida e as condições dos personagens ficam guardadas para a próxima luta.
2. **Jogadores:** passem para o Ice5e a vida, os espaços de magia gastos e os itens novos. **Só depois** usem `/ficha` > **Ficha** > **Atualizar**: a ficha que chega vale por cima do que o bot anotou.
3. **Mestre:** em **Sessão**, anote o que aconteceu e com quem ficou cada item.

---

# Para quem cuida do bot

- **Depois de publicar**, uma vez: `python ferramentas/registrar_comandos.py`, para o `/mestre owlbear` aparecer no Discord.
- **Conferir no ar**, com `curl -I`: `/`, `/mesa.html`, `/owlbear`, `/api` e um arquivo de `/assets/` respondem `frame-ancestors 'none'`. Só `/owlbear/index.html` responde `frame-ancestors https://www.owlbear.rodeo`. `/owlbear/manifest.json` precisa trazer `Access-Control-Allow-Origin: *`.
- **Conferir o cache:** `curl -I` duas vezes seguidas em `/api?sala=<código>`. Na segunda, `x-vercel-cache: HIT`.
- **Se a janelinha ficar em branco na sala de verdade:** abra o console do navegador (F12). Se o erro falar em `frame-ancestors`, some só o endereço que ele citar à regra `/owlbear/(.*)` do `vercel.json`. Nunca use `*`.
- **Onde está cada coisa:** o que pode sair, em `icebot/sala.py`; o código e a rota, em `icebot/nuvem.py`; a página, em `web/owlbear/` e `web/src/owlbear/`; o manifesto e os ícones, em `web/public/owlbear/`.
- **Testar no PC:** `testes/extras/owlbear.mjs`, com um Owlbear de mentira (ver `COMO_TESTAR.md`).
