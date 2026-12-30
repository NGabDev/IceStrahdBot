# IceStrahdBot: manual completo

Para conhecer o projeto e instalar, comece pelo [README](README.md).

Bot de Discord para mesas de D&D 5e (2014) que usam fichas do Ice5e. Ele rola dados com os bônus da ficha, confere a ficha, mostra o inventário e consulta regras. Não tem nenhuma informação da campanha.

## Ligar

1. No arquivo `.env`, preencha `DISCORD_TOKEN` e `GUILD_ID` e salve.
2. No VS Code, aperte **F5**. Sem o VS Code: `.venv\Scripts\python bot.py`. Se aparecer "O bot já está ligado neste computador", há outra cópia aberta: desligue a outra antes.

O bot fica online enquanto o programa estiver rodando. Para desligar, use Ctrl+C.

Em outro computador, antes: `python -m venv .venv`, depois `.venv\Scripts\pip install -r requirements.txt` (para rodar também os testes, `requirements-dev.txt`), e copie `.env.example` para `.env`.

## Primeira vez no servidor

Use `/mestre vincular` para ligar cada jogador ao personagem. Os comandos `/mestre` exigem a permissão **Gerenciar servidor**.

## Comandos

| Comando | O que faz | Quem vê |
|---|---|---|
| `/rolar` `/teste` `/salvaguarda` `/ataque` `/iniciativa` `/morte` | Rola dados; todos menos `/rolar` usam a ficha | todos (há a opção `secreto`, menos na iniciativa) |
| `/ficha` | **A tela do jogador.** Tudo por botões: atacar, testar, resistir, magias (gastam o espaço), habilidades com usos e descanso, itens, regras, conferir e atualizar a ficha. **Meu turno** diz o que dá para fazer na vez, com as ações do personagem, e sugere uma ideia para quem travou. Depois da jogada, a tela diz de onde vem o bônus e deixa somar a Bênção ou a Orientação esquecida. **Ajuda** explica as palavras, e **Pausa** avisa a mesa sem dizer quem pediu. Quem é Mestre e não tem ficha escolhe um personagem | a tela, só quem abriu; as jogadas, todos (o botão `Rolar em segredo` vale para uma jogada) |
| `/combate` (Mestre) | Uma tela só sua. Escolha quem joga, entre com um grupo pronto da Mesa ou escreva os monstros, e toque em **Rolar iniciativa**. Depois, **Próximo** passa a vez e chama só quem vai jogar, com os botões **Meu turno** e **Terminei** (quem está na vez passa a própria vez). Também dá para voltar a vez, desfazer, decidir empates, pôr e tirar gente no meio. **Encerrar** pergunta antes e guarda os PV e as condições dos jogadores. Dois toques sem querer passam a vez uma vez só |
| `/monstro adicionar` e `/monstro remover` (Mestre) | Muda o combate no meio da luta: só os novos rolam. Aceita `3 lobos, Capanga +2, Vulto = vampiro`; a mesa vê só o nome antes do `=` | a ordem, todos |
| `/iniciativa` usada pelo Mestre | O campo `quem` escolhe: Combate (o que foi montado), Todos ou um personagem. Vazio = todos | todos |
| `/inventario` | Itens, moedas e peso | só o jogador |
| `/regra` (ou `/regras`) | Regras, condições, magias, equipamento | só quem pediu (há a opção `publico`) |
| `/historico` | O que o próprio jogador rolou, consultou e conferiu | só o jogador |
| `/mestre vincular` `ver` `analisar` `fichas` `enviar` `link` | Administra as fichas; `ver` não muda quem joga; vale um pedaço do nome, como `ana` | só o Mestre |
| `/mestre monstro` | Ficha de um dos 334 monstros do SRD 5.1 (2014) ou dos que a mesa guardou, por nome, apelido ou filtro (`nd 1/4 morto-vivo`) | só o Mestre |
| `/mestre historico` | O que foi rolado, analisado e trocado na mesa | só o Mestre |
| `/mestre owlbear` | Código que liga a janelinha **Ordem do combate** à sala do Owlbear; `trocar` faz outro e cancela o antigo. Passo a passo em `docs/OWLBEAR.md` | só o Mestre |

