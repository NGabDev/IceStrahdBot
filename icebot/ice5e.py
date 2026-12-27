"""Pega as fichas que o Mestre exporta do Ice5e, assim que caem em Downloads.

O bot não entra no Ice5e: os termos do site proíbem bot sem permissão, e a ficha exige o login do Mestre.
"""
import logging
import re
from pathlib import Path

from .fichas import MAX_BYTES, Arquivo, ErroDeFicha, Ficha, ler_textos, normalizar

log = logging.getLogger("icestrahdbot")


def veio_de_outro_site(arq: Path) -> bool:
    """O Windows marca de onde o arquivo veio. O Ice5e gera o JSON no navegador (sem marca, ou com a dele);
    um JSON mandado por alguém no Discord ou por e-mail traz outro endereço."""
    try:
        marca = Path(f"{arq}:Zone.Identifier").read_text("utf-8", errors="replace")
    except OSError:
        return False
    enderecos = re.findall(r"(?:HostUrl|ReferrerUrl)=(?:blob:)?https?://([^/\s]+)", marca)
    return any(e != "ice5e.com" and not e.endswith(".ice5e.com") for e in enderecos)


class Vigia:
    def __init__(self, pasta: Path, arquivo: Arquivo, ensaiar=lambda ficha: None):
        """ensaiar(ficha) levanta ErroDeFicha se o bot não souber usar a ficha."""
        self.pasta, self.arquivo, self.ensaiar = Path(pasta), arquivo, ensaiar
        self.vistos: set[tuple[str, int]] = set()

    def procurar(self) -> tuple[list[Ficha], list[str]]:
        """Guarda as fichas novas e apaga de Downloads. Devolve (fichas trocadas, recusas)."""
        novas, recusas = [], []
        candidatos = []
        for p in self.pasta.glob("*.json"):
            try:
                s = p.stat()
                chave = (p.name, s.st_mtime_ns)
                if chave in self.vistos or not 0 < s.st_size <= MAX_BYTES:
                    continue
                bruto = p.read_bytes()
            except OSError:
                continue  # ainda aberto pelo navegador: tenta de novo na próxima volta
            self.vistos.add(chave)
            try:
                f = Ficha.de_bytes(bruto)
            except ErroDeFicha:
                continue  # outro JSON qualquer: não é da nossa conta
            if normalizar(f.nome) in self.arquivo.fichas:
                candidatos.append((f.exportada, p, f))
        for _, p, f in sorted(candidatos, key=lambda c: c[0]):
            if not f.exportada or veio_de_outro_site(p):
                recusas.append(f"{f.nome}: o arquivo não veio do Ice5e")
                continue
            try:
                self.ensaiar(f)
            except ErroDeFicha as e:
                recusas.append(str(e))
                continue
            atual = self.arquivo.buscar(f.nome)
            if f.exportada > atual.exportada:
                self.arquivo.salvar(f)
                novas.append(f)
            else:  # versão velha: guarda no projeto, mas a mesa continua com a mais nova
                self.arquivo.guardar_versao(f)
            try:
                p.unlink()  # já está guardado no projeto
            except OSError:
                log.warning("Não consegui apagar %s de Downloads", p.name)
        return novas, recusas


class Pedidos:
    """Quem pediu para o Mestre baixar a ficha de novo: {chave da ficha: quando}."""

    def __init__(self, arq: Path):
        self.arq = Path(arq)
        self.abertos: dict[str, str] = ler_textos(self.arq)

    def abrir(self, chave: str, quando: str) -> None:
        self.abertos[chave] = quando
        Arquivo._gravar(self.arq, self.abertos)

    def fechar(self, chave: str) -> None:
        if self.abertos.pop(chave, None):
            Arquivo._gravar(self.arq, self.abertos)
