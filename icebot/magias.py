"""Lê a página de uma magia: o teste de resistência e os dados que ela rola. Tudo sai do texto da base de regras."""
import re

from . import luta

_ATRIBUTO = "Força|Destreza|Constituição|Inteligência|Sabedoria|Carisma"
_SALVA = re.compile(rf"[Tt]este de resistência(?::\*\*| de) \**({_ATRIBUTO})")
_DADO = re.compile(r"(\d+)d(\d+)(?: ?\+ ?(?:(\d+)(?!d|\d)|((?:o )?seu modificador[^*.,;]*?conjuração)))?")
_OUTROS_NOMES = {"cortante": "corte", "perfurante": "perfuração", "contundente": "concussão", "trovejante": "trovão", "venenoso": "veneno"}
_TIPO = re.compile(rf"^\W*(?:de )?(?:dano )?(?:de )?({'|'.join((*luta.TIPOS, *_OUTROS_NOMES))})\b")


def _do_truque(linha: str, nivel: int, lados: str) -> int | None:
    """Quantos dados o truque rola neste nível. None: a frase não diz de um jeito que dê para ler."""
    passos = {int(n): int(q) for q, d, n in re.findall(r"(\d+)d(\d+) no (\d+)º", linha) if d == lados}
    return max((q for n, q in passos.items() if n <= nivel), default=None)


def ler(texto: str, nivel: int, mod: int | None) -> dict:
    """{salva, metade, rolagens: [{dados, para: dano|cura|temporarios|outro, tipo}]}. O que não dá para calcular fica de fora: o texto está na tela."""
    corpo = texto.split("\n__")[0].partition("\n")[2]  # sem o cabeçalho e sem Erros comuns e Exemplo
    cresce = next((li for li in corpo.split("\n") if "Aumento do truque" in li), "")
    corpo = "\n".join(li for li in corpo.split("\n") if not re.match(r"^\W*(?:Em níveis superiores|Aumento do truque)", li))
    salva = next((m[1] for m in _SALVA.finditer(corpo) if "vantagem" not in corpo[max(0, m.start() - 25):m.start()]), "")
    rolagens = []
    for linha in corpo.split("\n"):
        for m in _DADO.finditer(linha):
            quantos, depois = int(m[1]), linha[m.end():]
            if m[4] and mod is None or re.match(r"\W*×", depois):
                continue
            if cresce and nivel >= 5 and not (quantos := _do_truque(cresce, nivel, m[2])):
                continue
            soma = int(m[3]) if m[3] else mod if m[4] else 0
            tipo = _TIPO.match(depois)
            para = "temporarios" if re.match(r"\W*PV temporários", depois) else "cura" if "recuper" in linha[:m.start()] and re.match(r"\W*(?:em |de )?PV", depois) else "dano" if tipo else "outro"
            r = {"dados": f"{quantos}d{m[2]}" + (f"{soma:+d}" if soma else ""), "para": para, "tipo": _OUTROS_NOMES.get(tipo[1], tipo[1]) if tipo else ""}
            if r not in rolagens:
                rolagens.append(r)
    return {"salva": salva, "metade": bool(re.search(r"[Ss]ucesso: metade|metade no sucesso|metade d(?:esse|o) dano", corpo)), "rolagens": rolagens[:4]}
