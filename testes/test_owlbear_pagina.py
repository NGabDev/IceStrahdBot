"""A página da janelinha do Owlbear, sem abrir o navegador. Quem abre, dentro de um Owlbear de mentira, é testes/extras/owlbear.mjs."""
import json
import re
import shutil
import subprocess

import pytest

from test_bot import RAIZ

FONTE, PUBLICO = RAIZ / "web/src/owlbear", RAIZ / "web/public/owlbear"


def test_manifesto():
    m = json.loads((PUBLICO / "manifest.json").read_text("utf-8"))
    assert m["manifest_version"] == 1 and len(m["name"]) <= 45 and len(m["description"]) <= 128 and re.fullmatch(r"\d+\.\d+\.\d+", m["version"])
    a = m["action"]
    assert (a["popover"], a["width"], a["height"]) == ("/owlbear/index.html", 280, 320) and a["title"] == m["name"]
    assert "background_url" not in m and "permissions" not in m  # não roda escondida nem pede nada ao navegador
    for icone in (m["icon"], a["icon"]):
        assert icone.startswith("/owlbear/") and (PUBLICO / icone.removeprefix("/owlbear/")).is_file(), icone


def test_a_pagina_entra_no_pacote_e_obedece_a_politica():
    assert '"owlbear/index.html"' in (RAIZ / "web/vite.config.js").read_text("utf-8")
    html = (RAIZ / "web/owlbear/index.html").read_text("utf-8")
    assert re.findall(r"<script[^>]*>(.*?)</script>", html, re.S) == [""] and "style" not in html and " on" not in html.replace(" on-", "")
    for svg in PUBLICO.glob("*.svg"):
        assert "<script" not in svg.read_text("utf-8") and "<style" not in svg.read_text("utf-8")


def test_a_janelinha_nao_leva_nada_da_mesa_do_mestre():
    fontes = {a.name: a.read_text("utf-8") for a in FONTE.iterdir()}
    codigo = "\n".join(t for n, t in fontes.items() if not n.endswith(".css"))
    assert "/mesa" not in "\n".join(re.findall(r"""(?:from|import)\s*\(?["'](.+?)["']""", codigo))
    assert "dangerouslySetInnerHTML" not in codigo and "localStorage" not in codigo and "rota=" not in codigo
    assert re.findall(r"/api\?\w+", codigo) == ["/api?sala"] and "POST" not in codigo  # um endereço só, e só leitura
    assert "http" not in "\n".join(fontes.values())
    assert "<form" not in codigo  # um iframe mais fechado pode engolir o envio de formulário


def test_so_o_codigo_da_sala_e_guardado_no_owlbear():
    """Tudo o que se guarda lá fica à vista dos jogadores."""
    codigo = "\n".join(a.read_text("utf-8") for a in FONTE.glob("*.js*"))
    assert re.findall(r"set\w*Metadata\((.+?)\)", codigo) == ["{ [CHAVE]: novo }"]
    assert "scene" not in codigo and "broadcast" not in codigo


def test_quando_reler_e_quando_parar():
    if not (node := shutil.which("node")):
        pytest.skip("sem o Node neste PC")
    r = subprocess.run([node, "testes/owlbear_ritmo.mjs"], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0 and "ritmo certo" in r.stdout, r.stderr[-1500:]