## Painel do Mestre

Com o bot ligado, abra **http://127.0.0.1:47116** no navegador deste PC. Com **F5** no VS Code ele abre sozinho; pelo terminal, use `bot.py --abrir-painel`.

É a mesma coisa que os comandos do Discord, com botões: combate, rolagens de qualquer personagem, regras, monstros, fichas, quem joga com quem e histórico. Usa os mesmos arquivos: o que muda no painel vale no Discord, e o que os jogadores fazem no Discord aparece no painel em até 3 segundos.

- **Áreas:** o menu do topo troca de área, e o botão Voltar do navegador também. **Fichas** busca todas de uma vez no Ice5e, mostra a conferência com uma mensagem pronta para copiar e guarda link, jogador e ficha nova. **Monstros** procura por nome, ND e tipo, cria, copia e edita fichas (editar um do livro guarda a sua versão, e dá para voltar ao original) e guarda grupos prontos para pôr no combate com um clique. **Sessão** é o seu caderno: anotações que gravam sozinhas, itens entregues e com quem ficaram, lembretes e o histórico completo. Fica em `dados/sessoes.json` (ou no banco), e nenhum comando do Discord lê. A aba **Owlbear** de lá traz o link da extensão e o código da sala (só no site). **Visão geral** põe o grupo lado a lado (PV, CA, passivas, espaços), junta o que falta resolver nas fichas e diz quem faz melhor cada perícia. **Combate** é a tela da luta. Com um combate aberto, a página já abre nele.
- **Rolagens vão para:** começa em "Só aqui". Escolha um canal para a mesa ver. A lista só traz canais onde o bot pode ver, escrever e mandar quadros (embeds).
- Monstros, fichas e ajustes nunca vão para o canal. Regra só vai pelo botão "Mostrar para a mesa".
- **Combate perigoso (só no site):** ao montar a luta, uma linha diz se ela é fácil, média, difícil ou mortal para quem está marcado. Toque nela para ver a conta. Só avisa, nunca proíbe. Monstro sem XP na ficha é dito pelo nome e fica fora da conta; quem já caiu não conta.
  - A conta é a das regras de 2014, já com o ajuste para seis ou mais personagens. Os números foram conferidos em três publicações oficiais e grátis: [a página das Regras Básicas](https://www.dndbeyond.com/sources/dnd/basic-rules-2014/building-combat-encounters), [o PDF 1.0](https://media.wizards.com/2018/dnd/downloads/DnD_BasicRules_2018.pdf) (páginas 165 e 166) e [o PDF 0.5 do Mestre](https://media.wizards.com/2016/downloads/DND/DMBasicRulesV05.pdf) (páginas 56 e 57).
  - "Mais leve que fácil" é nome nosso: a regra não dá nome ao que fica abaixo de fácil.
- **Ficha do monstro:** clique no nome dele no combate. Dá para mudar nome, CA, PV de cada um, iniciativa, anotações e o texto. Vale só naquele combate; o original não muda.
  - **Ataques:** um botão para cada golpe da ficha. A mesa vê o nome público, o acerto e o dano; o nome do golpe, o bônus e os dados ficam só com o Mestre.
  - **Turno rápido (só no site):** num grupo, como `3 lobos`, escolha **Todos** em "Quem ataca", marque os alvos e toque no ataque. Cada monstro ataca uma vez, em um alvo sorteado entre os marcados. A Mesa compara com a CA, tira os PV e diz, por alvo, quantos acertaram e o dano. **Desfazer** volta tudo de uma vez.
    - Dá para tirar da vez um monstro que não alcança ninguém, e usar o dano médio da ficha no lugar dos dados (as [Regras Básicas de 2014](https://media.wizards.com/2016/downloads/DND/DMBasicRulesV05.pdf), em "Hit", deixam o Mestre escolher).
    - As condições dos dois lados e as defesas dos monstros entram na conta. Quem chega a 0 PV sai do sorteio. O efeito do golpe, como cair ou ser envenenado, aparece escrito para você resolver.
    - Com Ataques Múltiplos, toque uma vez para cada ataque do turno; cada toque tem o seu Desfazer.
    - Ainda é com você: resistência de personagem (como a da Fúria), reações (como a magia Escudo) e a distância, quando o golpe serve de perto e de longe.
  - **Rolar iniciativa:** rola só a daquele monstro. Se a ordem já foi mostrada, a nova vai para o canal escolhido.
  - **Dano:** escreva quanto (`8` ou `2d6+3`), o tipo e de onde veio (arma comum, de prata, de adamante, mágica, magia). Resistência, imunidade e vulnerabilidade entram na conta.
  - **Ataques Múltiplos:** a frase da ficha aparece em cima dos ataques. Em "Ataque do turno" (1º, 2º...), a tela passa sozinha para o próximo a cada rolagem e recomeça quando muda a vez.
- **Ataque do turno dos jogadores:** o mesmo seletor. A ficha diz quantos são (Ataque Extra), e o "+1" põe mais um só naquele turno, como o da segunda arma leve.
- **Magias:** todas as da ficha, com a regra em português, a CD e os espaços. Os botões atacam, rolam o dano ou curam. Com teste de resistência, o alvo mostra "Falhou" e "Passou", um de cada vez.
  - **Espaços de magia:** conjurar gasta um espaço, e a lista ao lado do botão escolhe um maior ou "Não gasta espaço". Num espaço maior, os dados, dardos e raios já saem na conta certa; quando o texto da regra não deixa calcular, aparece um aviso. Vários dados da mesma conjuração gastam um espaço só. Sem espaço, a tela avisa e deixa. **Desfazer** devolve, e os botões − e + corrigem na mão.
  - O gasto fica só na Mesa e continua depois do combate. Ao atualizar a ficha, volta a valer o que está no Ice5e, então passe o gasto para lá antes: a aba Ajustes mostra quanto.
  - **Condições:** o efeito aparece na hora e entra nos ataques e na iniciativa. Se o monstro for imune, o painel avisa e não marca.
- Teclas: `r` para rolar dados, `/` para consultar.
- Só abre neste PC e recusa pedidos de outros sites. Não tem senha: quem usa este computador consegue abrir.
- Código: `icebot/painel.py` (servidor) e `painel/` (página). Comando novo no Discord precisa entrar em `ONDE_FICA`; um teste cobra.

## Limites

- A lista que aparece ao digitar em `/regra`, `/ataque` e `/mestre monstro` leva perto de meio segundo, por causa da ida e volta ao Discord. Não precisa esperar: digite e aperte Enter. No `/teste` a lista é fixa e abre na hora; ferramenta tem campo próprio.
- Tudo em português, de três lugares: 507 páginas (500 conferidas; as 7 de `09_perguntas_da_mesa.json` não passaram pela conferência completa) (`banco/pacotes/`), páginas do Notion do Mestre e a tradução do SRD 5.1 (`banco/traducao/`), nessa ordem de preferência. Ainda não cobrem o livro inteiro. O original em inglês (`dados/regras.json`) só serve de fonte da tradução; o bot não o lê.
- Para mudar uma tradução, edite `banco/traducao/prontos/` e rode `python ferramentas/juntar_traducao.py`.
- Nomes de itens, armas e avisos do Ice5e são traduzidos em `icebot/traducao.py`; o que o jogador escreveu fica como está.
- Para mudar uma página conferida, edite o arquivo em `banco/pacotes/`, rode `python ferramentas/juntar_banco.py` e reinicie o bot. Os registros da conferência estão em `banco/checagem/`.
- Sinônimos da busca e palavras bloqueadas da campanha ficam em `icebot/sinonimos.py`.
- Monstros: `dados/monstros.json` é gerado por `python ferramentas/montar_monstros.py` a partir do SRD 5.1. Nomes e textos em português ficam em `banco/monstros/`; `--faltam` lista o que ainda está em inglês, que aparece no bot com 🇬🇧. Nada vem do D&D Beyond: os termos proíbem robôs e cópia, então o bot só mostra um link de busca.
- Monstros da mesa: `dados/monstros_da_mesa.json` guarda os que não estão no SRD, no formato `{"monstros": [{"nome", "en", "nd", "tipo", "texto", "apelidos", "fonte"}], "apelidos": {"Nome no SRD": ["outro nome"]}}`. Só o Mestre vê, o arquivo fica fora do GitHub e vai para o banco com `ferramentas/copiar_mesa.py`. A cópia nunca troca um arquivo que já está no banco.
- As páginas do Notion são uma cópia: se mudarem lá, é preciso importar de novo (`ferramentas/importar_notion.py`). Só entram as páginas da lista fechada desse arquivo, e a importação para se achar um termo da campanha.
- A análise não confere compra de pontos, quantidade de perícias e idiomas, quais magias foram escolhidas nem equipamento inicial. De magias, só avisa quando a classe já conjura e a lista está vazia.
- As condições marcadas na ficha entram nas rolagens de quem as tem. As do alvo (atacar alguém caído, por exemplo) não: use `vantagem`.
- Bônus que dependem da situação (Fúria, Ataque Furtivo, Bênção) ficam no menu "Somar algo só nesta jogada" da `/ficha` (Fúria e Furtivo só entram na arma que a regra deixa), ou no campo `dano_extra` de `/ataque`.
- Na `/ficha`, nada fica guardado na memória: o que está ligado vai no nome dos botões. Por isso uma tela aberta ontem funciona depois de reiniciar o bot.
- O bot não entra na conta de ninguém no Ice5e. Ele lê o link de dados que cada jogador liga e, se o jogador também ligar o **link de escrita** (Write link, em Compartilhar > Tools), sugere PV, PV temporários, condições e exaustão quando o Mestre toca em **Mandar para o Ice5e**, na Visão geral da Mesa. Nada muda sem o jogador aceitar na ficha, a não ser que ele ligue "Apply without asking". As duas permissões vieram do site, em 27 e 29/12/2026. Ver "Atualizar uma ficha".
- `/ataque` já soma Arquearia e Duelismo e dá desvantagem com arma pesada para quem é Pequeno. *Shillelagh* não entra: some à mão.

## Atualizar uma ficha

1. **Uma vez só:** a pessoa dona da ficha abre o Ice5e em Compartilhar > Ferramentas, liga o **Link de dados** (Data link), copia o endereço e cola em `/ficha` > **Ficha** > **Link do Ice5e**. O Mestre também pode cadastrar com `/mestre link`.
2. **Sempre que mudar algo:** `/ficha` > **Ficha** > **Atualizar** busca, confere e troca na hora. As versões anteriores ficam em `fichas/versoes/`.

Quem tem o endereço lê a ficha: não poste no canal. Para cancelar, desligue no Ice5e. `/mestre fichas` marca com 🔗 quem já tem link.

**Reserva, para quem ainda não tem link:** o Mestre exporta o **JSON do ICE** e envia com `/mestre enviar`.

Se o link falhar ou a ficha vier num formato que o bot não sabe ler, a anterior continua valendo.

Ficam só neste PC, fora do Git: `fichas/`, `dados/vinculos.json` (com cópia `.bak`), `dados/historico.jsonl` e `dados/links.json`.

## Testes

`.venv\Scripts\python testes/rodar.py` (ou com `--tudo`, antes de enviar ao GitHub).

O teste vem antes do código. Regras em `docs/COMO_TESTAR.md`, o que já aprendemos em `docs/APRENDIZADOS.md` e o que falta em `docs/CENARIOS.md`.

Para testar mais uma pergunta de jogador, acrescente uma linha em `testes/perguntas.txt`: `pergunta = trecho do nome em inglês da página certa`.

## Créditos

Regras: System Reference Document 5.1, © Wizards of the Coast LLC, licença [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode), traduzido e adaptado a partir dos dados de [5e-bits/5e-database](https://github.com/5e-bits/5e-database) (MIT).
