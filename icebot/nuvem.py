"""O bot no Vercel: o Discord chama um endereço nosso a cada comando, sem ficar conectado.

Quem responde é o mesmo código do bot.py. Aqui só mudam duas coisas: por onde a resposta sai e onde os dados ficam (banco.py).
"""
import asyncio
import hashlib
import hmac
import json
import os
import re
import tempfile
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import aiohttp
import discord
from discord.app_commands import AppCommandError, Namespace
from discord.webhook.async_ import AsyncWebhookAdapter, async_context
from nacl.exceptions import BadSignatureError
from nacl.signing import VerifyKey

import bot
from icebot.combate import Combate
from icebot.fichas import Arquivo, ErroDeFicha
from icebot.historico import Historico
from icebot.link import Links
from icebot.painel import quadro

SO_QUEM_PEDIU = 64
BRASILIA = timezone(timedelta(hours=-3))  # o servidor fica nos EUA
SEM_BANCO = {"type": 4, "data": {"content": "Não consegui abrir os dados da mesa agora. Tente de novo em instantes.", "flags": SO_QUEM_PEDIU}}
CAMINHO = re.compile(r"config\.json|dados/(vinculos|links|combate)\.json|fichas/(versoes/[a-z0-9_]+/)?[\w-]+\.json")
_estado = {"acordou_agora": True}


def acordou_agora() -> bool:
    """Verdadeiro só no primeiro pedido desde que o Vercel ligou esta cópia."""
    agora, _estado["acordou_agora"] = _estado["acordou_agora"], False
    return agora


def demora(pedido: dict) -> int:
    """Milissegundos desde que o Discord criou o pedido: já conta a viagem e o tempo de acordar."""
    return round(time.time() * 1000 - discord.utils.snowflake_time(int(pedido["id"])).timestamp() * 1000)


def confere(publica: str, assinatura: str, quando: str, corpo: bytes) -> bool:
    """O pedido veio mesmo do Discord?"""
    try:
        VerifyKey(bytes.fromhex(publica)).verify(quando.encode() + corpo, bytes.fromhex(assinatura))
        return True
    except (ValueError, TypeError, BadSignatureError):
        return False


# --- respostas -----------------------------------------------------------------
class Saida(AsyncWebhookAdapter):
    """Guarda a primeira resposta para devolver no próprio pedido, que é mais rápido.

    Se o comando avisa que vai demorar, ou manda uma segunda mensagem, a primeira precisa sair na hora, pela rede.
    """
    def __init__(self):
        super().__init__()
        self.guardada, self._mandar = None, None

    async def create_interaction_response(self, interaction_id, token, *, params, **resto):
        mandar = super().create_interaction_response
        if params.payload["type"] in (5, 6):
            return await mandar(interaction_id, token, params=params, **resto)
        self.guardada, self._mandar = params.payload, lambda: mandar(interaction_id, token, params=params, **resto)
        return {"interaction": {"id": str(interaction_id), "type": 2}}

    async def soltar(self) -> None:
        if self.guardada:
            self.guardada = None
            await self._mandar()

    def execute_webhook(self, *args, **kwargs):
        mandar = super().execute_webhook

        async def depois():
            await self.soltar()
            return await mandar(*args, **kwargs)
        return depois()


# --- dados ---------------------------------------------------------------------
class HistoricoNoBanco(Historico):
    def __init__(self, banco):
        super().__init__(Path("historico.jsonl"))
        self.banco = banco

    def registrar(self, tipo, titulo, texto="", *, usuario=None, nome="", ficha="", secreto=False, origem="bot", quando="") -> None:
        try:
            self.banco.anotar({"quando": quando or datetime.now(BRASILIA).replace(tzinfo=None).isoformat(timespec="seconds"),
                               "tipo": tipo, "usuario": usuario, "nome": nome, "ficha": ficha, "titulo": titulo,
                               "texto": texto[:4000], "secreto": secreto, "origem": origem})
        except Exception as erro:  # o histórico não pode estragar a rolagem
            print("histórico não gravou:", type(erro).__name__, flush=True)

    def ler(self, quantos=15, *, usuario=None, ficha="", tipo="") -> list[dict]:
        return self.banco.ler_historico(quantos, usuario, ficha, tipo)


