"""Liga no PC o mesmo programa que vai para o Vercel, com uma mesa inventada na memória e sem falar com o Discord.

Uso: npm run build --prefix web; python testes/extras/nuvem_local.py [porta] [pasta das páginas]. Ele mostra o link de entrada da Mesa do Mestre.
"""
import json
import mimetypes
import os
import re
import sys
import tempfile
from http.server import ThreadingHTTPServer
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ), str(RAIZ / "testes")]
os.environ |= {"DISCORD_TOKEN": "mesa-inventada", "DISCORD_PUBLIC_KEY": ""}
from api.index import handler  # noqa: E402
from icebot import nuvem  # noqa: E402
from icebot.fichas import normalizar  # noqa: E402
from test_bot import dados_ficha  # noqa: E402
from test_nuvem import BancoFalso  # noqa: E402

PORTA = int(sys.argv[1]) if sys.argv[1:] else 47316
DIST = Path(sys.argv[2]).resolve() if sys.argv[2:] else RAIZ / "web/dist"
REGRAS = json.loads((RAIZ / "vercel.json").read_text("utf-8"))["headers"]


class Local(handler):
    def do_GET(self):
        caminho = self.path.split("?")[0]
        if caminho == "/api":
            return super().do_GET()
        arquivo = (DIST / (caminho.lstrip("/") or "index.html")).resolve()
        if not (arquivo.is_relative_to(DIST) and arquivo.is_file()):
            return self.mandar(404, {"erro": "Não existe."})
        corpo = arquivo.read_bytes()
        self.send_response(200)
        do_vercel = {c["key"]: c["value"] for r in REGRAS if re.fullmatch(r["source"], caminho) for c in r["headers"]}
        for nome, valor in (do_vercel | {"Content-Type": mimetypes.guess_type(arquivo.name)[0], "Content-Length": str(len(corpo))}).items():
            self.send_header(nome, valor)
        self.end_headers()
        self.wfile.write(corpo)


async def sem_discord(*_, **__):
    raise OSError




def com_magias(d, tem):
    d["character"]["combat"]["speed"] = {"walk": 25}
    if tem:
        d["character"]["equipment"]["currency"] = {"gold": -3}
        d["character"]["magic"] = {"spellcastingAbility": "wisdom", "spellSlots": {"level1": {"max": 4, "remaining": 3}, "level2": {"max": 2, "remaining": 2}}, "spells": [
            {"name": n, "level": nivel, "prepared": n != "Detect Magic", "ritual": n == "Detect Magic", "concentration": n == "Bless"} for n, nivel in (
                ("Fire Bolt", 0), ("Sacred Flame", 0), ("Burning Hands", 1), ("Cure Wounds", 1), ("Bless", 1), ("Magic Missile", 1), ("Ray of Sickness", 1), ("Shield", 1), ("Detect Magic", 1))]}
    return d


NOMES = ("Aventureira Um", "Aventureiro Dois", "Barda de Nome Comprido", "Zé")
banco = BancoFalso()
banco.importar({"config.json": '{"guild_id": "777"}', "dados/vinculos.json": json.dumps({str(i + 2): normalizar(n) for i, n in enumerate(NOMES)})}
               | {f"fichas/{i}.json": json.dumps(com_magias(dados_ficha(n), i == 2) | {"exportedAt": "2026-12-20T10:00:00Z"}) for i, n in enumerate(NOMES)}, [])
nuvem._mesa = nuvem.Mesa(banco, Path(tempfile.mkdtemp(prefix="mesa")), 777)
nuvem._mesa.cliente.http.request = sem_discord
print(f"http://localhost:{PORTA}/mesa.html#chave={nuvem.assinar('entrada', 3600)}", flush=True)
ThreadingHTTPServer(("127.0.0.1", PORTA), Local).serve_forever()
