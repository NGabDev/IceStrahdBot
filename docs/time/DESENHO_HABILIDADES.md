# Desenho: Habilidades, com os usos

Quem usa: o jogador, na `/ficha`. É a maior falta apontada pela pesquisa: Fúria, Forma Selvagem e Cura pelas Mãos são o que torna cada personagem especial, e a tela não tem lugar para elas.

## Telas

**Início:** botão `💪 Habilidades` ao lado de Magias, e até dois recursos com número, só para quem tem.
```
💪 Fúria 2 de 2 · volta no descanso longo
```
**Habilidades:**
```
💪 Habilidades
Fúria ●● 2 de 2 · volta no descanso longo          [Usar]
Cura pelas Mãos: 10 de 10 pontos · descanso longo   [Usar]
menu: Ler uma habilidade (classe, subclasse, raça, talento)
[🌙 Descanso] [⬅️ Voltar]
```
- **Usar** gasta 1. Onde o recurso é um monte de pontos (Cura pelas Mãos), abre uma janela "Quantos pontos?".
- O que acabou fica como "0 de 2" com o botão apagado; não some.
- **Ler** mostra a página da nossa base. Nada é gasto ao ler.

## De onde vem

1. `classResources.resources` (nome, resta, máximo, quando volta) e os `uses` de cada traço. O mesmo recurso aparece nos dois lugares na ficha do Paladino, com números diferentes (0 e 10): vale o de `classResources`, que é o contador que o Ice5e mostra. **VERIFICAR** com uma ficha recém-gasta.
2. O gasto feito no bot fica guardado como os espaços de magia (`combate.gastos`): por personagem e pela versão da ficha. Ficha nova do Ice5e volta a mandar.
3. **A página certa, ou nenhuma.** Testei os 80 traços das fichas na busca comum, e ela erra: "Ram" (chifrada) trouxe aríete portátil, "Lucky" (raça) trouxe o talento Sortudo, "Archer" trouxe estilo de luta. Então só vale página cujo nome em inglês seja **igual** ao do traço e cujo tipo combine (classe com a classe da ficha, raça, talento). Sem página, mostrar a descrição que vem na ficha, com o aviso "texto da ficha, em inglês"; sem descrição, só o nome.

## Aceite

- Nenhum traço abre página de outra coisa: teste com os nomes acima e com todos os traços do SRD que a base tem.
- Gastar com dois toques seguidos gasta um; gastar em duas cópias do bot gasta o certo.
- Atualizar uma ficha igual não devolve os usos.
- Quem não tem recurso não vê linha vazia.
- Fúria usada liga a opção Fúria do menu Somar? **Não nesta versão**: a pessoa escolhe em cada ataque, porque o bônus só vale corpo a corpo com Força.
- Funciona no PC e na nuvem.