class Mesa:
    def __init__(self, banco, pasta: Path, guild_id: int):
        self.banco, self.pasta, self.versoes = banco, Path(pasta), {}
        (self.pasta / "dados").mkdir(parents=True, exist_ok=True)
        self._no_disco = Arquivo._gravar
        self.cliente = discord.Client(intents=discord.Intents(guilds=True), allowed_mentions=discord.AllowedMentions.none())
        self.cliente.guild_id_da_mesa = guild_id
        self.arvore = bot.Arvore(self.cliente)
        bot.registrar(self.arvore)
        # um laço só, como no bot do PC: dois pedidos na mesma cópia não se atropelam
        self.laco = asyncio.new_event_loop()
        threading.Thread(target=self.laco.run_forever, daemon=True).start()
        self._rodar(self._ligar())

    def _rodar(self, tarefa):
        return asyncio.run_coroutine_threadsafe(tarefa, self.laco).result(60)

    async def _ligar(self) -> None:
        await self.cliente._async_setup_hook()
        # conexão nova a cada envio: uma guardada pode ter morrido enquanto o Vercel dormia
        self.cliente.http._HTTPClient__session = aiohttp.ClientSession(connector=aiohttp.TCPConnector(force_close=True))
        self._usar_esta()

    def _usar_esta(self) -> None:
        Arquivo._gravar = staticmethod(self.gravar)
        bot.historico = HistoricoNoBanco(self.banco)
        bot.arquivo = Arquivo(self.pasta / "fichas", self.pasta / "dados/vinculos.json")
        bot.links, bot.combate = Links(self.pasta / "dados/links.json"), Combate(self.pasta / "dados/combate.json")

    def fechar(self) -> None:
        self._rodar(self.cliente.http._HTTPClient__session.close())
        self.laco.call_soon_threadsafe(self.laco.stop)

    def aquecer(self) -> None:
        try:
            self.banco.conectar()
        except Exception as erro:  # quem precisar do banco tenta de novo e avisa
            print("banco não abriu ao acordar:", type(erro).__name__, flush=True)

    def gravar(self, destino: Path, dados) -> None:
        """Entra no lugar da gravação em disco do bot: primeiro o banco, depois a cópia local."""
        caminho = Path(destino).relative_to(self.pasta).as_posix()
        if not caminho.endswith(".bak"):
            versao = self.banco.gravar(caminho, json.dumps(dados, ensure_ascii=False, indent=1), self.versoes.get(caminho))
            if versao is None:
                self.versoes.clear()  # o próximo pedido relê tudo do banco
                raise ErroDeFicha("Alguém mudou isso no mesmo instante. Tente de novo.")
            if not caminho.startswith("fichas/versoes/"):
                self.versoes[caminho] = versao
        self._no_disco(destino, dados)

    def sincronizar(self) -> None:
        novos = self.banco.mudancas(self.versoes)
        for caminho, versao, texto in novos:
            alvo = self.pasta / caminho
            alvo.parent.mkdir(parents=True, exist_ok=True)
            alvo.write_text(texto, "utf-8")
            alvo.with_suffix(".bak").unlink(missing_ok=True)
            self.versoes[caminho] = versao
            if caminho == "config.json":
                self.cliente.guild_id_da_mesa = int(json.loads(texto)["guild_id"])
        if novos:
            self._usar_esta()

    # --- pedidos ---------------------------------------------------------------
    def atender(self, pedido: dict) -> dict | None:
        """A resposta para o Discord, ou None se ela já saiu pela rede."""
        return {"type": 1} if pedido["type"] == 1 else self._rodar(self._atender(pedido))

    async def _atender(self, pedido: dict) -> dict | None:
        saida, estado = Saida(), "acordando" if acordou_agora() else "acordado"
        async_context.set(saida)
        dados, inicio = pedido.get("data", {}), time.perf_counter()
        so_regras = pedido["type"] == 4 and dados.get("name") in ("regra", "regras") and self.cliente.guild_id_da_mesa
        try:
            if not so_regras:
                self.sincronizar()
        except Exception as erro:  # a mensagem do erro pode trazer o endereço do banco
            print("banco não abriu:", type(erro).__name__, flush=True)
            return {"type": 8, "data": {"choices": []}} if pedido["type"] == 4 else SEM_BANCO
        banco = time.perf_counter() - inicio
        ligacao = self.cliente._connection
        if ligacao.user is None:  # sem ficar conectado, o bot só sabe quem ele é pelo pedido
            ligacao.user = discord.ClientUser(state=ligacao, data={"id": pedido["application_id"], "username": "IceStrahdBot",
                                                                   "discriminator": "0", "avatar": None})
        it = discord.Interaction(data=pedido, state=ligacao)
        if pedido["type"] in (2, 4):
            try:
                await self.arvore._call(it)
            except AppCommandError as erro:
                await self.arvore.on_error(it, erro)
        else:
            await self._painel(it, pedido)
        print(f"{pedido['type']} {dados.get('name') or dados.get('custom_id')}: {demora(pedido)} ms ({estado}), "
              f"dados {banco * 1000:.0f} ms", flush=True)
        return saida.guardada

    async def _painel(self, it: discord.Interaction, pedido: dict) -> None:
        """Botões e janelas do combate. O painel é montado de novo a cada clique, com o que está no banco."""
        dados = pedido["data"]
        if not await self.arvore.interaction_check(it):
            return
        if not it.permissions.manage_guild:
            await it.response.send_message("Só o Mestre pode usar esse painel.", ephemeral=True)
        elif pedido["type"] == 5 and dados["custom_id"] == "monstros":
            await bot.JanelaMonstros()._scheduled_task(it, dados["components"], Namespace._get_resolved_items(it, dados.get("resolved", {})))
        else:
            painel = bot.PainelCombate()
            item = next((i for i in painel.children if getattr(i, "custom_id", None) == dados.get("custom_id")), None)
            if item and pedido["type"] == 3:
                await painel._scheduled_task(item, it)
            else:
                await it.response.send_message("Este painel ficou velho. Abra outro com `/combate`.", ephemeral=True)


