# Pesquisa técnica: Owlbear, extensões e Discord

Feita em 29/12/2026. Nada foi publicado nem criado; só este arquivo.

**Como ler as marcas**
- **[lido]**: abri a fonte e conferi.
- **[busca]**: página oficial que só vi pelo resumo da busca. O site `docs.owlbear.rodeo` recusou a leitura automática (erro 403, tela "Security Check") e eu não contornei. Antes de programar, abra esses links no navegador e confirme.
- **[código]**: conferi no código oficial ou instalado, não num texto de documentação.
- **[conclusão]**: raciocínio meu a partir do que está confirmado.

## O que decidir primeiro

1. Fazer a extensão como **página só de leitura**, em `/owlbear/`, com um código de sala. Ela mostra nomes, de quem é a vez, quem vem depois e a rodada.
2. Tratar tudo o que for guardado no Owlbear como **visível para os jogadores**. Nada do Mestre entra lá.
3. Liberar o iframe **só** em `/owlbear/`. O resto do site continua com `frame-ancestors 'none'`.
4. Antes de trocar os painéis do Discord para Components V2, corrigir `Saida.entregar` em `icebot/nuvem.py`: hoje ela apaga a marca que o V2 exige (seção C).

---

## A. Owlbear Rodeo

### Confirmado

