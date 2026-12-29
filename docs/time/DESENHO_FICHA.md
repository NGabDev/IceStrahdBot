# Desenho: a nova `/ficha`

Uma tela particular no Discord. O jogador só toca. Meta: ação comum em até 3 toques, sem digitar.

## Regras da tela

- Componentes V2 do Discord (`LayoutView`, `Container`, `Section`), na cor roxa que o bot já usa. Máximo de 40 componentes e 4.000 letras por tela.
- **Nada na memória.** O que está valendo vai escrito em cada botão: `f:<ação>:<estado>:<alvo>`. Estado: vantagem (`n`, `v`, `d`), secreto (`0`, `1`), o que somar, personagem (só para o Mestre) e o número da jogada. O mesmo código responde no PC e no Vercel, e o painel de ontem continua funcionando.
- **A ficha é sempre a de quem clicou.** O código do personagem no botão só vale para quem é Mestre.
- Arma, magia e item entram pelo código do nome, não pela posição: se a ficha mudou, o botão velho não ataca com a arma errada.
- A jogada chama os comandos que já existem (`/ataque`, `/teste`...). Nenhuma conta nova.
- Ao rolar: a tela se atualiza com o resultado e o botão de repetir, e o quadro vai para a mesa. Secreto fica só com quem rolou (e no histórico do Mestre).
- Depois de cada jogada, volta para Normal e sem extra: vantagem esquecida ligada estraga o turno seguinte. O secreto continua, à vista.
- Erro aparece no alto da tela, com o que fazer. Nunca um beco sem saída: toda tela tem Voltar.
- Clique repetido da mesma jogada em 3 segundos é ignorado. Magia com espaço confere quantos restavam quando a tela foi feita.

## Telas

**Início**
```
🧛 Nome · Classe 1
❤️ ▰▰▰▰▰▰▰▱ 10/12 · 🛡️ CA 15 · ⚡ Iniciativa +2 · 👁️ Percepção passiva 13
(condições e exaustão, se houver) · (espaços ●●○, se houver)
[⚰️ Teste contra a morte]            só com 0 PV, vermelho, no alto
[⚔️ Atacar] [🎲 Testar] [🛡️ Resistir] [✨ Magias]
[🎒 Itens] [📖 Regras] [📜 Ficha] [⚡ Iniciativa]
[🔁 Repetir: Rapieira]               só depois da primeira jogada
```
Magias só aparece para quem tem. Personagem sem arma vê isso escrito em Atacar.

**Barra da jogada** (Atacar, Testar, Resistir): `[Normal] [Vantagem] [Desvantagem] [👁️ Todos veem]`, com o que vale em destaque, e um menu "Somar nesta jogada": Nada, Bênção (1d4 no acerto e na resistência), Orientação (1d4, só em Testar), Inspiração Bárdica (d6), Ataque Furtivo (dano, só Ladino), Fúria (dano, só Bárbaro) e "Outro valor…", que abre uma janela. Só aparece o que a regra permite naquela tela.

**Atacar:** uma linha por arma e magia de ataque, com acerto e dano, e um botão ao lado. Arma versátil ganha a linha "com as duas mãos"; duas armas leves, a linha "outra mão (ação bônus)". Seis por página.

**Testar:** menu com as 18 perícias, bônus ao lado, maiores primeiro; outro com os 6 atributos e as ferramentas. Ferramenta sem atributo certo pergunta com seis botões.

**Resistir:** seis botões com o bônus, e "Contra a morte".

**Magias:** espaços por nível; um menu por nível, truques primeiro. Abrir uma magia mostra o texto em português, a CD, e os botões: um por espaço possível ("Usar 1º (2 restam)"), "Sem gastar espaço" e cada dado extra. "Recuperar espaços" devolve um ou faz o descanso longo.

**Itens:** moedas, peso, lista por páginas, e um menu que abre a descrição do item.

**Regras:** menu de assuntos comuns, menu de condições e "🔎 Procurar", que abre uma janela. Texto comprido vira página.

**Ficha:** atributos, perícias e salvaguardas, `[🔎 Conferir] [🔄 Atualizar] [🔗 Link do Ice5e]`.

## Situações

| Situação | O que aparece |
|---|---|
| Sem ficha ligada | "Peça ao Mestre para ligar você ao personagem", e o botão Regras funciona |
| Mestre sem ficha | Menu para escolher um personagem e jogar por ele, e o caminho da Mesa |
| Ficha estragada | O ensaio recusa na troca; se algo falhar na tela, mensagem e Voltar |
| Banco dormindo | "Pensando…" e a tela troca sozinha. A janela de regras abre sem esperar o banco |
| Dois jogadores gastando espaço ao mesmo tempo | O bot relê e tenta de novo sozinho, antes de rolar |
| Ice5e fora do ar | Continua a ficha anterior, com a data dela |

Até os comandos novos serem registrados, `/ficha ver`, `analisar`, `atualizar` e `link` continuam respondendo.
