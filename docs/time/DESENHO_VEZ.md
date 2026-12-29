# Desenho: "É a sua vez"

Depende da nova `/ficha`: usa a mesma entrada de cliques e a mesma tela.

## O problema

O aviso da vez hoje é um quadro com o nome do personagem. Ninguém recebe notificação, e quem está começando não sabe o que pode fazer. Com sete jogadores, o Mestre ainda passa todas as vezes à mão.

## O aviso, no canal

```
@jogador, é a sua vez!
▶️ Vez de Nome · rodada 2
depois: Outro Nome, vá pensando
[🧭 Minha vez] [✅ Terminei]
```
- Só quem joga agora é mencionado. O próximo aparece pelo nome, sem notificação: com sete pessoas, dois avisos por rodada para cada uma seria barulho. *(Gosto do Mestre: fácil de trocar.)*
- Vez de monstro: o mesmo aviso de hoje, só com o nome público, sem menção e com o botão "Minha vez" para quem quer se preparar.
- **Terminei** vale para quem joga aquele personagem e para o Mestre. O botão leva a rodada e um código de quem estava na vez: se a vez já passou, responde "Essa vez já passou" e não pula ninguém.
- Terminei apaga os botões daquele aviso e manda o aviso seguinte. Dois cliques juntos passam uma vez só.
- Passar a vez pela Mesa ou pelo `/combate` manda o mesmo aviso.

## O cartão, só para o jogador

```
🧭 A sua vez · rodada 2
👣 Andar até 30 pés (9 m, 6 quadrados). Dá para dividir antes e depois da ação.

⚔️ UMA ação
[Atacar] [Usar magia]
e também: Disparada, Desengajar, Esquivar, Ajudar, Esconder…  [menu: o que cada uma faz]

⚡ UMA ação bônus            só o que a ficha dá; senão: "Você não tem uma agora"
Ação Ardilosa: Disparada, Desengajar ou Esconder   [menu]

🛡️ UMA reação, fora da sua vez
Ataque de oportunidade      [menu]

🗣️ De graça: falar pouco, sacar ou guardar uma coisa
[🤔 Não sei o que fazer] [✅ Terminei] [⬅️ Voltar]
```

- **De onde sai:** traços da ficha + tempo de conjuração de cada magia ("1 bonus action", "1 reaction") + páginas da base em português. A lista de traços é uma tabela pequena com o tipo de ação; um teste confere que a página de cada um diz o mesmo. Traço sem página não ganha explicação inventada: aparece em Habilidades com o nome.
- **Usos:** a ficha traz `uses` (quantos restam, e em que descanso voltam). Mostrar "4 de 4"; o jogador continua marcando o gasto no Ice5e.
- **Não sei o que fazer:** até três sugestões, por regra fixa e com o porquê: PV pela metade ou menos → Esquivar ou Desengajar e recuar; tem cura preparada → curar; magia com mais dano disponível → conjurar; senão o ataque com a maior média de dano. São opções, não ordens, e não dizem nada sobre os monstros.
- Fora de combate, o cartão também abre, como "O que posso fazer num turno", para quem quer estudar.

## Junto do Owlbear

O jogador fica no mapa, recebe a notificação do Discord, move a peça e toca no cartão. O deslocamento em quadrados é o que ele conta na grade de lá. Se o Owlbear cair, o aviso continua; se o bot cair, o Mestre chama pela voz e a ordem está na última mensagem.

## O que testar

Menção só para a pessoa certa, nunca para `@everyone`; personagem sem jogador ligado; jogador de fora clicando em Terminei; aviso de ontem; vez que mudou pela Mesa no mesmo instante; todos caídos; combate encerrado com o aviso na tela; monstro disfarçado sem o nome verdadeiro; cartão de cada classe, com ficha sem traço nenhum.
