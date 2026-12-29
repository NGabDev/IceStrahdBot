# Relatório da manhã · 29/12/2026

## Para quem joga

- **`/ficha` abre uma tela com botões.** Atacar, Testar, Resistir, Magias, Habilidades, Itens e Regras, quase sem digitar.
- **Meu turno** diz o que dá para fazer. **Terminei** passa a vez, e o bot chama quem joga agora.
- **Habilidades** em português, com os usos que restam e o descanso.
- **Pausa** avisa a mesa sem dizer quem pediu. **Ajuda** explica os termos.
- Com 0 PV, o botão do teste contra a morte aparece primeiro. Subir de nível ganha um aviso, que a pessoa conta à mesa se quiser.

## Para o Mestre

- **`/combate` por botões**, com os grupos de monstros prontos.
- **Mesa:** PV continuam depois da luta, dano em área, concentração, duração das condições, descanso, turno rápido dos monstros e aviso de combate perigoso.
- **Mandar para o Ice5e:** o Ice5e atendeu ao pedido. PV, condições e exaustão vão como sugestão, e o jogador aceita na ficha dele. Espaços de magia não vão.
- **Owlbear:** uma janelinha mostra a ordem e a vez dentro da sala. Guia em `docs/OWLBEAR.md`.

## Testes

- 1.884 testes automáticos: todos passaram. Sorteios de uso (jogador, nuvem e combate): sem erro.
- **Ice5e de verdade, com o personagem de teste:** PV, condição e exaustão chegaram, foram aceitos e depois desfeitos. O link de escrita dele foi desligado no fim.
- Roteiros de clique da Mesa no Chrome, em tamanho de notebook e de celular: sem erro.
- No Discord de verdade, só abrimos as telas de `/ficha` e `/combate` no canal de teste. Nada foi rolado.
- **Não testado:** envio ao Ice5e saindo do Vercel (o teste saiu do PC), celular de verdade, sala de verdade do Owlbear e uma sessão com sete pessoas ao mesmo tempo.

## No ar

- Mesa: https://ice-strahd-bot.vercel.app/mesa.html (entre por `/mestre painel`).
- Versão publicada: 7e8b08f. Tempo de resposta: perto de 0,45 s; quase 2 s quando o bot estava parado.
- Para voltar: `git revert -m 1 7e8b08f` no ramo `teste-vercel` e enviar. A versão de antes desta noite é `ce3a66c`.

## Para conferir em 10 minutos

1. No canal de teste do Discord, abra `/ficha`, ataque com uma arma e toque em **Meu turno**.
2. Abra **Habilidades** e veja se os nomes e os usos batem com a ficha.
3. Em `/mestre painel`, abra a Mesa e olhe **Visão geral**.
4. No Owlbear, instale a extensão pelo guia e veja se a ordem aparece.
5. Abra a mesma sala no celular.

## Decisões já tomadas, do jeito mais simples

1. **Só quem joga agora recebe notificação.** O próximo aparece pelo nome.
2. **O envio ao Ice5e é por botão**, e não sozinho a cada golpe.
3. **A tela web dos jogadores não foi construída.** Só há o desenho. Recomendação: usar a `/ficha` nova numa sessão antes de decidir.

## Próximos

- Cada jogador liga o link de dados e o link de escrita: no Ice5e, **Compartilhar** > **Ferramentas**.
- Repetir de propósito um cartão que o jogador ignorou por engano.
- Uso numa sessão com a mesa toda, para achar o que ainda atrapalha.
