"""Liga no PC o mesmo programa que vai para o Vercel. Uso: python testes/extras/nuvem_local.py"""
import sys
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from api.index import handler  # noqa: E402

print("no ar em http://127.0.0.1:47316/api", flush=True)
ThreadingHTTPServer(("127.0.0.1", 47316), handler).serve_forever()
