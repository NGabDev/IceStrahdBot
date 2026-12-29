"""O que vai para o Vercel: liga lá com o que é enviado, e diz quanto demorou para acordar."""
import os
import re
import subprocess
import sys

from test_bot import RAIZ


# --- acordar -------------------------------------------------------------------
def ligar(pasta, codigo="", **ambiente) -> str:
    """Carrega o servidor num programa novo, como o Vercel faz. O banco inventado recusa na hora; nada sai deste PC."""
    limpo = {k: v for k, v in os.environ.items() if not k.startswith(("DISCORD_", "DATABASE_", "PG", "GUILD_", "VERCEL"))}
    r = subprocess.run([sys.executable, "-c", "import api.index\n" + codigo], cwd=pasta, capture_output=True, text=True, encoding="utf-8", timeout=60,
                       env=limpo | {"PYTHONIOENCODING": "utf8", "DATABASE_URL": "postgresql://segredo:senha@127.0.0.1:1/x", **ambiente})
    assert r.returncode == 0, r.stderr[-1500:]
    return r.stdout


def test_ao_acordar_conta_quanto_demorou_e_mais_nada():
    linhas = [li for li in ligar(RAIZ, VERCEL="1").splitlines() if li.startswith("acordou")]
    assert len(linhas) == 1
    # a linha inteira é texto fixo e números: não há onde entrar nome, ficha ou endereço
    n = re.fullmatch(r"acordou: (\d+) ms carregando \(banco (\d+), bot (\d+)\), (\d+) ms de processador", linhas[0])
    assert n and int(n[1]) > 0 and abs(int(n[1]) - int(n[2]) - int(n[3])) <= 2


def test_no_pc_nao_escreve_a_linha():
    assert "acordou" not in ligar(RAIZ)
