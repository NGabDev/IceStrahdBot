# Pesquisa: a experiência de quem joga

Pesquisa de 29/12/2026 para a nova `/ficha`. Completa `REFERENCIAS.md` (mesa grande e Owlbear), `DESENHO_FICHA.md` e `DESENHO_VEZ.md`, sem repetir o que já está lá.

## Como ler

- **Ensina** = fato lido na fonte. **Muda** = ideia nossa, não é da fonte.
- As páginas passaram por uma ferramenta que resume. Antes de citar ao pé da letra, abra o link.
- Marcas: 📄 li a página ou o arquivo · 🔎 só o resumo da busca, sem abrir · 🎬 só título e descrição do vídeo, **sem transcrição**.
- Fórum e loja de aplicativos contam a experiência de algumas pessoas, não medem todos os jogadores.
- De projeto no GitHub só aproveitamos ideias. Nenhum código foi copiado; a licença está anotada.

## O que mais se repete

1. **O problema é achar, não calcular.** A queixa comum é rolar a tela atrás da habilidade enquanto a mesa espera.
2. **Quem joga quer tocar no nome e ler o que faz**, antes de usar: magia, condição, CA.
3. **Usos limitados (Fúria, Forma Selvagem) precisam ficar perto do topo.** O desenho da `/ficha` ainda não tem lugar para eles. É a maior falta que encontrei.
4. **As pessoas esquecem o dado extra** até o Mestre dizer o resultado.
5. **O resultado não pode tapar a tela** nem fazer esperar por enfeite.

## 1. Fichas digitais