**Manifesto**
- Campos: `name` (até 45 letras), `version`, `manifest_version`, `description` (até 128), `icon`, `author`, `homepage_url`, `action`, `background_url`, `permissions`. [busca: [Manifest](https://docs.owlbear.rodeo/extensions/reference/manifest/)]
- `action` tem `title`, `icon`, `popover` (a página que abre), `width` e `height`. O rastreador oficial usa `manifest_version: 1` e caminhos a partir da raiz do site, como `/icon.svg`. [lido: [manifesto oficial](https://github.com/owlbear-rodeo/initiative-tracker/blob/main/public/manifest.json)]
- `permissions` trata de recursos do navegador, como área de transferência, câmera e microfone. Não é permissão sobre dados da sala. [busca: [Manifest](https://docs.owlbear.rodeo/extensions/reference/manifest/)]

**Partes de uma extensão**
- *Action*: ícone que abre um popover. O código pode mudar tamanho, ícone, título e selo, e saber se está aberto (`onOpenChange`). [código: [SDK 3.1.0](https://www.npmjs.com/package/@owlbear-rodeo/sdk)]
- *Popover* e *modal*: outras páginas abertas pela extensão. [código: SDK]
- *Context menu*: item no menu de um token, com filtro por papel (`GM` ou `PLAYER`), permissão e camada. Pode embutir uma página. [código: SDK]
- *Background*: `background_url` carrega uma página como script de fundo. [busca: [Manifest](https://docs.owlbear.rodeo/extensions/reference/manifest/)]

**Como a página é carregada**
- Dentro de um iframe. O SDK conversa com `window.parent` por `postMessage` e só aceita mensagens da origem informada no parâmetro `obrref` do endereço, que traz a origem e o número da sala. [código: [SDK](https://github.com/owlbear-rodeo/sdk)]
- A origem usada nos exemplos oficiais de CORS é `https://www.owlbear.rodeo`. O guia diz que o CORS muitas vezes nem é preciso; se houver erro, manda responder `Access-Control-Allow-Origin` com essa origem ou `*`. [busca: [Hosting your Extension](https://docs.owlbear.rodeo/extensions/tutorial-sharing-your-extension/hosting-your-extension/), [Create Your Site](https://docs.owlbear.rodeo/extensions/tutorial-hello-world/create-your-site/)]
- `frame-ancestors` confere **todas** as páginas em volta, não herda de `default-src`, e `'none'` bloqueia qualquer iframe. [lido: [MDN](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/frame-ancestors)]
- **No projeto:** hoje o site inteiro responde `frame-ancestors 'none'`, então a extensão não abriria. Os arquivos fixos já saem com `Access-Control-Allow-Origin: *`; conferi em `/mesa.html`, no ar. Provavelmente o manifesto não precisa de mais nada. [conclusão]

**Quem abriu é o Mestre?**
- `OBR.player.getRole()` devolve `"GM"` ou `"PLAYER"`; `OBR.player.onChange` avisa se mudar. [código: SDK]
- Isso roda no navegador da pessoa. Serve para **mostrar ou esconder botões**, não para proteger dados: o nosso servidor não tem como conferir esse papel. [conclusão]

**Onde guardar dados**

| Lugar | O que é | Limite |
|---|---|---|
| `OBR.room.metadata` | dados da sala | 16 kB **somando todas as extensões** [busca: [Room](https://docs.owlbear.rodeo/extensions/apis/room/)] |
| `OBR.scene.metadata` | dados da cena | não achei |
| `OBR.scene.items` | tokens e desenhos, cada um com `metadata` | não achei |
| `OBR.player.metadata` | dados de cada pessoa; aparecem em `OBR.party.getPlayers()` | não achei |

- `setMetadata` junta com o que já existe. Use chave com nome próprio, porque o espaço é dividido com outras extensões. [busca: [Room](https://docs.owlbear.rodeo/extensions/apis/room/), [Metadata](https://docs.owlbear.rodeo/extensions/reference/metadata/)]
- **Os jogadores conseguem ler?** Considere que sim. O rastreador oficial recebe os itens ocultos também no navegador do jogador e só deixa de desenhá-los na tela. [código: [InitiativeListItem.tsx](https://github.com/owlbear-rodeo/initiative-tracker/blob/main/src/InitiativeListItem.tsx)] O SDK não tem nenhuma opção de "só o Mestre lê".
- **No projeto:** nome verdadeiro, PV de monstro e nota do Mestre não podem ir para um token, nem com o token oculto.

**Segredo só do Mestre**
- Não achei um lugar secreto no SDK. O seguro é o segredo ficar no nosso servidor e só sair com login. O cookie da Mesa é `SameSite=Strict`, que não vai em pedidos vindos de outro site [lido: [MDN](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie)]. Por isso a sessão do Mestre não funciona dentro do Owlbear, e é bom que fique assim.

**Mensagens, avisos e tema**
- `OBR.broadcast.sendMessage(canal, dados, {destination})` aceita `REMOTE`, `LOCAL` ou `ALL`. [código: SDK; lido: [versões do SDK](https://github.com/owlbear-rodeo/sdk/releases)]
- `OBR.notification.show(texto, tipo)` tem os tipos `DEFAULT`, `ERROR`, `INFO`, `SUCCESS` e `WARNING`. [código: SDK]
- `OBR.theme.getTheme()` e `onChange` dão claro ou escuro e as cores. [código: SDK]

**Instalar a nossa**
- No perfil do Owlbear: **Add Extension** e colar o link do `manifest.json`. Depois, ligar na sala pelo menu de extensões. [lido: [guia](https://extensions.owlbear.rodeo/guide); busca: [Install Your Extension](https://docs.owlbear.rodeo/extensions/tutorial-hello-world/install-your-extension/)]
- Não precisa entrar na loja: a loja é uma lista separada. [lido: [repositório da loja](https://github.com/owlbear-rodeo/extensions)]

**Testar sem conta**
- Sem conta dá para entrar na sala de outra pessoa, mas não criar salas, cenas ou imagens. [busca: [Rooms](https://docs.owlbear.rodeo/docs/rooms/), [Getting Started](https://docs.owlbear.rodeo/docs/getting-started/)] Como a instalação é pelo perfil, o teste real precisa da conta do Mestre. [conclusão]
- No PC dá para testar quase tudo: fora do Owlbear, `OBR.isAvailable` é falso e a página pode mostrar dados de exemplo. Uma página "de mentira" também pode fazer o papel do Owlbear, porque o protocolo é só `obrref` e `postMessage`. [código: SDK; conclusão]

**Criar cenas prontas**
- Existe: `OBR.assets.uploadScenes(cenas, disableShowScenes)`. A cena é montada com `buildSceneUpload()`: nome, grade, névoa, itens, mapa de base e miniatura. [código: SDK; busca: [SceneUploadBuilder](https://docs.owlbear.rodeo/extensions/reference/builders/scene-upload/)]
- O envio abre uma janela para a pessoa **escolher a pasta**. Baixar uma cena também passa por uma janela de escolha. [busca: [Assets](https://docs.owlbear.rodeo/extensions/apis/assets/)] Ou seja, não é 100% automático.
- A extensão oficial Prefabs usa essa chamada. [código: [Prefabs](https://github.com/owlbear-rodeo/prefabs/blob/main/src/App.tsx)]
- Com uma cena aberta, dá para pôr, mudar e apagar itens (`OBR.scene.items`). [código: SDK]
- **O SDK 3.1.0 não tem função para:** trocar a cena aberta, listar as cenas guardadas sem a janela, apagar cenas, criar sala ou instalar extensão. [código: SDK]
- **No projeto:** um botão "enviar esta cena para o meu Owlbear" é possível. O Mestre ainda escolhe a pasta e abre a cena.

### Não consegui confirmar
- Tamanho máximo e ritmo permitido do `broadcast`; limites de `scene`, `items` e `player` metadata.
- Uma frase oficial dizendo que os jogadores leem metadata. A conclusão vem do código.
- Se um jogador comum pode **gravar** em `room.metadata`. Por segurança, considere que pode.
- Se a página do popover continua viva depois de fechada, e se o script de fundo roda para todos.
- Se o iframe exige algum cabeçalho além de `frame-ancestors`, e se `https://www.owlbear.rodeo` é a única página em volta. O primeiro teste real responde.

---

## B. Extensões que já existem

| Extensão | O que faz | Código e licença | O que aprender |
|---|---|---|---|
| [Initiative Tracker](https://github.com/owlbear-rodeo/initiative-tracker) (oficial) | Ordem simples, com botão de próximo; o Mestre põe o token pelo menu | Aberto, GPL-3.0 [lido] | Popover de 250 px que cresce com a lista |
| [Pretty Sordid](https://github.com/SeamusFinlayson/initiative-tracker) | O oficial com imagem do token, ordenar, rodada e modo caixinha | Aberto, GPL-3.0 [lido] | Rodada e retrato ajudam a achar a vez |
| [Game Master's Grimoire](https://github.com/kamejosh/owlbear-hp-tracker), antigo HP Tracker | Iniciativa, PV, condições, fichas, grupo e tesouro | Aberto, texto de licença do tipo MIT [lido] | Dados em conta própria; anuncia que o oculto "nunca chega" à tela do jogador |
| [Owl Trackers](https://github.com/SeamusFinlayson/owl-trackers) | Até 12 contadores por token; aceita `-7` e `+7` | Aberto; o LEIA-ME diz GPL-3.0, mas não há arquivo de licença [lido] | Digitar `-7` direto no campo |
| [Clash!](https://www.battle-system.com/owlbear/clash-docs/store.md) | Combate completo, fichas, dados e registro no Discord | Não achei código nem licença | Lista configurável, de simples a completa |
| [Beholder-VTT](https://github.com/Trayama/Beholder-VTT) | "Extensão modular de RPG" | Código visível, **sem licença** | Nada a copiar. Não sei se é o "Beholder" que vocês tinham em mente |

- **Licença:** GPL-3.0 obriga quem distribui um programa derivado a abrir o código com a mesma licença ([texto](https://www.gnu.org/licenses/gpl-3.0.html), não relido nesta pesquisa). Olhem as ideias e escrevam o nosso do zero. O [SDK](https://www.npmjs.com/package/@owlbear-rodeo/sdk) é MIT e pode ser usado. [lido]
- **Por que fazer a nossa:** as três primeiras guardam a ordem no Owlbear ou em conta própria. O Mestre teria de repetir o que já fez no bot. A nossa só **mostra** o que o bot já sabe. [conclusão]

---

## C. Discord

### Confirmado na documentação

**Components V2** [lido: [Component Reference](https://docs.discord.com/developers/components/reference)]
- Liga com a marca `IS_COMPONENTS_V2` (`1 << 15`). Depois de enviada, **não sai mais** daquela mensagem.
- Com ela, `content`, `embeds`, `poll` e `stickers` deixam de funcionar. Anexo só aparece se um componente mostrar.

| Item | Limite |
|---|---|
| Componentes por mensagem, contando os de dentro | 40 |
| Texto somado de todos os Text Display | 4000 letras |
| Botões por linha (Action Row) | 5 |
| Textos numa Section | 1 a 3, mais 1 acessório |
| Opções do select | 25; rótulo, valor e descrição de 100 letras cada |
| Texto do botão | 80 letras |
| `custom_id` | 1 a 100 letras, sem repetir na mensagem |
| Mensagem antiga (sem V2) | 5 linhas |

- **Novidade de 17/12/2026:** Overflow Menu (até 8 ações), Collapsible e Color Picker. [lido: [Change Log](https://docs.discord.com/developers/change-log)] O discord.py 2.7.1 instalado não tem classes para eles.

**Janela (modal)** [lido: [Component Reference](https://docs.discord.com/developers/components/reference), [Interactions](https://docs.discord.com/developers/interactions/receiving-and-responding)]
- De 1 a 5 componentes; título até 45 letras.
- Cada campo vai num **Label** (rótulo até 45, descrição até 100). Aceita texto, todos os selects, envio de arquivo, escolha única (2 a 10 opções) e caixinhas (1 a 10).
- Text Input dentro de Action Row está obsoleto.
- Uma janela não pode abrir outra janela.

**Tempos** [lido: [Interactions](https://docs.discord.com/developers/interactions/receiving-and-responding)]
- A primeira resposta tem de sair em **3 segundos**; depois disso o token deixa de valer.
- Respondido a tempo, o token vale **15 minutos** para editar e mandar mais mensagens.
- Um clique pode ser respondido com `UPDATE_MESSAGE` (tipo 7), que edita a mensagem do botão. Cada clique é uma interação nova, com token novo; é assim que o painel particular do `/combate` já funciona aqui. [conclusão, com o código do projeto]
- O aviso "pensando…" (tipo 5) só aceita a marca de mensagem particular. O V2 tem de entrar **ao editar a resposta original**.

### discord.py instalado: 2.7.1 [código e teste local]

| Recurso | Desde | Observação |
|---|---|---|
| `LayoutView`, `Container`, `Section`, `ActionRow`, `TextDisplay`, `Label` | 2.6 | Põe a marca V2 sozinho |
| `RadioGroup`, `CheckboxGroup`, `Checkbox`, `FileUpload` | 2.7 | Para janelas |
| `DynamicItem` | 2.4 | Lê dados de dentro do `custom_id` |

- `View` comum recusa peças V2. `LayoutView` recusa mais de 40 componentes.
- A biblioteca **não** recusa texto acima de 4000 letras, nem embed junto com V2. O erro só viria do Discord; `content_length()` mede o texto.
- Para trocar uma mensagem de embed por V2 é preciso mandar `content=None, embed=None` na edição.

### O que muda no projeto
1. **`Saida.entregar` apaga `flags` ao editar.** Com o bot dormindo, um painel V2 chegaria sem a marca e deve ser recusado. Manter o bit `1 << 15`. Teste primeiro.
2. **`Mesa._painel` procura o botão em `painel.children`.** Num `LayoutView`, os botões ficam dentro do Container; no teste, `children` só trouxe o Container. Usar `walk_children()`.
3. **`DynamicItem` não funciona sozinho no Vercel.** Quem o aciona no discord.py é o caminho normal da biblioteca, e `nuvem.py` escolhe o botão por conta própria. É mais simples ler um `custom_id` curto, como `c:dano:<nº>`.
4. **Um monstro por Section gasta 3 dos 40** (Section, texto e botão). Cabem uns 10 por mensagem; o combate aceita 20 grupos. Usar um select com até 25 opções e botões só para o escolhido.
5. **`requirements.txt` aceita `discord.py>=2.4`.** Quem usar V2 deve subir para `>=2.7,<3`.
6. O `custom_id` vem do cliente. Conferir sempre quem clicou, como já se faz com `manage_guild`, e nunca pôr segredo nele.

### Não consegui confirmar
- Uma frase dizendo por quanto tempo uma mensagem particular pode ser editada por botão.
- O comportamento real do V2 no Discord: não mandei nenhuma mensagem de teste.

---

## D. Arquitetura: "ordem e de quem é a vez" dentro do Owlbear

```
Mesa do Mestre / Discord ──grava──> Neon
                                      │
jogadores no Owlbear ──> /owlbear/index.html (iframe, só leitura)
                              │ GET /api?sala=<código>, a cada 5 s
                              ▼
                       cache do Vercel (4 s) ──> função ──> Neon
```

### Peças
- `web/public/owlbear/manifest.json` e o ícone, fixos.
- `web/owlbear/index.html`: página nova no `vite.config.js`. **Sem** nada importado de `web/src/mesa`.
- `GET /api?sala=<código>` em `api/index.py`: só leitura. Não existe rota de escrita.
- Um comando do Mestre no Discord que mostra o código, só para ele, e outro que troca o código.

```json
{
  "name": "Ordem do combate",
  "version": "1.0.0",
  "manifest_version": 1,
  "action": { "title": "Ordem do combate", "icon": "/owlbear/icone.svg",
              "popover": "/owlbear/index.html", "width": 280, "height": 320 }
}
```

### Código de sala
- Usar `assinar("sala", 180 dias)`, que já existe: 256 bits, impossível de adivinhar. `vale("sala", código)` recusa código falso **sem consultar o banco**. Exceção: quando o Vercel liga uma cópia nova, `aquecer()` em `api/index.py` já abre o banco, seja qual for o pedido.
- Guardar o código atual em `dados/sala.json` e aceitar só ele. Assim dá para cancelar sem trocar o token do bot. É preciso incluir `sala` na expressão `CAMINHO` de `nuvem.py`.
- O tipo `sala` não abre a Mesa: o selo depende do tipo. Escrever um teste que prove isso.
- O Mestre cola o código uma vez no popover, e ele vai para `OBR.room.metadata`. Os jogadores podem vê-lo; tudo bem, porque ele só mostra o que a mesa já pode ver.
- Código errado, vencido ou trocado recebe a mesma resposta: 404 "Sala não encontrada".

### O que pode sair
```json
{"aberto": true, "rodada": 3, "vez": 1, "depois": 2, "ordem": ["Nome A", "Vulto", "Nome B"], "mudou_ha": 42}
```
- Montar a resposta **campo por campo**, numa função própria. Nunca pegar o `estado` da Mesa e apagar coisas dele.
- Fica de fora: PV, CA, condições, bônus, total da iniciativa, `de` (nome verdadeiro), `quem` (chave interna), notas, desfazer, fichas e nomes do Discord.
- O nome do monstro é o campo `nome`, o mesmo que o bot já mostra no canal. **O disfarce depende do Mestre:** em `Vulto = vampiro` sai "Vulto"; se ele escrever só `vampiro`, sai "vampiro".
- Antes de rolar a iniciativa: `{"aberto": false}`, para não revelar quem vai entrar.
- Não mandar "caiu". Dizer que alguém está com 0 PV já é informação de PV. Mesmo assim, `vez` e `depois` pulam quem caiu, como já acontece no Discord.
- Teste obrigatório: um combate com disfarce, PV e notas; o texto da resposta não pode conter nenhum desses valores.

### `frame-ancestors` sem afrouxar a Mesa
Trocar a regra única por duas que **não se cruzam**:

| `source` | `frame-ancestors` |
|---|---|
| `/owlbear/:arquivo*` | `https://www.owlbear.rodeo` |
| `/:path((?!owlbear/).*)` | `'none'`, como hoje |

- O resto da política fica igual nas duas. A página busca só `'self'`, então `connect-src 'self'` basta.
- O formato "tudo menos este caminho" aparece na [documentação do vercel.json](https://vercel.com/docs/project-configuration/vercel-json), em redirecionamentos e reescritas. [lido] Usá-lo em `headers` é conclusão minha.
- **Não confirmei** qual regra vence quando duas definem o mesmo cabeçalho. Por isso elas não devem se cruzar.
- Conferir depois de publicar, com `curl -I`: `/`, `/mesa.html`, `/api` e `/assets/…` têm de responder `'none'`; só `/owlbear/index.html` responde com o Owlbear. Nunca usar `*`.
- Se o iframe não abrir, ler o erro no console e acrescentar só a origem que ele citar.

### De quanto em quanto tempo reler

**Limites grátis** [lido: [Neon](https://neon.com/docs/introduction/plans), [Vercel Hobby](https://vercel.com/docs/plans/hobby)]
- Neon: 100 CU-horas por mês; dorme depois de 5 minutos sem consulta, e isso não pode ser mudado.
- Vercel: 1 milhão de pedidos e 1 milhão de execuções por mês, com 4 horas de CPU.

**Contas** [conclusão, com o banco no tamanho de 0,25 CU]
- Sessão de 4 horas com o banco acordado: 1 CU-hora. Tranquilo.
- Uma aba esquecida o mês todo: 0,25 × 24 × 30 = **180 CU-horas**. Passa do limite. O perigo é a aba esquecida, não o jogo.
- 6 pessoas, a cada 5 segundos, por 4 horas: 17.280 pedidos. O cache junta quase todos.

**Regra**
- A cada **5 segundos**, com a página visível e o combate aberto.
- Combate fechado, ou `mudou_ha` acima de **10 minutos**: **parar**. Mostrar "Pausado" e o botão "Atualizar". Voltar também ao reabrir o popover ou mostrar a aba.
- Não basta ler mais devagar: qualquer intervalo menor que 5 minutos mantém o banco acordado.
- Cache de 4 segundos no Vercel, com `Vercel-CDN-Cache-Control: max-age=4`. O endereço inteiro, com o código, entra na chave do cache. [lido: [chave do cache](https://vercel.com/docs/caching/cdn-cache/purge)]
- **Atenção:** `mandar()` põe `Cache-Control: no-store` em tudo, e resposta com `no-store` não entra no cache. [lido: [critérios](https://vercel.com/docs/caching/cdn-cache)] Esta rota precisa **trocar** esse cabeçalho por `max-age=0`, não somar outro.
- Não usar `stale-while-revalidate`: depois de uma pausa, a primeira resposta seria uma vez antiga.
- `mudou_ha` sai da coluna `quando`, que a tabela `arquivos` já tem.

**Por que não mandar tudo por `room.metadata` ou `broadcast`?** Gastaria menos, mas dependeria de o Mestre estar com a extensão aberta, e não confirmei os limites. Fica para depois, se precisar.

### Quando algo cai

| O que caiu | O que a pessoa vê |
|---|---|
| Internet, ou o Vercel responde erro | A última ordem continua, com "Sem conexão. Última atualização há X." Tenta em 5, 10, 20 e 60 s |
| Banco dormindo | A primeira leitura demora um pouco: "Abrindo…" |
| Banco fora do ar | 503, com a mesma tela de sem conexão. Erro não entra no cache |
| Código trocado ou vencido | Mestre: "Cole o código novo". Jogador: "O Mestre precisa ligar a sala" |
| Combate encerrado | "Nenhum combate agora", e para de reler |
| Owlbear fora do ar | Nada muda no Discord nem na Mesa |
| Página aberta fora do Owlbear | "Abra pelo Owlbear"; não trava esperando `OBR.onReady` |

A extensão nunca grava, então nenhuma queda dela estraga o combate.

### Ordem do trabalho, com o teste antes
1. Função que monta a resposta pública, com o teste de vazamento.
2. Código de sala: criar, conferir, trocar; provar que ele não abre a Mesa.
3. Rota, com o cabeçalho de cache certo.
4. `vercel.json` com as duas regras, e um teste que leia o arquivo.
5. Página e manifesto, com um Owlbear de mentira no PC.
6. Publicar, rodar os `curl -I` e testar na sala real. **Precisa da conta do Mestre no Owlbear.**

## O que o Mestre precisa decidir
1. A ordem pode mostrar todos os monstros que já rolaram, como o Discord faz, ou ele quer um "oculto" por monstro? O campo ainda não existe.
2. Quem caiu continua na lista, sem nenhuma marca? É a minha recomendação.
