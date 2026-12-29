"""Link de dados (Data link) do Ice5e: a ficha atual em JSON, só leitura.

O Ice5e autorizou este uso em 27/12/2026, com até 10 consultas por minuto em cada link. Quem é dono da ficha liga o link
em Compartilhar > Avançado. Quem tem o endereço lê a ficha: ele nunca vai para mensagem, histórico, log nem para o Git.
"""
import asyncio
import re
import time
from collections import deque
from pathlib import Path

import aiohttp

from .fichas import MAX_BYTES, Arquivo, ErroDeFicha, Ficha, ler_textos

ENDERECO = re.compile(r"https://sheet\.ice5e\.com/([A-Za-z0-9_-]{8,64})\.json", re.I)
ESPERA = 10  # segundos
QUEM = {"User-Agent": "IceStrahdBot/1.0 (Discord bot; Ice5e Data link)", "Accept": "application/json"}
POR_MINUTO = 8  # o Ice5e aceita 10; sobra uma folga
_consultas: dict[str, deque] = {}


class ErroDeLink(ErroDeFicha):
    """O link não respondeu como devia; a ficha guardada continua valendo."""


def limpar(texto: str) -> str:
    """Só aceita o endereço exato do Ice5e: o bot não pode ser usado para abrir outros sites."""
    achado = ENDERECO.fullmatch(str(texto).strip().strip("<>"))
    if not achado:
        raise ErroDeFicha("Esse não é o link de dados. No Ice5e, abra a sua ficha > **Compartilhar** > **Avançado** > ligue "
                          "**Link de dados** (Data link) e copie o endereço, que começa com `https://sheet.ice5e.com/` e termina em `.json`.")
    return f"https://sheet.ice5e.com/{achado[1]}.json"


def _contar(url: str) -> None:
    agora, fila = time.monotonic(), _consultas.setdefault(url, deque())
    while fila and agora - fila[0] >= 60:
        fila.popleft()
    if len(fila) >= POR_MINUTO:
        raise ErroDeLink("Muitas atualizações seguidas. Espere um minuto e tente de novo.")
    fila.append(agora)


async def baixar(url: str) -> Ficha:
    _contar(url)
    corpo = b""
    try:
        async with aiohttp.ClientSession(headers=QUEM, timeout=aiohttp.ClientTimeout(total=ESPERA)) as sessao:
            async with sessao.get(url, allow_redirects=False) as r:
                status, protecao = r.status, r.headers.get("cf-mitigated")
                if status == 200:
                    async for pedaco in r.content.iter_chunked(65536):
                        corpo += pedaco
                        if len(corpo) > MAX_BYTES:
                            break  # Ficha.de_bytes recusa pelo tamanho
    except (aiohttp.ClientError, asyncio.TimeoutError, OSError):
        raise ErroDeLink("O Ice5e não respondeu agora.") from None  # o erro original traz o endereço
    if status in (401, 403):  # o link pode estar certo: quem foi barrado é o servidor do bot
        raise ErroDeLink(f"O Ice5e recusou o servidor do bot (código {status}{', proteção do site' if protecao else ''}). O link pode estar certo, e a sua ficha não tem culpa: avise o Mestre.")
    if status in (404, 410):
        raise ErroDeLink("O link de dados foi desligado ou trocado no Ice5e. Copie o novo e cole em `/ficha` > **Ficha** > **Link do Ice5e**.")
    if status == 429:
        raise ErroDeLink("O Ice5e pediu para esperar um minuto.")
    if status != 200:
        raise ErroDeLink("O Ice5e não respondeu como devia.")
    return Ficha.de_bytes(corpo)


class Links:
    """{chave da ficha: link de dados}. Fica só neste PC."""

    def __init__(self, arq: Path):
        self.arq = Path(arq)
        self._links: dict[str, str] = ler_textos(self.arq)

    def de(self, chave: str) -> str | None:
        url = self._links.get(chave)
        return url if url and ENDERECO.fullmatch(url) else None

    def guardar(self, chave: str, url: str) -> None:
        self._links[chave] = url
        Arquivo._gravar(self.arq, self._links)
        Arquivo._gravar(self.arq.with_suffix(".bak"), self._links)
