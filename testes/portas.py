"""No Windows, cada asyncio.run abre uma ligação local, e a porta dela fica presa por dois minutos depois de fechada.

Rodando muitos testes juntos, as 16 mil portas do PC acabam: os testes travam, e a internet da máquina também sofre.
Aqui as ligações dos testes são fechadas sem essa espera. Só vale para os testes: o bot de verdade não muda.
"""
import socket
import struct
import sys

SEM_ESPERA = struct.pack("hh", 1, 0)


def _soltar(s: socket.socket) -> socket.socket:
    s.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, SEM_ESPERA)
    return s


def soltar_portas() -> None:
    if sys.platform != "win32" or getattr(socket, "_solta_portas", False):
        return
    socket._solta_portas, par = True, socket.socketpair
    socket.socketpair = lambda *a, **k: tuple(_soltar(s) for s in par(*a, **k))
