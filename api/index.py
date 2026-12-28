"""Porta de entrada no Vercel: o Discord faz POST /api, e a página faz GET /api."""
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from icebot import nuvem  # noqa: E402

LIMITE, LIMITE_COPIA = 100_000, 4_000_000


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        q = parse_qs(urlsplit(self.path).query, keep_blank_values=True)
        if "regra" in q:
            r = nuvem.regra(q["regra"][0])
            return self.mandar(200 if r else 404, r or {"erro": "Não encontrei essa regra."})
        self.mandar(200, nuvem.buscar(q.get("busca", [""])[0]))

    def do_POST(self):
        tamanho = self.headers.get("Content-Length") or "0"
        copia = "copia" in parse_qs(urlsplit(self.path).query, keep_blank_values=True)
        if not tamanho.isdigit() or int(tamanho) > (LIMITE_COPIA if copia else LIMITE):
            self.close_connection = True
            return self.mandar(413, {"erro": "Pedido grande demais."})
        corpo = self.rfile.read(int(tamanho))
        if copia:
            return self.mandar(*nuvem.copiar(self.headers, corpo))
        if not nuvem.confere(os.environ.get("DISCORD_PUBLIC_KEY", "").strip(), self.headers.get("X-Signature-Ed25519", ""),
                             self.headers.get("X-Signature-Timestamp", ""), corpo):
            return self.mandar(401, {"erro": "Assinatura inválida."})
        try:
            pedido = json.loads(corpo)
        except ValueError:
            return self.mandar(400, {"erro": "Pedido inválido."})
        resposta = {"type": 1} if pedido.get("type") == 1 else nuvem.mesa().atender(pedido)
        self.mandar(200 if resposta else 202, resposta)

    def mandar(self, codigo: int, dados: dict | None) -> None:
        corpo = b"" if dados is None else json.dumps(dados, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, *_):
        pass


if os.environ.get("VERCEL"):  # abre o banco enquanto o servidor acorda, para o primeiro comando não esperar
    threading.Thread(target=lambda: nuvem.mesa().aquecer(), daemon=True).start()
