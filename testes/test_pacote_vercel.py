"""O que vai para o Vercel: liga lá com o que é enviado, e diz quanto demorou para acordar."""
import json
import os
import re
import shutil
import subprocess
import sys
from fnmatch import fnmatch

from test_bot import RAIZ
from test_nuvem import assinado, mesa, servidor  # noqa: F401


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


# --- o que é enviado -----------------------------------------------------------
def test_o_servidor_nao_instala_o_que_so_serve_para_testar():
    """O Vercel instala o requirements.txt da raiz (e, antes dele, os "frozen"). O requirements-dev.txt é só do PC."""
    servidor, pc = ((RAIZ / n).read_text("utf-8").split() for n in ("requirements.txt", "requirements-dev.txt"))
    assert not [p for p in servidor if p.startswith("pytest")]
    assert "\n".join(pc).startswith("-r\nrequirements.txt") and [p for p in pc if p.startswith("pytest")]
    assert not [n for n in ("requirements.frozen.txt", "requirements-frozen.txt", "pyproject.toml", "Pipfile", "uv.lock") if (RAIZ / n).exists()]


def enviados() -> list[str]:
    """Os arquivos do Git, menos o que o vercel.json e o .vercelignore deixam de fora."""
    fora = json.loads((RAIZ / "vercel.json").read_text("utf-8"))["functions"]["api/index.py"]["excludeFiles"].strip("{}").split(",")
    fora = [f.removesuffix("/**") for f in fora] + (RAIZ / ".vercelignore").read_text("utf-8").split()
    todos = subprocess.run(["git", "ls-files"], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", check=True).stdout.splitlines()
    return [a for a in todos if not any(fnmatch(a, f) or a.startswith(f + "/") for f in fora) and (RAIZ / a).exists()]


def test_so_vai_o_necessario_e_ele_basta_para_responder(tmp_path):
    lista = enviados()
    assert not [a for a in lista if a.startswith(("testes/", "docs/", "banco/", "web/", "ferramentas/")) or a in ("dados/regras.json", "requirements-dev.txt")]
    for a in lista:
        (tmp_path / a).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(RAIZ / a, tmp_path / a)
    saida = ligar(tmp_path, "from icebot import nuvem\nachado = nuvem.buscar('agarrar')['achados'][0]\n"
                            "print('serviu', achado['nome'], bool(nuvem.regra(achado['id'])['texto']), len(nuvem.buscar('')['achados']))", VERCEL="1")
    assert "serviu Agarrar" in saida and saida.rstrip().endswith("True 10")


# --- o que o navegador guarda ----------------------------------------------------
def cabecalhos(caminho: str) -> dict[str, str]:
    """O que o vercel.json põe neste endereço, juntando todas as regras que servem para ele."""
    regras = json.loads((RAIZ / "vercel.json").read_text("utf-8"))["headers"]
    pares = [(c["key"], c["value"]) for r in regras if re.fullmatch(r["source"], caminho) for c in r["headers"]]
    assert len(pares) == len(dict(pares)), "duas regras para o mesmo cabeçalho"
    return dict(pares)


SEGURANCA = {"Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; "
                                        "font-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
             "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer"}


def test_so_os_arquivos_com_nome_unico_ficam_guardados():
    """O nome dos arquivos de /assets/ muda quando o conteúdo muda. As páginas e a API têm sempre o mesmo nome: guardadas, ficariam velhas."""
    assert cabecalhos("/assets/index-B968F16u.js") == SEGURANCA | {"Cache-Control": "public, max-age=31536000, immutable"}
    for caminho in ("/", "/index.html", "/mesa.html", "/api", "/api/index", "/outra/assets/x.js", "/assetsx.js"):
        assert cabecalhos(caminho) == SEGURANCA, caminho


def test_so_a_pasta_do_owlbear_abre_dentro_do_owlbear():
    """Uma letra errada aqui deixaria a Mesa do Mestre abrir dentro de outro site."""
    aberta = SEGURANCA | {"Content-Security-Policy": SEGURANCA["Content-Security-Policy"].replace("frame-ancestors 'none'", "frame-ancestors https://www.owlbear.rodeo")}
    for caminho in ("/owlbear/index.html", "/owlbear/manifest.json", "/owlbear/icone.svg", "/owlbear/"):
        assert cabecalhos(caminho) == aberta, caminho
    for caminho in ("/", "/index.html", "/mesa.html", "/api", "/api/index", "/owlbear", "/owlbear.html", "/owlbearx/index.html", "/Owlbear/index.html",
                    "/x/owlbear/index.html", "/mesa.html/owlbear/"):
        assert cabecalhos(caminho) == SEGURANCA, caminho
    assert cabecalhos("/assets/owlbear-B968F16u.js")["Content-Security-Policy"] == SEGURANCA["Content-Security-Policy"]


def test_as_duas_regras_de_seguranca_nunca_se_cruzam():
    """Não está escrito em lugar nenhum qual vence quando duas regras dão o mesmo cabeçalho. Então todo endereço cai em uma, e só em uma."""
    regras = [r["source"] for r in json.loads((RAIZ / "vercel.json").read_text("utf-8"))["headers"] if any(c["key"] == "Content-Security-Policy" for c in r["headers"])]
    partes = ("", "owlbear", "owlbear/", "/", "a", ".html", "mesa", "api", "assets/", "?")
    for caminho in {"/" + a + b + c for a in partes for b in partes for c in partes}:
        assert sum(bool(re.fullmatch(r, caminho)) for r in regras) == 1, caminho


def test_nome_dos_arquivos_da_pagina_continua_unico():
    """Nome fixo em /assets/ prenderia a versão velha no navegador por um ano."""
    assert "FileNames" not in (RAIZ / "web/vite.config.js").read_text("utf-8") and not (RAIZ / "web/public/assets").exists()


def test_a_api_nunca_fica_guardada(servidor):  # noqa: F811 (o pytest pede o nome do fixture)
    corpo = b'{"type": 1}'
    for metodo, caminho, manda, extra in (("GET", "/api?busca=agarrar", None, {}), ("GET", "/api?regra=abc", None, {}), ("GET", "/api?rota=estado", None, {}),
                                          ("POST", "/api", corpo, {}), ("POST", "/api", corpo, assinado(corpo)), ("POST", "/api?sair", b"", {"X-Painel": "1"})):
        assert servidor(metodo, caminho, manda, **extra)[2]["Cache-Control"] == "no-store", caminho
