# Checagem independente da tradução

Você não traduziu isto: desconfie de tudo. Compare cada entrada de `banco/traducao/prontos/<lote>.json` com o original em `banco/traducao/lotes/<lote>.json` (mesmo `id`), frase por frase.
Valem os limites de `banco/traducao/INSTRUCOES.md`, com esta mudança: você **pode editar** os arquivos `prontos/` dos lotes que recebeu. Nenhum outro arquivo do projeto, exceto o relatório.

Procure, nesta ordem:
1. **Errata oficial de 2014** em `banco/traducao/errata_oficial.txt` (texto oficial; leia inteiro). A tradução tem de seguir a versão corrigida. Mudança que afeta o jogo: aviso `⚠️ **Correção oficial (errata):** ...` no topo e corpo igual à correção.
2. **Regra trocada:** quem faz o teste, atributo, sucesso/falha, ação/ação bônus/reação, começo/fim do turno, "cada"/"uma", "ou"/"e", limite, duração, recarga, "não" perdido, exceção cortada.
3. **Cabeçalho das magias:** escola, nível, tempo, alcance, componentes e custo, duração, concentração, ritual, classes. Se o original for suspeito, confira no livro (`../texto/*.txt`).
4. **`coberto_por`:** a página apontada diz mesmo tudo o que importa? Se não, traduza.
5. **Português:** sobra de inglês, termo diferente do resto do bot (`banco/pacotes/`), frase que um jogador não entenderia.

Corrija direto o que estiver errado, sem reescrever o que está certo. `conferir.py` precisa continuar OK. Relatório em `banco/checagem/traducao_<lotes>.md`: uma linha por correção, com gravidade (grave = muda o resultado na mesa; média; leve). Resposta final em até 10 linhas: entradas conferidas, contagem por gravidade, dúvidas.
