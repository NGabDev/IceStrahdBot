"""Roda a bateria em partes simultâneas. Uso: python testes/rodar.py [--tudo]

Sem opção: todos os testes do pytest (uns 20 segundos).
--tudo: inclui os de testes/extras, que usam as fichas reais desta pasta sem alterá-las (cerca de 1 minuto e meio).
Termina com código 1 se qualquer parte falhar ou se algum teste ficar fora das partes.
"""
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
TB = "testes/test_bot.py"
PARTES = [[TB, "-k", "perguntas"], [TB, "-k", "toda_pagina_cabe"], *([TB, "-k", f"toda_pagina_e_achada and parte{i}"] for i in range(4)),
          [TB, "-k", "not perguntas and not toda_pagina_cabe and not toda_pagina_e_achada"], *([*sorted(f"testes/{a.name}" for a in (RAIZ / "testes").glob("test_*.py") if a.name != "test_bot.py")[i::3]] for i in range(3))]
EXTRAS = [["caos.py", "1", "5000"], ["caos.py", "2", "5000"], ["contas.py", "1"], ["quedas.py", "1"], ["privacidade.py"], ["link_caos.py", "1", "10"], ["combate_caos.py", "1", "10"], ["nuvem_caos.py", "1", "10"], ["ficha_caos.py", "1", "10"],
          *(["estrago.py", str(i), "8"] for i in range(8))]
JUNTOS = max(2, min(10, (os.cpu_count() or 4) - 2))  # deixa folga para o bot e o resto do PC


def rodar(comando: list[str]) -> tuple[int, str]:
    r = subprocess.run([sys.executable, *comando], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env={**os.environ, "PYTHONIOENCODING": "utf8"})
    return r.returncode, r.stdout + r.stderr


def main() -> int:
    ruim = passaram = pulados = 0
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp, ThreadPoolExecutor(JUNTOS) as fila:
        pytest = ["-m", "pytest", "-q", "-p", "no:cacheprovider"]
        comandos = [(" ".join(p).replace("testes/test_", "").replace(".py", ""), [*pytest, "--basetemp", f"{tmp}/{i}", *p]) for i, p in enumerate(PARTES)]
        if "--tudo" in sys.argv:
            comandos += [(" ".join(e), [f"testes/extras/{e[0]}", *e[1:]]) for e in EXTRAS]
        for (nome, _), (codigo, saida) in zip(comandos, fila.map(rodar, [c for _, c in comandos])):
            passaram += sum(map(int, re.findall(r"(\d+) passed", saida)))
            pulados += sum(map(int, re.findall(r"(\d+) skipped", saida)))
            ruim += codigo != 0
            fim = saida.strip().splitlines()[-1:] or ["sem saída"]
            print(("ok   " if codigo == 0 else "FALHA"), nome, "|", fim[0][:150])
            if codigo:
                print("\n".join(l for l in saida.splitlines() if re.match(r"E  |FAILED|ERROR|\w*Error", l))[:3000] or saida[-1500:])
        total = int(re.search(r"(\d+) tests? collected", rodar([*pytest, "--collect-only", "testes"])[1])[1])
    completo = passaram + pulados == total
    if not completo:
        print(f"FALHA: {total} testes existem, mas {passaram} passaram")
    print("TUDO PASSOU" if not ruim and completo else "HOUVE FALHA", f"({passaram} de {total}" + (f", {pulados} pulados)" if pulados else ")"))
    return int(bool(ruim) or not completo)


if __name__ == "__main__":
    sys.exit(main())
