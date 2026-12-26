# Checagem da tradução: classes_a, classes_b, regras_tracos e equipamento

- **Entradas conferidas:** 621 de 621 (classes_a 122, classes_b 144, regras_tracos 129, equipamento 226): 474 traduzidas e 147 `coberto_por`.
- **Comparadas com:** o original do SRD, o livro (`../texto`) e a errata oficial de 2014, lida inteira.
- **Correções:** 16 entradas. Grave: 0. Média: 14. Leve: 2.
- **`conferir.py`:** OK nos quatro lotes depois das correções.

## Correções

### Média: errata que muda a regra e estava sem aviso
O texto já estava com a regra corrigida. Faltava avisar, porque a impressão antiga do livro diz outra coisa.

1. **543, 554, 557 e 560, Canção de Descanso (d6, d8, d10, d12):** a cura extra é só para quem gasta Dados de Vida.
2. **757, Conjuração Flexível (criar espaços):** o espaço criado some no fim do descanso longo.
3. **767, Magia Duplicada:** a magia precisa ser incapaz de ter mais de um alvo no nível atual.
4. **770, Afinidade Elemental:** o Carisma entra em uma jogada de dano.
5. **832, Evocação Potencializada:** a Inteligência entra em uma jogada de dano.
6. **833, Sobrecarga:** só magias de 1º a 5º nível; truques ficam de fora.
7. **134, Visão e luz:** fica como cego quem tenta ver algo na área muito obscurecida, não quem está dentro dela.

### Média: conteúdo
8. **142, Descansar:** o corpo só falava dos aventureiros. Agora inclui "outras criaturas", como na errata, com aviso.
9. **681, Destruição Divina Aprimorada:** o aviso dizia só que a frase foi apagada e parecia que os danos deixaram de se somar. Agora diz que os dois valem no mesmo acerto.
10. **952, Estrepes:** custo de 5 pc é o de uma unidade. Agora "1 po por saco com 20 (5 pc cada)", como no livro. Corrigido em `equipamento.py`.
11. **1097, Sela Exótica:** peso de 50 lb na base do SRD; o livro diz 40 lb. Corrigido em `equipamento.py`, com a nota do engano.

### Leve
12. **740, Elusivo:** sujeito ambíguo. Agora "enquanto você não estiver incapacitado".
13. **556, Segredos Mágicos:** "de qualquer classe" virou "de quaisquer classes (podem ser de classes diferentes)", como na errata.

## Conferido sem mudança

- **`coberto_por` (147 entradas, 64 páginas):** a página indicada diz tudo o que importa; nenhuma precisa de tradução.
- **Acréscimos dos tradutores confirmados no livro:** resumos de conjuração de Bardo, Clérigo e Feiticeiro, tabela do Monge, dano por ancestral dracônico, custo dos espaços de magia, limites de Destruir Mortos-Vivos e pré-requisitos das invocações.
- **Defletir Projéteis (641):** a errata já está no livro usado; não precisa de aviso.
- **Equipamento:** preços, pesos, danos, propriedades e distâncias batem com as tabelas, fora os itens 10 e 11. A leitura da coluna de preço das armas está incompleta no texto do livro (PDF 150): as armas sem preço legível foram conferidas só contra a base do SRD.

## Fora dos arquivos que posso editar

- **"Tamanho, espaço e espremer-se" (`dados/regras_notion.json`):** o corpo ainda diz "Se cinco criaturas Grandes"; o certo é quatro. O bot já troca na exibição (`icebot/regras.py`, ACERTOS); falta só na origem.
- **Entangle tem dois nomes:** *Emaranhar* na tradução das magias e "constrição" na página "Círculo da Terra" e em `icebot/regras.py`. Vale escolher um.
