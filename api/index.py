"""Porta de entrada no Vercel: o Discord faz POST /api; a página de regras, a Mesa e a janelinha do Owlbear leem com GET /api."""
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
_inicio, _processador = time.perf_counter(), time.process_time()

if os.environ.get("VERCEL"):  # vem antes dos outros módulos, que levam mais de um segundo para carregar
    from icebot.banco import aquecer
    threading.Thread(target=aquecer, daemon=True).start()
_com_banco = time.perf_counter()

from icebot import nuvem  # noqa: E402

LIMITE, LIMITE_COPIA = 100_000, 4_000_000


class handler(BaseHTTPRequestHandler):
    def filtros(self) -> dict[str, str]:
        return {k: v[0] for k, v in parse_qs(urlsplit(self.path).query, keep_blank_values=True).items()}

    def do_GET(self):
        q = self.filtros()
        if "rota" in q:
            return self.mandar(*nuvem.painel_do_mestre(self.headers, q.pop("rota"), q, None))
        if "sala" in q:
            return self.mandar(*nuvem.ordem_da_sala(q["sala"]))
        if "regra" in q:
            r = nuvem.regra(q["regra"])
            return self.mandar(200 if r else 404, r or {"erro": "Não encontrei essa regra."})
        self.mandar(200, nuvem.buscar(q.get("busca", "")))

    def do_POST(self):
        tamanho = self.headers.get("Content-Length") or "0"
        q = self.filtros()
        if not tamanho.isdigit() or int(tamanho) > (LIMITE_COPIA if "copia" in q or "rota" in q else LIMITE):
            self.close_connection = True
            return self.mandar(413, {"erro": "Pedido grande demais."})
        corpo = self.rfile.read(int(tamanho))
        if "copia" in q:
            return self.mandar(*nuvem.copiar(self.headers, corpo))
        if q.keys() & {"entrar", "sair", "rota"}:
            if nuvem.de_fora(self.headers):
                return self.mandar(403, {"erro": "Pedido recusado."})
            return self.mandar(*(nuvem.entrar(corpo) if "entrar" in q else nuvem.sair() if "sair" in q
                                 else nuvem.painel_do_mestre(self.headers, q.pop("rota"), q, corpo)))
        if not nuvem.confere(os.environ.get("DISCORD_PUBLIC_KEY", "").strip(), self.headers.get("X-Signature-Ed25519", ""),
                             self.headers.get("X-Signature-Timestamp", ""), corpo):
            return self.mandar(401, {"erro": "Assinatura inválida."})
        try:
            pedido = json.loads(corpo)
        except ValueError:
            return self.mandar(400, {"erro": "Pedido inválido."})
        resposta = {"type": 1} if pedido.get("type") == 1 else nuvem.mesa().atender(pedido)
        self.mandar(200 if resposta else 202, resposta)

    def mandar(self, codigo: int, dados: dict | list | None, extras: dict[str, str] | None = None) -> None:
        corpo = b"" if dados is None else json.dumps(dados, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        for nome, valor in ({"Cache-Control": "no-store"} | (extras or {})).items():
            self.send_header(nome, valor)
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, *_):
        pass


if os.environ.get("VERCEL"):  # deixa a mesa montada antes do primeiro comando
    # só números. Muito tempo e pouco processador: a demora é ler os arquivos, não calcular
    _fim = time.perf_counter()
    print(f"acordou: {(_fim - _inicio) * 1000:.0f} ms carregando (banco {(_com_banco - _inicio) * 1000:.0f}, bot {(_fim - _com_banco) * 1000:.0f}), "
          f"{(time.process_time() - _processador) * 1000:.0f} ms de processador", flush=True)
    threading.Thread(target=nuvem.mesa, daemon=True).start()
