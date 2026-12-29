# Referências

# RPG, mesa grande e gente nova


Como ler:
- "Ensina" é o que está na página. "Muda" é a nossa proposta, não fato da fonte.
- As páginas foram lidas por uma ferramenta que resume o texto. Antes de citar uma frase ao pé da letra, abra o link.
- Relato de fórum vale como experiência de uma mesa, não como regra.

## 1. Segurança da mesa

| Fonte | Ensina | Muda no projeto |
|---|---|---|
| [Sly Flourish: segurança da mesa](https://slyflourish.com/safety_tools.html) | Mandar antes a lista de temas, anotar linhas e véus, e combinar a frase "Pausa um minuto", que interrompe tudo e não exige explicação; no jogo online, sinal escrito pode passar despercebido. | **Bot:** `/pausa` avisa a mesa sem dizer quem pediu. **Guia:** a frase falada vem primeiro; o comando é para quem não quer falar. |
| [Documento do X-Card](https://docs.google.com/document/d/1SB0jsx34bWHZWbnNIVVuMjhDkrdFGo1_hSC2BWPlI3A/mobilebasic) | Quem usa a carta não precisa explicar o motivo. | **Bot:** `/pausa` não pergunta o motivo e não entra no histórico com nome. |

## 2. Sete jogadores e gente nova

| Fonte | Ensina | Muda no projeto |
|---|---|---|
| [EN World: mestrando para sete](https://www.enworld.org/threads/running-a-7-player-group.568503/) | Dizer quem joga agora e quem vem depois, rolar ataque e dano juntos, e fora do combate passar por todos antes de o mais falante agir. | **Bot:** o aviso da vez já diz quem vem depois; falta **chamar** a pessoa. **Painel:** marca "já falou" por jogador. |
| [D&D Beyond: combate lento com grupo grande](https://www.dndbeyond.com/forums/dungeons-dragons-discussion/dungeon-masters-only/228171-how-to-handle-slow-combat-with-a-large-group-and) | Avisar o próximo antes da vez, juntar inimigos em blocos e oferecer opções a quem travou. | **Bot:** botão "Não sei o que fazer", com até três opções tiradas da ficha. |
| [Sly Flourish: combate mais rápido](https://slyflourish.com/tips_to_speed_up_combat.html) | Mostrar a ordem, usar dano médio dos monstros, sortear o alvo e dizer a CA depois de alguns ataques. | **Painel:** "Usar dano médio", "Sortear alvo" e "Mostrar CA para a mesa", todos opcionais. |
| [Folha de quem está começando](https://bamboo-trombone-tn5k.squarespace.com/a-players-perspective/player-resources-beginners-cheatsheet) | Na iniciativa o novato congela: não sabe quanto anda, que ações tem, nem que reações guardar. | **Bot:** cartão "Minha vez" na nova `/ficha`: andar, ação, ação bônus e reação, só com o que aquele personagem tem. |
| [Referência rápida oficial da Wizards, 2022 (PDF)](https://media.wizards.com/2022/dnd/downloads/dnd_turn_ref_2022.pdf) | Uma folha basta para a ordem do combate e as dez ações; ação bônus só existe quando algo da ficha a dá. | **Bot:** não mostrar "Ação bônus" vazia; dizer "Você não tem uma agora". A folha traz o texto de Ajudar trocado pelo de Esconder-se: não copiar dela. |
| [Regras Básicas de 2014: montar combates](https://www.dndbeyond.com/sources/dnd/basic-rules-2014/building-combat-encounters) | Com seis ou mais personagens, usa-se o multiplicador um degrau abaixo (0,5 para um monstro só). | **Painel:** cálculo de dificuldade que já conta os sete. |
| [Sly Flourish: montar combates](https://slyflourish.com/5e_encounter_building.html) | No nível 1, o limite sugerido é um monstro de ND 1/4 por personagem, um de ND 1/2 para cada dois ou um de ND 1 para cada quatro. | **Painel:** aviso "acima do sugerido para o nível 1" ao montar o combate. Avisa, nunca proíbe. |

## 3. Ferramentas parecidas

| Fonte | Ensina | Muda no projeto |
|---|---|---|
| [Avrae: código do combate](https://raw.githubusercontent.com/avrae/avrae/master/cogs5e/initiative/combat.py) | A mensagem da vez menciona o jogador, e uma opção menciona também o próximo. | **Bot:** fazer igual. Hoje `allowed_mentions` está desligado no `bot.py`: liberar só o usuário da vez e pôr a menção fora do quadro (embed). |
| [Avrae: combate do jogador](https://avrae.readthedocs.io/en/latest/cheatsheets/pc_combat.html) | O próprio jogador passa a vez, e ataca escrevendo o nome do ataque e o do alvo. | **Bot:** botão "Terminei" no aviso da vez, aceito só de quem joga ou do Mestre. Nada de digitar nomes. |
| [Avrae: combate do Mestre](https://avrae.readthedocs.io/en/latest/cheatsheets/dm_combat.html) | Esconde CA e PV dos monstros por padrão e dá duração em rodadas aos efeitos. | **Painel:** duração opcional nas condições, com aviso no fim. Esconder números nós já fazemos: manter. |
| [Fórum: começando com o Avrae](https://www.dndbeyond.com/forums/d-d-beyond-general/general-discussion/54674-avrae-on-a-discord) | Gente nova se perde nos comandos, e até quem tem prática esquece como começa. Conversa curta, de 2020. | **Bot:** reforça o item 1 do backlog: uma tela com botões vale mais que comando novo. |
| [Fórum: combate no Maps do D&D Beyond](https://www.dndbeyond.com/forums/d-d-beyond-general/d-d-beyond-feedback/209715-new-maps-encounters-feedback-thread) | Reclamam de não editar PV ali, de não abrir a ficha do monstro e de criaturas repetidas com o mesmo nome; elogiam o aviso da vez no alto da tela. | **Guia:** o número do monstro na Mesa é o mesmo escrito na peça do Owlbear ("Lobo 2"). |
| [Arcane Eye: comparação de rastreadores](https://arcaneeye.com/dm-tools-5e/best-dnd-5e-initiative-tracker/) | O Improved Initiative agrada pelo link em que os jogadores veem a ordem; pesa contra ele prender os dados a um navegador e exigir aprendizado. | **Painel:** link só de leitura com ordem, vez e rodada. Os nossos dados já ficam no banco. |
| [Improved Initiative: pedidos no GitHub](https://github.com/cynicaloptimist/improved-initiative/issues) | Pedem espaços de magia, passivas, nomes para criaturas repetidas e um tutorial melhor; há relato de ordem errada na tela dos jogadores. | **Painel:** espaços e passivas já temos. A tela dos jogadores deve ler a mesma ordem da Mesa, sem cópia. |

## 4. Owlbear Rodeo

| Fonte | Ensina | Muda no projeto |
|---|---|---|
| [Dynamic Fog, do próprio Owlbear](https://extensions.owlbear.rodeo/dynamic-fog) | Cria paredes a partir da névoa desenhada, com portas que abrem com um clique e luz presa à peça. | **Guia:** extensão recomendada para a névoa. **Bot:** a luz de cada peça sai da visão no escuro escrita na ficha. |
| [Owlbear 2.4: novidades](https://blog.owlbear.rodeo/owlbear-rodeo-2-4-release-notes/) | O Forecast desenha a névoa sozinho; está em beta e começou só no plano Bestling. | **Guia:** passo opcional do preparo. Conferir antes se o plano do Mestre tem. |
| [Cubold: preparar mapas no Owlbear](https://cuboldgaming.com/blogs/gaming/owlbear-rodeo-battle-maps-complete-setup-guide-for-dungeon-masters) | Antes da sessão: ver a prévia da névoa, conferir permissões e peças escondidas, e abrir a sala em outra janela para ver o que o jogador vê. | **Painel:** lista "Antes da sessão" com esses passos e os nossos (fichas atualizadas, jogadores ligados, grupos prontos). |
| [Clash!](https://extensions.owlbear.rodeo/clash) | Faz combate dentro do Owlbear, esconde dados do inimigo e manda as próprias rolagens ao Discord por webhook. | **Guia:** não usar junto da nossa Mesa: seriam duas ordens e duas vidas para manter. |
| [Initiative Tracker, do Owlbear](https://extensions.owlbear.rodeo/initiative-tracker) | Lista simples de ordem, que o Mestre e os jogadores veem. | **Guia:** plano B se o bot cair. No dia a dia, evitar: seria passar cada turno duas vezes. |
| [Dragon Disco](https://dragon-disco.pages.dev/about/) | Já mostra dentro do Owlbear a ordem, a rodada, a vida e as condições vindas do Avrae, e o Mestre escolhe o que aparece. | **Extensão (backlog 6):** a ideia é viável. A nossa seria menor: só ordem, vez e rodada. |
| [Blog do Owlbear: como se faz uma extensão](https://blog.owlbear.rodeo/building-an-extension-for-owlbear-rodeo-2-0/) | Cada parte de uma extensão é uma página web hospedada por quem a fez. | **Extensão:** a tela dos jogadores feita para o navegador pode ser a mesma aberta no Owlbear. |
| [External Links](https://github.com/GravityDeficient/obr-external-links) | Prende um link a uma peça, que o jogador abre numa janela dentro do Owlbear. | **Guia:** teste barato antes da extensão própria: prender o link só de leitura a uma peça. |
| [GM Vault](https://extensions.owlbear.rodeo/gm-vault) | Abre páginas do Notion no Owlbear, só para o Mestre, e mostra uma imagem aos jogadores quando ele manda. | **Guia:** opção para entregar cartas e documentos. Pede um token do Notion: dar acesso só às páginas necessárias. |

## O que não deu para confirmar

- A documentação do Owlbear (docs.owlbear.rodeo) barrou a leitura automática. Falta uma pessoa ler a parte de extensões antes de começar a nossa.
- Nenhum vídeo foi usado: a busca não trouxe vídeo com transcrição sobre esse assunto.

## As 8 melhores ideias para a próxima sessão

Do maior para o menor valor. A regra de todas: **Owlbear é lugar, Discord é jogada, Mesa é segredo e conta.** Nada é marcado em dois lugares.

1. **Chamar quem joga e quem vem depois.** O aviso da vez menciona o jogador e diz ao próximo "prepare-se".
   *Com o Owlbear:* o jogador fica olhando o mapa, e a notificação do Discord avisa a hora de agir.
2. **Cartão "Minha vez" na nova `/ficha`.** Quanto anda, ação, ação bônus e reação daquele personagem, com botões, e "Não sei o que fazer".
   *Com o Owlbear:* ele move a peça no mapa e escolhe a ação no cartão, que mostra o deslocamento em metros e em quadrados.
3. **Aviso de combate perigoso.** Ao montar o combate, a Mesa compara os monstros com sete personagens do nível atual.
   *Com o Owlbear:* o Mestre ajusta a quantidade na Mesa primeiro e só depois põe as peças no mapa.
4. **Guia de uma página, com a lista "Antes da sessão".** Quem faz o quê em cada ferramenta e o que conferir.
   *Com o Owlbear:* inclui prévia da névoa, peças escondidas, nomes numerados e a sala aberta como jogador.
5. **`/pausa` e linhas e véus.** Aviso sem nome para a mesa e uma lista que o Mestre vê ao preparar.
   *Com o Owlbear:* todos param de mexer nas peças; se preciso, o Mestre troca para uma cena neutra.
6. **Botão "Terminei".** Quem joga passa a própria vez, e o Mestre pode voltar.
   *Com o Owlbear:* o Mestre fica no mapa movendo monstros, sem ir à Mesa a cada turno.
7. **Turno rápido dos monstros.** Dano médio e alvo sorteado, só quando o Mestre quiser.
   *Com o Owlbear:* o Mestre vê no mapa quem está ao alcance, marca esses alvos na Mesa, e ela sorteia entre eles.
8. **Ordem só de leitura para os jogadores.** Link com ordem, vez e rodada, sem vida nem CA de monstro.
   *Com o Owlbear:* primeiro o link preso a uma peça; se a mesa gostar, vira a extensão do backlog 6. Monstro ainda escondido no mapa não pode aparecer nessa lista.


## Tela de quem joga e link de escrita (29/12/2026)

As páginas foram lidas por uma ferramenta que resume. A tela é só uma proposta: nada foi construído.

- [Fifth Edition Character Sheet](https://apps.apple.com/app/id967650851): elogiam a tela limpa e reclamam que falta o texto das magias. Muda: a magia se lê na própria lista.
- [Fight Club 5th Edition](https://apps.apple.com/us/app/fight-club-5th-edition/id901057473): bom como ficha no celular, mas várias tarefas não são óbvias. Muda: só quatro partes, com nome escrito.
- [Pathbuilder 2e](https://apps.apple.com/us/app/pathbuilder-2e/id6740821064): explica no lugar para quem começa, mas falha com leitor de tela. Muda: a condição já diz o que muda, e todo botão tem nome.
- [EN World, melhor aplicativo de ficha](https://www.enworld.org/threads/best-character-sheet-app.612209/): um jogador leva à mesa só um resumo das suas ações. Muda: o turno em quatro linhas.
- [MDN, manter a tela acesa](https://developer.mozilla.org/en-US/docs/Web/API/Screen_Wake_Lock_API): o navegador permite, mas solta ao trocar de aba. Muda: botão opcional no celular.
- [W3C, tamanho do toque](https://www.w3.org/WAI/WCAG22/Understanding/target-size-enhanced.html): alvo de 44 por 44. Muda: é o mínimo de tudo que se toca.
- [Vercel Hobby](https://vercel.com/docs/plans/hobby) e [Neon](https://neon.com/docs/introduction/plans): limites do plano grátis. Muda: a folha para sozinha com a aba escondida.
- [Ice5e, link de escrita](https://ice5e.com/help/sharing#write-link-for-your-tools): o formato que `icebot/link.py` usa. O site avisa que ele pode mudar sem aviso.