_mesa: Mesa | None = None
_trava = threading.Lock()


def mesa() -> Mesa:
    global _mesa
    with _trava:
        if _mesa is None:
            from icebot.banco import Banco
            guild = os.environ.get("GUILD_ID", "").strip()
            _mesa = Mesa(Banco(os.environ.get("DATABASE_URL", "")), Path(tempfile.mkdtemp(prefix="mesa")), int(guild) if guild.isdecimal() else 0)
        return _mesa


# --- página de regras, pública ---------------------------------------------------
def buscar(texto: str) -> dict:
    inicio = time.perf_counter()
    achados = asyncio.run(bot.completar_regra(None, texto[:200]))
    return {"achados": [{"id": c.value[1:], "nome": c.name} for c in achados], "acordou_agora": acordou_agora(),
            "ms_no_codigo": round((time.perf_counter() - inicio) * 1000)}


def regra(numero: str) -> dict | None:
    if not (numero.isascii() and numero.isdigit() and int(numero) < len(bot.regras.entradas)):
        return None
    return quadro(bot.painel_regra(f"#{int(numero)}"))


# --- cópia dos dados entre o PC e o banco ----------------------------------------
def chave_da_copia(token: str, corpo: bytes, quando: int | None = None) -> dict[str, str]:
    """Prova que quem pede tem o token do bot, sem mandar o token."""
    quando = str(quando or int(time.time()))
    segredo = hashlib.sha256(b"copia-da-mesa:" + token.encode()).digest()
    return {"X-Mesa-Quando": quando, "X-Mesa-Chave": hmac.new(segredo, quando.encode() + b"." + corpo, "sha256").hexdigest()}


def copiar(cabecalhos, corpo: bytes) -> tuple[int, dict]:
    """Guarda o que ainda não existe no banco e devolve tudo o que está lá, para conferir."""
    token, quando = os.environ.get("DISCORD_TOKEN", "").strip(), cabecalhos.get("X-Mesa-Quando", "")
    if not (token and quando.isascii() and quando.isdigit() and abs(time.time() - int(quando)) < 300 and hmac.compare_digest(
            chave_da_copia(token, corpo, int(quando))["X-Mesa-Chave"].encode(), cabecalhos.get("X-Mesa-Chave", "").encode())):
        return 401, {"erro": "Só o PC do Mestre pode copiar os dados."}
    try:
        d = json.loads(corpo)
        arquivos, historico = d["arquivos"], d["historico"]
        if not all(CAMINHO.fullmatch(c) and isinstance(json.loads(t), dict) for c, t in arquivos.items()):
            raise ValueError
    except (ValueError, KeyError, TypeError, AttributeError):
        return 400, {"erro": "Pedido inválido."}
    banco = mesa().banco
    try:
        novos = banco.importar(arquivos, historico)
        guardados, linhas = banco.tudo()
    except Exception as erro:
        print("cópia falhou:", type(erro).__name__, flush=True)
        return 502, {"erro": "O banco não respondeu."}
    return 200, {"novos": novos, "arquivos": guardados, "historico": linhas}
