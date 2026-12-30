# IceStrahdBot

Bot de Discord e painel web para mesas de **D&D 5e (regras de 2014)** que usam fichas do [Ice5e](https://ice5e.com).

Os jogadores jogam pelo Discord, com botões. O Mestre conduz a luta por uma tela no navegador, a **Mesa do Mestre**. Os dois lados usam os mesmos dados: o que muda em um aparece no outro.

![Combate na Mesa do Mestre: a cena com os personagens e os monstros, a ordem de iniciativa e os ataques](docs/imagens/mesa_combate.png)

*Imagens de uma mesa inventada. Este repositório não tem fichas, jogadores nem informações de nenhuma campanha.*

## Índice

- [O que ele faz](#o-que-ele-faz)
- [Feito com](#feito-com)
- [Como funciona](#como-funciona)
- [Experimentar no seu computador](#experimentar-no-seu-computador)
- [Ligar o bot no seu servidor](#ligar-o-bot-no-seu-servidor)
- [Comandos do Discord](#comandos-do-discord)
- [Pôr no ar com Vercel e Neon](#pôr-no-ar-com-vercel-e-neon)
- [Testes](#testes)
- [Pastas](#pastas)
- [Ramos](#ramos)
- [Privacidade](#privacidade)
- [Créditos](#créditos)

## O que ele faz

**Para quem joga, no Discord**

- `/ficha` abre a tela do personagem: atacar, testar, usar magias, ver itens e consultar regras, só tocando nos botões.
- Na sua vez, **Meu turno** mostra o que dá para fazer com aquele personagem.
- As rolagens já saem com os bônus da ficha e dizem de onde eles vêm.
- As regras vêm em português, com `/regra`.

**Para o Mestre, no navegador**

| Área | Para que serve |
|---|---|
| **Visão geral** | O grupo lado a lado: PV, CA, passivas e espaços de magia |
| **Combate** | Ordem de iniciativa, ataques, dano, condições, de quem é a vez e Desfazer |
| **Fichas** | Atualizar as fichas pelo Ice5e, conferir erros e ligar cada jogador ao personagem |
| **Monstros** | Os 334 monstros do SRD 5.1, os criados pela mesa e grupos prontos |
| **Sessão** | Caderno do Mestre: anotações, itens entregues, lembretes e histórico |

O botão **Regras** abre a consulta em qualquer área. Também há uma extensão opcional para o [Owlbear Rodeo](https://www.owlbear.rodeo), que mostra a ordem do combate a todos ([passo a passo](docs/OWLBEAR.md)).

![Visão geral da Mesa do Mestre: uma tabela com PV, CA e passivas de cada personagem](docs/imagens/mesa_visao_geral.png)

## Feito com

| Parte | Tecnologia | Onde fica |
|---|---|---|
| Telas do navegador | **React 19**, JavaScript, CSS e Vite | `web/` |
| Bot, regras e cálculos | **Python** e discord.py | `bot.py` e `icebot/` |
| Hospedagem | **Vercel** | `api/` e `vercel.json` |
| Banco de dados | **Neon** (Postgres) | `icebot/banco.py` |
| Testes | pytest e roteiros de clique no Chrome | `testes/` |

> A barra de linguagens do GitHub não mostra "React", porque React é uma biblioteca. Ele é contado como JavaScript.

## Como funciona

```mermaid
flowchart LR
    J[Jogadores no Discord] --> V[Vercel]
    M[Mestre no navegador<br>React] --> V
    V --> P[Bot em Python<br>regras e cálculos]
    P <--> B[(Banco Neon)]
    P <--> I[Fichas no Ice5e]
```

1. O jogador toca num botão, ou o Mestre clica na Mesa.
2. O pedido chega ao Vercel, que chama o código em Python.
3. O Python lê a ficha, faz a conta pelas regras de 2014 e grava o resultado no banco.
4. A resposta volta para o Discord ou para a Mesa.

Como tudo roda na nuvem, nenhum computador precisa ficar ligado.

O bot não entra na conta de ninguém no Ice5e. Ele só lê o **link de dados** que o jogador liga. Se o jogador também ligar o **link de escrita**, o bot sugere mudanças de PV e condições, e é o jogador quem aceita na ficha.

## Experimentar no seu computador

Este caminho abre a Mesa do Mestre com personagens inventados. **Não precisa de Discord, token nem banco.**

Você precisa de [Python](https://www.python.org/downloads/) (testado com o 3.13), [Node.js](https://nodejs.org) e [Git](https://git-scm.com). Os comandos abaixo são para o PowerShell, no Windows.

```powershell
git clone https://github.com/NGabDev/IceStrahdBot.git
cd IceStrahdBot
python -m venv .venv
.venv\Scripts\pip install -r requirements-dev.txt
npm ci --prefix web
npm run build --prefix web
.venv\Scripts\python testes/extras/nuvem_local.py
```

O último comando mostra um endereço que começa com `http://localhost:47316`. Copie inteiro e abra no navegador. Para desligar, use `Ctrl+C`.

O que você fizer ali fica só na memória e some ao desligar.

## Ligar o bot no seu servidor

1. Faça os quatro primeiros passos da seção anterior, até o `pip install`.
2. No [Discord Developer Portal](https://discord.com/developers/applications), crie uma aplicação e copie o token em **Bot > Reset Token**.
3. Convide o bot para o servidor com as permissões `bot` e `applications.commands`.
4. Copie `.env.example` para `.env` e preencha:

   | Variável | O que é |
   |---|---|
   | `DISCORD_TOKEN` | O token do bot. É uma senha: nunca publique nem mande a ninguém |
   | `GUILD_ID` | O número do servidor. Ligue o Modo desenvolvedor no Discord, clique com o botão direito no servidor e escolha **Copiar ID** |

5. Ligue:

   ```powershell
   .venv\Scripts\python bot.py
   ```

6. No Discord, guarde as fichas com `/mestre enviar` e ligue cada jogador ao personagem com `/mestre vincular`.

Assim o bot só funciona enquanto o programa estiver aberto. Neste modo, o painel do PC (`http://127.0.0.1:47116`) é uma versão mais simples; a Mesa em React é a da nuvem.

## Comandos do Discord

| Comando | O que faz | Quem usa |
|---|---|---|
| `/ficha` | A tela do personagem, com tudo por botões | Jogador |
| `/rolar` `/teste` `/salvaguarda` `/ataque` `/iniciativa` `/morte` | Rolagens | Todos |
| `/inventario` | Itens, moedas e peso | Jogador |
| `/regra` ou `/regras` | Regras, condições, magias e equipamento | Todos |
| `/historico` | As últimas rolagens de quem pediu | Todos |
| `/ajuda` | O que o bot sabe fazer | Todos |
| `/combate` | Monta e conduz a luta pelo Discord | Mestre |
| `/monstro adicionar` e `/monstro remover` | Muda a luta no meio | Mestre |
| `/mestre painel` | Manda o link de entrada da Mesa do Mestre | Mestre |
| `/mestre ...` | Fichas, vínculos, monstros, histórico e Owlbear | Mestre |

Para o bot, Mestre é quem tem a permissão **Gerenciar servidor**. Os detalhes de cada comando e da Mesa estão no [manual completo](LEIA-ME.md).

## Pôr no ar com Vercel e Neon

Resumo para quem quer a própria cópia na nuvem:

1. No Vercel, importe o repositório. O `vercel.json` já diz como montar o projeto.
2. Ligue um banco Neon ao projeto. Ele cria a variável `DATABASE_URL`.
3. Cadastre no Vercel `DISCORD_TOKEN`, `GUILD_ID` e `DISCORD_PUBLIC_KEY` (a chave pública da aplicação, no Developer Portal). Publique de novo para elas valerem.
4. No PC, com o `.env` preenchido, registre os comandos: `.venv\Scripts\python ferramentas/registrar_comandos.py`.
5. No Developer Portal, em **Interactions Endpoint URL**, ponha `https://SEU-ENDERECO/api`.

Depois do passo 5, os comandos vão para a nuvem, e o bot do PC deixa de recebê-los. Para voltar, apague esse campo.

Alguns arquivos trazem o endereço deste projeto, `ice-strahd-bot.vercel.app`. Procure por ele e troque pelo seu. As medidas de velocidade e os detalhes da montagem estão em [docs/TESTE_VERCEL.md](docs/TESTE_VERCEL.md).

## Testes

```powershell
.venv\Scripts\python testes/rodar.py
```

São mais de 1.800 testes. Alguns são pulados numa cópia nova, porque precisam de arquivos que não ficam no repositório. A opção `--tudo` inclui testes de estrago e de privacidade, que usam as fichas guardadas na sua pasta sem alterá-las.

Aqui o teste vem antes do código. As regras estão em [COMO_TESTAR.md](docs/COMO_TESTAR.md), e o que já aprendemos, em [APRENDIZADOS.md](docs/APRENDIZADOS.md).

## Pastas

| Pasta ou arquivo | O que tem |
|---|---|
| `web/` | As telas em React: Mesa do Mestre, página de regras e extensão do Owlbear |
| `bot.py` | Os comandos do Discord |
| `icebot/` | O motor: fichas, combate, regras, magias, monstros e banco |
| `api/` | A porta de entrada no Vercel |
| `banco/` | Os textos das regras em português e a conferência deles |
| `dados/` | As bases prontas de regras e monstros |
| `painel/` | O painel simples, para quando o bot roda no PC |
| `ferramentas/` | Programas de apoio: registrar comandos, copiar dados, montar as bases |
| `testes/` | Os testes automáticos |
| `docs/` | Guias, decisões e aprendizados |

## Ramos

- `main`: o que está no ar. Cada envio publica o site.
- `develop`: onde as mudanças se juntam e são testadas.
- Cada mudança nasce num ramo próprio, a partir do `develop`, e volta para ele.

## Privacidade

- Fichas, vínculos, links, combates, anotações e histórico ficam fora do Git.
- O `.env`, com o token, também fica fora. O repositório só tem o `.env.example`, vazio.
- Cada jogador vê só a própria ficha. A Mesa pede entrada pelo link do `/mestre painel`, que vale 5 minutos.
- Quem tem o link de dados de um personagem consegue ler a ficha. Não o publique num canal.

## Créditos

- **Regras:** System Reference Document 5.1, © Wizards of the Coast LLC, licença [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode), traduzido e adaptado a partir dos dados de [5e-bits/5e-database](https://github.com/5e-bits/5e-database) (MIT).
- **Desenhos:** [game-icons.net](https://game-icons.net), de Lorc, Delapouite e outros, licença [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).
- **Letras:** Grenze, Grenze Gotisch e Cabin, licença OFL.

Projeto de fã, sem ligação oficial com a Wizards of the Coast, o Ice5e, o Discord ou o Owlbear Rodeo.
