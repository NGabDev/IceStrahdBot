"""Link de dados (Data link) do Ice5e: a ficha atual em JSON, só leitura.

O Ice5e autorizou este uso em 27/12/2026, com até 10 consultas por minuto em cada link. Quem é dono da ficha liga o link
em Compartilhar > Ferramentas. Quem tem o endereço lê a ficha: ele nunca vai para mensagem, histórico, log nem para o Git.

Link de escrita (Write link, aberto pelo Ice5e em 29/12/2026 a nosso pedido): o bot sugere PV, PV temporários, condições e
exaustão, e o dono da ficha aceita ou ignora. Ele tem o mesmo formato de endereço e é tão secreto quanto o outro.
Formato: https://ice5e.com/help/sharing#write-link-for-your-tools
"""
import asyncio
import json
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
        raise ErroDeFicha("Esse não é o link de dados. No Ice5e, abra a sua ficha > **Compartilhar** > **Ferramentas** > ligue "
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
    if status == 405:
        raise ErroDeLink("Esse parece ser o link de escrita. Aqui vai o **link de dados** (Data link).")
    if status == 429:
        raise ErroDeLink("O Ice5e pediu para esperar um minuto.")
    if status != 200:
        raise ErroDeLink("O Ice5e não respondeu como devia.")
    return Ficha.de_bytes(corpo)


async def mandar(url: str, mudanca: dict) -> None:
    """Sugere a mudança. O Ice5e só diz que recebeu: se o jogador aceitou, aparece na ficha."""
    _contar(url)
    try:
        async with aiohttp.ClientSession(headers=QUEM, timeout=aiohttp.ClientTimeout(total=ESPERA)) as sessao:
            async with sessao.post(url, json=mudanca, allow_redirects=False) as r:
                status = r.status
    except (aiohttp.ClientError, asyncio.TimeoutError, OSError):
        raise ErroDeLink("O Ice5e não respondeu agora.") from None  # o erro original traz o endereço
    if status not in (200, 202):
        raise ErroDeLink({400: "O Ice5e não aceitou o que mandei. Avise o Mestre.", 401: "O Ice5e recusou o servidor do bot.", 403: "O Ice5e recusou o servidor do bot.",
                          404: "O link de escrita foi desligado ou trocado no Ice5e.", 405: "Esse link é só leitura: é o link de dados, e não o de escrita.",
                          429: "O Ice5e pediu para esperar um minuto."}.get(status, "O Ice5e não respondeu como devia."))


class Links:
    """{chave da ficha: link de dados} e {"escrita|chave": link de escrita}. Fica só neste PC."""

    def __init__(self, arq: Path):
        self.arq = Path(arq)
        self._links: dict[str, str] = ler_textos(self.arq)

    def de(self, chave: str) -> str | None:
        url = self._links.get(chave)
        return url if url and ENDERECO.fullmatch(url) else None

    def escrita(self, chave: str) -> str | None:
        return self.de(f"escrita|{chave}")

    def mandado(self, chave: str, versao: str) -> dict:
        """O que já foi sugerido ao Ice5e com esta versão da ficha: {campo: valor, "condicoes": [...]}."""
        try:
            v = json.loads(self._links.get(f"mandado|{chave}", "{}"))
        except ValueError:
            return {}
        return v if v.get("versao") == versao else {}

    def acompanhar(self, chave: str, antiga: str, nova: Ficha) -> None:
        """A ficha mudou no meio da luta: o que já foi mandado nela continua mandado. O que ela traz de diferente disso é do jogador."""
        if v := self.mandado(chave, antiga):
            foi, de_la = v.get("foi", []), nova.exaustao
            self.anotar_mandado(chave, v | {"versao": nova.versao, "dele": [c for c in nova.condicoes if c not in foi],
                                            "era": v.get("era", 0) if de_la in foi else de_la})

    def guardar(self, chave: str, url: str) -> None:
        """Os dois links têm a mesma cara: o que já está num lugar não entra no outro."""
        if chave.startswith("escrita|") and url == self.de(chave[8:]):
            raise ErroDeFicha("Esse é o link de dados, que já tenho. O de escrita é outro: **Compartilhar** > **Ferramentas** (Tools) > **Link de escrita** (Write link).")
        if url == self.escrita(chave):
            raise ErroDeFicha("Já tenho esse endereço guardado como **link de escrita**. Se ele é mesmo o de dados, guarde antes o de escrita certo.")
        self._por(chave, url)

    def anotar_mandado(self, chave: str, o_que: dict) -> None:
        self._por(f"mandado|{chave}", json.dumps(o_que))

    def _por(self, chave: str, url: str) -> None:
        self._links[chave] = url
        Arquivo._gravar(self.arq, self._links)
        Arquivo._gravar(self.arq.with_suffix(".bak"), self._links)