| Fonte | Ensina | Muda no projeto |
|---|---|---|
| 📄 [Ice5e: regras da casa, ações rápidas e descanso](https://ice5e.com/blog/whats-new-house-rules-quick-actions-spanish) | Atacar, conjurar, descansar e subir de nível estavam espalhados por abas e foram para o topo; o descanso mostra o que volta antes de confirmar. | Confirma os botões do Início e pede prévia no descanso (ideia 9). |
| 📄 [Ice5e: dados que se veem e ouvem](https://ice5e.com/blog/whats-new-dice-you-can-see-and-hear) | 20 natural brilha dourado e 1 natural, vermelho; na vantagem, o dado que não conta fica cinza; som e animação se desligam separados. | Mesmas cores no quadro da mesa, e o dado descartado riscado (ideias 4 e 6). |
| 📄 [Ice5e: novidades por data](https://ice5e.com/changelog) | Em 2026 entraram a descrição da condição onde ela aparece, ajuda nos testes contra a morte, dado descartado riscado, aviso de "sua vez" e o link de dados só de leitura para bots. | Usar os mesmos nomes e sinais do site, para o jogador não aprender duas vezes; conferir a página a cada mês. |
| 📄 [Ice5e: escolhas de nível que não somem](https://ice5e.com/blog/whats-new-level-up-choices-no-longer-disappear) | Dispensar o lembrete de nível fazia a escolha sumir; agora ela espera em "Guardado para depois". | Ao atualizar a ficha, mostrar o que ainda falta escolher (ideia 10). |
| 📄 [Ice5e: ajuda](https://ice5e.com/help) | A ajuda explica o link de dados, mas não tem um tópico só para rolar, descansar ou testar contra a morte. | A explicação de jogo tem de estar no bot; não adianta mandar o jogador à ajuda do site. |
| 📄 [D&D Beyond: retorno sobre o app de jogador, 2020](https://www.dndbeyond.com/forums/d-d-beyond-general/d-d-beyond-feedback/d-d-beyond-mobile-app-feedback/62670-discontinued-mobile-player-app-alpha-feedback?page=15) | Pedem tocar na magia e na condição para ler, ver de onde vem a CA, atalhos por tipo de ação e usos limitados no topo; elogiam rapidez, tema escuro e espaço gasto que apaga. É de uma versão de teste já encerrada. | Base das ideias 2, 3 e 4. Manter `●●○` nos espaços. |
| 📄 [D&D Beyond: temas do fórum do app](https://www.dndbeyond.com/forums/d-d-beyond-general/d-d-beyond-feedback/d-d-beyond-mobile-app-feedback) | Há tópicos sobre texto preto em fundo cinza escuro, falta do botão voltar e lista de magias incompleta. | Testar nos temas claro e escuro; Voltar em toda tela; dizer "página 1 de 2" quando a lista não acabou. |
| 🔎 [D&D Beyond: conversa sobre a ficha refeita](https://www.dndbeyond.com/forums/d-d-beyond-general/d-d-beyond-feedback/19571-mega-thread-character-sheet-revamp-feedback?page=34) | A equipe contou que jogadores novos, em testes, não gostaram de partes que abrem dentro de partes. | No máximo dois níveis abaixo do Início; nada de menu dentro de menu. |
| 📄 [App Store: avaliações do D&D Beyond](https://apps.apple.com/us/app/d-d-beyond/id1501810129) | O elogio é mostrar ao novato qual dado rolar e qual bônus somar; uma queixa é bônus de item próprio que não entra na conta. A página só mostra quatro avaliações. | Dizer sempre qual dado e de onde veio o bônus (ideia 4). |
| 📄 [Roll20: ficha no navegador do celular](https://app.roll20.net/forum/post/12677448/roll20-characters-on-mobile-browsers-feedback-thread) | Ao atacar, o resultado cobre a tela e é difícil de fechar; faltam seções, e há botão escondido no canto direito. | Resultado na mesma tela, curto, com os botões no lugar de sempre. |
| 📄 [Kami: ficha brasileira com site e bot](https://kamiapp.com.br/) | A ficha enviada ao Discord se atualiza quando muda no site. | Mostrar a data da ficha no Início, com `Atualizar` ao lado, porque a nossa não se atualiza sozinha. |
| 🔎 [RPGpédia](https://rpgpedia.com/) | A busca descreve fichas automáticas para vários sistemas, mesa on-line e loja; não achei ficha de D&D 5e. A página não abriu inteira na leitura automática. | Não depender dela nem gastar tempo com integração agora. |

## 2. Bots e painéis de ação

| Fonte | Licença | Ensina | Muda no projeto |
|---|---|---|---|
| 📄 [Avrae: botões do combate, no código](https://github.com/avrae/avrae/blob/HEAD/cogs5e/initiative/buttons.py) | GPL-3.0 | Cada motivo de recusa tem sua frase: combate acabou, personagem saiu, efeito terminou, não é seu. O botão que perdeu o sentido some. | Uma frase por motivo, dizendo o próximo passo, e a tela velha se refaz. |
| 📄 [Avrae: como se descreve um botão](https://avrae.readthedocs.io/en/latest/automation_ref.html) | GPL-3.0 | O botão nasce na vez de quem está sob o efeito e pode ter um verbo próprio no resultado. | O quadro fala em ação ("Nome entra em Fúria"), não em nome de comando. |
| 📄 [ApocaBot](https://github.com/apocabot/ApocaBot) | própria, conferir | Ficha só para o dono, rolagem para a mesa; ao usar um movimento, mostra o texto e o que acontece em cada faixa. | Mantém nossa divisão entre particular e mesa; o resultado diz o que fazer em seguida. |
| 📄 [CoC Dice Bot](https://github.com/Asurazpr/coc-dice-bot) | sem licença: só olhar | Mostra os dados que concorreram, numera a jogada e deixa gastar Sorte **depois** do teste, com confirmação particular. | Modelo para somar um dado depois da jogada (ideia 1). |
| 📄 [DnDBot, brasileiro](https://github.com/Gabrieljsa21/DnDBot) | sem licença: só olhar | Vantagem e desvantagem são comandos separados; as escolhas da ficha usam menus. | Reforça vantagem como botão na própria tela, não outro comando. |
| 📄 [Dice Witch](https://github.com/cnharrison/dice-witch) | MIT | Desenha os dados em imagem e guarda a entrega para não repetir a jogada. | Imagem não entra agora: atrasa e pesa no celular. O clique repetido já é ignorado. |
| 📄 [Token Action HUD, do Foundry](https://github.com/Larkinabout/fvtt-token-action-hud-core) | sem licença identificada | Rola direto de uma barra, sem abrir a ficha; outro gesto abre a descrição; cada um arruma os seus grupos. | "Usar" e "Ler" são toques diferentes (ideia 2) e as jogadas recentes ficam à mão (ideia 7). |
| 📄 [Argon Combat HUD, do Foundry](https://github.com/theripper93/enhancedcombathud) | GPL-3.0 | Foi feito, segundo o autor, para facilitar o jogo e ensinar gente nova. O manual não abriu. | Reforça o cartão "Minha vez" como lugar de aprender, não só de rolar. |
| 🔎 [Beyond20 no Discord](https://beyond20.here-for-more.info/discord.html) | GPL-3.0 (a extensão) | Guarda por personagem opções como a Bênção e o tipo de rolagem, e pode mandar rolagem secreta a outro canal. | Bênção dura vários turnos: oferecer "deixar ligada", bem visível, em vez de marcar toda vez (ideia 1). |

## 3. O turno de quem está começando

| Fonte | Ensina | Muda no projeto |
|---|---|---|
| 📄 [D&D para iniciantes: "não entre em pânico"](https://dndforbeginners.substack.com/p/d-and-d-combat-basics-plain-and-simple) | Quatro passos: olhar em volta, andar, uma ação, ação bônus se tiver. Diz que não ter ação bônus é normal e sugere dominar duas ou três magias. | Frase calma no cartão da vez e, em Magias, as recentes antes da lista completa. |
| 📄 [D&D para iniciantes: confusão não é divertida](https://dndforbeginners.substack.com/p/confusion-isnt-fun) | O novato trava procurando um campo na ficha enquanto todos esperam, como a iniciativa. | Os botões usam as palavras que o Mestre fala: "Testar", "Resistir", "Iniciativa". |
| 📄 [Fórum: esqueço as minhas habilidades](https://www.dndbeyond.com/forums/dungeons-dragons-discussion/rules-game-mechanics/238134-having-trouble-remembering-character-abilities) | Até quem joga há dois anos esquece. Ajuda uma lista em três colunas (ação, bônus, reação) e lembrete à vista. | O cartão já tem as três partes; falta a tela Habilidades (ideia 3). |
| 📄 [Critical20: ação bônus e reação](https://www.critical20.com.br/blog/dnd5/regras/acoes-bonus-e-reacoes) | Desfaz enganos: ação bônus não é ação extra livre, sacar arma não gasta a ação, só há uma reação por rodada. | Essas dúvidas viram os três primeiros textos do "?", conferidos na nossa base, não copiados. |
| 📄 [D&D Beyond: guia do novo jogador](https://www.dndbeyond.com/posts/784-new-players-guide-how-to-try-tactical-combat) | Pergunta "quais são as suas opções em qualquer turno?" e lembra que aliados combinam habilidades. | O cartão abre fora da vez também, para estudar antes. |
| 📄 [Folha rápida da Wizards, 2021 (PDF)](https://media.wizards.com/2021/dnd/downloads/NERDS_quickreference.pdf) | Cabe em uma página, explica cada ação em uma linha e avisa que errar faz parte. | Uma linha por ação no menu; o resto só se a pessoa pedir. |
| 📄 [NN/g: reconhecer em vez de lembrar](https://www.nngroup.com/articles/recognition-and-recall/) | Mostrar opções, itens recentes e dicas da tela atual exige menos memória; ícone precisa de nome. | Jogadas recentes (ideia 7), dica no lugar do tutorial (ideia 11) e nenhum botão só com emoji. |
| 🎬 [Movimentação para iniciantes, Mestre Taverneiro](https://www.youtube.com/watch?v=7trNHuX0CXc) | Separa em capítulos: quanto ando, grade, terreno difícil, dividir o movimento e caído. | O "?" ao lado de Andar usa esses assuntos, com o texto da nossa base. |
| 🎬 [O que se pode fazer num turno, Loot and Roll](https://www.youtube.com/watch?v=63r__5itzvM) (italiano) | Divide em movimento, ação, ação bônus, reação e atividades gratuitas. | Confirma a ordem do nosso cartão, com "De graça" por último. |
| 🎬 [The Combat Turn, How to D&D](https://www.youtube.com/watch?v=O-oL9p0FFS4) | Inclui falar e interagir entre as coisas do turno. | Manter "De graça: falar pouco, sacar ou guardar uma coisa". |

## 4. Telas do Discord no celular

| Fonte | Ensina | Muda no projeto |
|---|---|---|
| 📄 [Discord: referência dos componentes](https://docs.discord.com/developers/components/reference) | Só um botão principal por grupo; até 34 letras com emoji; menu com até 25 opções; 40 componentes e 4.000 letras por mensagem. | Só uma cor forte por grupo. Na barra Normal/Vantagem/Desvantagem, o escolhido é o único em destaque. |
| 📄 [Mesma referência: parte que abre e fecha, e menu "mais"](https://docs.discord.com/developers/components/reference#collapsible) | O Discord já tem os dois. **A versão instalada aqui (discord.py 2.7.1) ainda não traz nenhum.** | Não usar agora. Quando a biblioteca trouxer, servem para "Ver a conta" e para as opções raras. |
| 📄 [discordkit: iPhone e computador](https://github.com/discordkit/discordkit/pull/122) | Medida não oficial: num iPhone de 393 pontos, a mensagem usa uns 309, e botão curto fica estreito. | Alvo nosso: rótulo de até 18 letras, uma ideia por linha e nenhuma tabela feita com espaços. |
| 📄 [Botões e menus que não quebram](https://dev.to/its2pawan/discord-components-v2-buttons-and-menus-building-bot-uis-that-dont-break-1229) | Ler o estado na hora do clique, responder antes do trabalho lento e testar com segunda conta, bot reiniciado e clique duplo. | Entra no roteiro de teste da `/ficha`. |
| 📄 [Trocando embeds por Components V2](https://dev.to/yuaxx/why-we-ditched-discord-embeds-for-components-v2-and-built-a-minimalist-bot-fb6) | Embed simples pode tomar meia tela do celular; uma linha forte e uma miúda resolvem. | Rolagem comum na mesa em até quatro linhas (ideia 5). |
| 📄 [Discord.py Masterclass: Components V2](https://fallendeity.github.io/discord.py-masterclass/components-v2) | Menção dentro do texto novo **notifica** as pessoas, a não ser que se desligue. | Conferir as menções em toda tela, porque nome de item vem escrito pelo jogador. |
| 🔎 [Emoji e leitor de tela](https://dev.to/lingchen865dev/emoji-and-accessibility-how-screen-readers-announce-emoji-and-how-to-use-them-considerately-3mb0) | Emoji repetido é lido em voz alta um a um e não deve carregar sozinho o sentido. | `▰▰▰▱` e `●●○` sempre com o número ao lado: "10/12", "restam 2 de 3". |

## 5. Momentos que emocionam

| Fonte | Ensina | Muda no projeto |
|---|---|---|
| 📄 [Baldur's Gate 3: a tela de dados refeita](https://gamingrespawn.com/amp/features/54148/baldurs-gate-iiis-new-dice-rolling-interface-truly-captures-the-feeling-of-dd-ability-checks/) | O autor gostou mais quando o bônus passou a aparecer somando depois do dado, e quando Orientação virou um botão durante a jogada. | O dado vem antes do bônus na conta (ideia 4), e Orientação pode entrar depois (ideia 1). |
| 📄 [Baldur's Gate 3: entrevista com a equipe](https://www.gamedeveloper.com/design/tides-of-chaos-how-i-baldur-s-gate-3-i-tackles-the-rng-of-d-d-inspired-dice-rolls) | A equipe viu que o jogador precisa entender de onde vem o número para aprender a melhorar a chance. | "Ver a conta" com o nome de cada parte (ideia 4). |
| 📄 [Yugen Criticals, do Foundry](https://foundryvtt.com/packages/yugen-criticals) | Crítico e 1 natural aparecem para todos ao mesmo tempo, e cada personagem pode ter frase própria; a tremida da tela se desliga. | Frase do próprio jogador no crítico, opcional (ideia 6). |
| 📄 [Tabelas de falha crítica: o debate](https://www.hipstersanddragons.com/critical-misses-5e-dnd/) | Pela regra, 1 natural no ataque só erra; tabela de desastre castiga mais quem ataca várias vezes. | Nenhuma tabela de falha. O texto põe a culpa na sorte, nunca na competência. |
| 📄 [Morte e morrer na 5e](https://icastguidance.substack.com/p/death-and-dying-in-d-and-d-5e) | Teste contra a morte em segredo aumenta a tensão, mas tira algo do jogador se outro rolar por ele; o meio-termo é ele rolar em segredo. Na morte, perguntar o que o personagem sente por último. | O jogador sempre rola; o Mestre escolhe se a mesa vê (ideia 8). |
| 📄 [Wargamer: testes contra a morte](https://www.wargamer.com/dnd/death-saves-5e) | A regra não diz se o teste é secreto, e o artigo pede que a mesa combine antes. **Cuidado:** o resumo que li diz que o 20 natural vale dois sucessos; o bot usa "volta com 1 PV". | Só aproveitar o conselho de combinar antes. Não tirar regra dali. |
| 📄 [Cinco jeitos de comemorar um marco](https://twilighttavern-dnd.com/inspiration/dnd-campaign-milestone-5-meaningful-ways-to-celebrate-and-thank-your-d) | Cada um conta o seu melhor momento, ainda na mesa, e guarda uma lembrança. | "Guardar momento" e resumo no fim da sessão (ideia 12). |
| 📄 [Fórum: não perder a Inspiração Bárdica](https://www.dndbeyond.com/forums/d-d-beyond-general/general-discussion/64676-keep-track-of-bardic-inspiration) | A caixinha "Inspiração" da ficha é outra coisa: dá vantagem, não um dado. | Trocar o rótulo "Inspiração (1d6)" do desenho (ideia 1). |

## Um acerto a fazer já no desenho

Conferido na nossa base de regras (Livro do Jogador de 2014):

- **Orientação** vale só em teste de atributo, uma vez, e pode ser rolada **antes ou depois**. Não vale em ataque nem em resistência.
- **Bênção** vale em ataque e resistência, não em teste de atributo.
- **Inspiração**, a do Mestre, dá vantagem. O dado extra é a **Inspiração Bárdica**.

O `DESENHO_FICHA.md` junta "Bênção ou Orientação (1d4)" e escreve "Inspiração (1d6)". O dado é o mesmo, mas o nome errado ensina a regra errada.

## As 12 melhores ideias

Tudo daqui em diante é **ideia nossa**, apoiada nas fontes acima. Vai do maior para o menor valor para quem joga. As telas usam personagem inventado.

### 1. O dado extra certo, até depois da jogada

**Problema:** a pessoa lembra da Orientação quando já rolou, e hoje teria de rolar tudo de novo.
```
🎲 Furtividade: 13
🎲 9 no dado + 4
[➕ Orientação 1d4] [🔁 De novo] [⬅️ Voltar]
```
**Aceite:**
- Testar oferece Orientação; Atacar e Resistir oferecem Bênção. Nunca o contrário.
- Somar depois mantém o d20, só entra uma vez e corrige o mesmo quadro da mesa.
- Bênção pode ficar ligada, escrita no alto da tela, e desliga com um toque.
- O rótulo diz "Inspiração Bárdica", nunca só "Inspiração".

**Tamanho:** médio (só a troca dos rótulos é pequena).

### 2. Tocar para ler antes de usar

**Problema:** o jogador não sabe o que "Caído" muda nem o que a magia faz, e tem vergonha de parar a mesa.
```
⚠️ Caído
O que muda agora: (texto curto da nossa base)
[📖 Regra inteira] [⬅️ Voltar]
```
**Aceite:**
- Condição ativa no Início abre a explicação em um toque.
- Escolher magia no menu **mostra**; só o botão "Usar" gasta espaço.
- O texto vem da base em português. Sem página, a tela diz que não tem e nunca inventa.

**Tamanho:** pequeno.

### 3. Tela "Habilidades", com os usos no topo

**Problema:** Fúria, Forma Selvagem e Imposição de Mãos são o que torna cada personagem especial, e o desenho não tem lugar para elas. O arquivo da ficha já traz nome, quanto resta, máximo e em que descanso volta.
```
💪 Habilidades
Fúria: restam 2 de 2 · volta no descanso longo   [Ler]
Também tem: (traços da ficha)                    [menu]
```
**Aceite:**
- O Início mostra até dois recursos com número, só para quem tem.
- O que acabou aparece como "0 de 2", sem sumir.
- A tela diz se o gasto fica só no bot e lembra de marcar no Ice5e, igual aos espaços de magia.
- Quem não tem recurso não vê linha vazia.

**Tamanho:** médio.

### 4. A conta aberta

**Problema:** "Ataque: 19" não ensina nada, e quem desconfia do número para o jogo.
```
⚔️ Rapieira: 19 para acertar
🎲 14 no dado + 5   (vantagem: 14, ~~6~~)
[🧮 Ver a conta]  →  +3 Destreza · +2 proficiência
```
**Aceite:**
- O dado aparece antes do bônus; o descartado, riscado.
- "Ver a conta" é particular e nomeia cada parte, também para a CA.
- A soma das partes é sempre igual ao total. Se o bot não souber explicar uma parte, escreve "outros".

**Tamanho:** médio.

### 5. Régua do celular

**Problema:** quadro grande empurra a conversa para fora da tela, e botão comprido quebra.
```
⚔️ Nome: Rapieira
Ataque 19 · Dano 8 perfurante
-# 🎲 14 + 5 · 1d8 (5) + 3
```
**Aceite:**
- Um ataque comum ocupa até quatro linhas na mesa.
- Rótulo de botão com até 18 letras e no máximo um emoji; nenhum botão só com emoji.
- Barras e bolinhas sempre com o número escrito ao lado.
- Teste automático mede rótulos, letras e componentes com a maior ficha. Uma pessoa olha em Android e iPhone, nos temas claro e escuro, com letra grande.

**Tamanho:** pequeno.

### 6. O crítico é do jogador

**Problema:** hoje o melhor momento da noite é uma palavra no fim da linha.
```
💥 CRÍTICO!
Nome · Rapieira · dano 14
“(frase escolhida pelo jogador)”
-# Conte para a mesa como foi esse golpe.
```
**Aceite:**
- Quadro dourado só no 20 natural de **ataque**; 20 em perícia ganha brilho, sem prometer sucesso automático.
- O 1 natural é curto e gentil ("A sorte virou o rosto"), sem castigo extra nem piada com a pessoa.
- A frase é opcional, escrita e trocada pelo jogador, e não notifica ninguém.
- Rolagem secreta não mostra festa na mesa. Vários ataques juntos geram uma festa só.

**Tamanho:** pequeno (médio com a frase guardada).

### 7. As suas jogadas recentes

**Problema:** "Repetir" lembra só a última, mas o iniciante alterna sempre as mesmas duas ou três.
```
Suas últimas:
[⚔️ Rapieira] [🎲 Furtividade] [✨ Raio de Fogo]
```
**Aceite:**
- Até três jogadas diferentes do próprio jogador, tiradas do histórico.
- Um toque rola em Normal; nada de vantagem antiga.
- Magia que gasta espaço abre a tela dela, não rola direto.
- O que saiu da ficha some. Botão velho não rola outra coisa no lugar.

**Tamanho:** pequeno.

### 8. À beira da morte

**Problema:** com 0 PV a pessoa fica assustada, sem jogar e sem saber a regra.
```
🕯️ Nome está entre a vida e a morte
Sucessos ●●○ 2 de 3 · Falhas ●○○ 1 de 3
[⚰️ Rolar]  [❓ Como funciona]
-# Se alguém curar você, a contagem zera.
```
**Aceite:**
- Os outros botões vão para baixo; nada de "Atacar" em destaque com 0 PV.
- O Mestre escolhe para a mesa toda: todos veem ou só o jogador e ele.
- Voltar à vida e ficar estável têm quadro próprio. A terceira falha não anuncia a morte: diz "Fale com o Mestre", que narra.
- Nenhuma piada, em nenhum resultado.

**Tamanho:** médio.

### 9. Descanso com prévia

**Problema:** ninguém lembra o que volta em cada descanso.
```
🌙 Descanso longo devolve:
PV 5 → 12 · espaços de 1º ○○○ → ●●● · Fúria 0 → 2
[Confirmar] [Desfazer] [⬅️ Voltar]
```
**Aceite:**
- A prévia aparece antes e lista só o que muda para aquele personagem.
- "Desfazer" (só depois de confirmar) devolve exatamente o estado anterior.
- A tela avisa que o Ice5e não muda sozinho.
- Os números seguem a nossa base de regras, com teste para cada recurso.

**Tamanho:** médio.

### 10. Subiu de nível!

**Problema:** hoje a ficha nova entra como um aviso técnico, e a novidade passa em branco.
```
🎉 Nome chegou ao nível 3!
PV 18 → 25 · novo: (traços que entraram)
Falta escolher no Ice5e: subclasse
[📖 Ler as novidades] [📣 Contar para a mesa]
```
**Aceite:**
- Compara a ficha anterior com a nova; só comemora quando o nível **subiu**.
- "Falta escolher" sai da conferência que já existe, sem sugerir qual escolher.
- Só vai à mesa se o jogador tocar. Atualizar de novo não repete a festa.

**Tamanho:** médio.

### 11. Ajuda no lugar certo

**Problema:** tutorial comprido ninguém lembra; a dúvida nasce no meio da jogada.
```
👋 Primeira vez? Experimente: toque em Testar.
-# CA é o número que o inimigo precisa alcançar para acertar você.
[Entendi, não mostrar mais]
```
**Aceite:**
- Uma dica por tela, de uma linha, na primeira visita. Dispensada, não volta.
- Um "❓" explica os termos daquela tela: CA, CD, proficiência, ação bônus, reação, concentração.
- Há uma jogada de treino que só a pessoa vê e que não entra no histórico.
- Dica fala de regra e de botão, nunca de estratégia nem da aventura.

**Tamanho:** pequeno (médio com o treino).

### 12. Guardar o momento

**Problema:** as cenas boas se perdem no meio da conversa.
```
💥 CRÍTICO! …            [⭐ Guardar momento]

🌙 Melhores da noite
⭐ Nome: crítico com a Rapieira · guardado por 4
```
**Aceite:**
- Só entra o que já foi público; rolagem secreta nunca.
- O resumo sai quando o Mestre pede, e ele vê antes de publicar.
- Não há lista de piores nem ranking de quem rolou mal.
- Fica no banco da mesa, fora do repositório.

**Tamanho:** médio.

## Ordem sugerida

- **Junto da nova `/ficha`:** 5, 2, 7 e os rótulos da 1. São pequenas e evitam refazer tela.
- **Logo depois:** 3, o resto da 1, 4 e 6.
- **Quando a base estiver firme:** 8, 9, 10, 11 e 12.

## O que não consegui abrir ou confirmar

- **Reddit** (inclusive a comunidade do Ice5e): recusa leitura automática. Nenhum dado daqui veio de lá.
- **YouTube:** as legendas existem, mas vieram vazias. Só li título e descrição, e nenhuma ideia depende do que é dito nos vídeos. Um deles pediu login e ficou de fora.
- **RPGpédia:** o site só monta a página no navegador; veio quase vazia.
- **HelpRPG, dois artigos do Medium, Bell of Lost Souls, a ajuda de formatação do Discord e o manual do Argon:** recusaram a leitura. Não os usei como fonte.
- **Tela do celular:** não achei medida oficial do Discord. Falta testar em aparelhos de verdade.
- **Licenças:** "sem licença" quer dizer que o GitHub não identificou uma. Nesse caso, nem trecho pode ser reaproveitado.
