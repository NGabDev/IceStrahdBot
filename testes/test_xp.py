"""XP de cada nível: o do bot tem de ser o do livro (PDF 16), que fica fora do repositório."""
import json
import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
LIVRO = RAIZ.parent / "versoes"


def tabela_do_bot(texto: str) -> dict[int, tuple[int, int]]:
    return {int(n): (int(xp.replace(".", "")), int(b)) for n, xp, b in re.findall(r"\*\*Nível (\d+):\*\* ([\d.]+) XP, \+(\d)", texto)}


def tabela_do_livro(leitura: str) -> dict[int, tuple[int, int]]:
    texto = (LIVRO / leitura / "pagina_016.txt").read_text("utf-8")
    return {int(n): (int(re.sub(r"\D", "", xp)), int(b)) for xp, n, b in re.findall(r"^\W*(\d[\d,.]*)[ |]+(\d+)[ |]+\+(\d)\W*$", texto, re.M)}


@pytest.mark.skipif(not LIVRO.exists(), reason="o livro não está neste computador")
def test_xp_de_cada_nivel_igual_ao_do_livro():
    dados = json.loads((RAIZ / "dados" / "regras_banco.json").read_text("utf-8"))
    paginas = dados if isinstance(dados, list) else next(v for v in dados.values() if isinstance(v, list))
    bot = tabela_do_bot(next(p["texto"] for p in paginas if "Character Advancement" in p["nome"]))
    assert sorted(bot) == list(range(1, 21))
    livro = tabela_do_livro("embutido")  # a leitura por OCR lê o nível 11 como 1
    livro.pop(1, None)
    assert sorted(livro) == list(range(2, 21))
    assert {n: bot[n] for n in livro} == livro
    assert bot[1] == (0, 2)
