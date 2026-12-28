"""Porta de entrada no Vercel: o Discord faz POST /api, e a página faz GET /api."""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from icebot import nuvem  # noqa: E402

LIMITE = 100_000


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        q = parse_qs(urlsplit(self.path).query, keep_blank_values=True)
        if "regra" in q:
            r = nuvem.regra(q["regra"][0])
            return self.mandar(200 if r else 404, r or {"erro": "Não encontrei essa regra."})
        self.mandar(200, nuvem.buscar(q.get("busca", [""])[0]))

    def do_POST(self):
        tamanho = self.headers.get("Content-Length") or "0"
        if not tamanho.isdigit() or int(tamanho) > LIMITE:
            self.close_connection = True
            return self.mandar(413, {"erro": "Pedido grande demais."})
        corpo = self.rfile.read(int(tamanho))
        if "registrar" in parse_qs(urlsplit(self.path).query, keep_blank_values=True):
            return self.mandar(*nuvem.registrar())
        if not nuvem.confere(os.environ.get("DISCORD_PUBLIC_KEY", "").strip(), self.headers.get("X-Signature-Ed25519", ""),
                             self.headers.get("X-Signature-Timestamp", ""), corpo):
            return self.mandar(401, {"erro": "Assinatura inválida."})
        try:
            pedido = json.loads(corpo)
        except ValueError:
            return self.mandar(400, {"erro": "Pedido inválido."})
        self.mandar(200, nuvem.atender(pedido))

    def mandar(self, codigo: int, dados: dict) -> None:
        corpo = json.dumps(dados, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, *_):
        pass


nuvem.preparar()
