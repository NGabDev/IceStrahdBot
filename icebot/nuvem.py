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
from datetime import datetime
from http.cookies import CookieError, SimpleCookie
from pathlib import Path
from urllib.parse import urlsplit

import aiohttp
import discord
from aiohttp import web
from discord.app_commands import AppCommandError
from discord.http import Route
from discord.webhook.async_ import AsyncWebhookAdapter, async_context
from nacl.exceptions import BadSignatureError
from nacl.signing import VerifyKey

import bot
from icebot.banco import TRAVA  # noqa: F401 (os testes imitam o banco com o mesmo prazo)
from icebot.combate import Combate
from icebot.fichas import Arquivo, Conflito, ErroDeFicha, NaoGravou
from icebot.historico import BRASILIA, Historico
from icebot.sala import Sala, publica
from icebot.sessoes import Sessoes
from icebot.link import Links
from icebot.lote import Lote, atual
from icebot.painel import criar_app, quadro

SO_QUEM_PEDIU = 64
TELA_V2 = 32768  # sem este sinal, o Discord recusa a tela da /ficha
PACIENCIA = 2.0  # segundos desde o pedido: o Discord desiste aos 3
SEM_BANCO = {"type": 4, "data": {"content": "Não consegui abrir os dados da mesa agora. Tente de novo em instantes.", "flags": SO_QUEM_PEDIU}}
CONFLITO = "Alguém mudou isso no mesmo instante. Tente de novo."
CAMINHO = re.compile(r"config\.json|dados/(vinculos|links|combate|monstros_da_mesa|sessoes|sala)\.json|fichas/(versoes/[a-z0-9_]+/)?[\w-]+\.json")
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
FALHOU = bot.telas.FALHOU


class Saida(AsyncWebhookAdapter):
    """Guarda a primeira resposta para devolver no próprio pedido, que é mais rápido.

    Se o comando avisa que vai demorar, ou manda uma segunda mensagem, a primeira precisa sair na hora, pela rede.
    confirmar: grava o que o pedido mudou. Vem antes de qualquer resposta, para nada aparecer sem estar gravado.
    """
    def __init__(self, confirmar):
        super().__init__()
        self.guardada, self._mandar, self.adiado = None, None, None
        self.respondeu, self.recusada = False, None  # recusada: o erro, se o Discord já desistiu deste pedido
        self._confirmar, self._vez = confirmar, asyncio.Lock()  # o aviso de espera e a resposta não podem sair juntos

    async def create_interaction_response(self, interaction_id, token, *, params, **resto):
        await self._confirmar()
        async with self._vez:
            if self.recusada:
                raise self.recusada
            if self.adiado:
                await self.entregar(params.payload)
                return {"interaction": {"id": str(interaction_id), "type": 2}}
            self.respondeu, mandar = True, super().create_interaction_response
            if params.payload["type"] in (5, 6):
                return await mandar(interaction_id, token, params=params, **resto)
            self.guardada, self._mandar = params.payload, lambda: mandar(interaction_id, token, params=params, **resto)
            return {"interaction": {"id": str(interaction_id), "type": 2}}

    async def dizer(self, resposta: dict) -> None:
        """Uma resposta pronta, sem passar por comando nenhum."""
        async with self._vez:
            if self.adiado:
                await self.entregar(resposta)
            elif not self.recusada:
                self.guardada, self.respondeu = resposta, True

    async def viva(self) -> bool:
        async with self._vez:
            return not self.recusada

    async def adiar(self, pedido: dict, sessao) -> None:
        """O prazo do Discord está acabando: manda o que já está pronto ou mostra "pensando…" só para quem pediu."""
        async with self._vez:
            if self.guardada and self._mandar:
                return await self._soltar()
            if self.respondeu:
                return
            tipo = 5 if pedido["type"] == 2 else 6
            aviso = {"type": tipo, "data": {"flags": SO_QUEM_PEDIU}} if tipo == 5 else {"type": tipo}
            try:
                await self.request(Route("POST", "/interactions/{webhook_id}/{webhook_token}/callback", webhook_id=int(pedido["id"]),
                                         webhook_token=pedido["token"]), sessao, payload=aviso)
                self.adiado = pedido, sessao
            except FALHOU as erro:
                self.recusada = erro

    async def entregar(self, resposta: dict) -> None:
        """Entrega a resposta depois do "pensando…"."""
        (pedido, sessao), tipo, dados = self.adiado, resposta["type"], resposta.get("data") or {}
        if tipo in (5, 6):
            return
        if tipo == 9:  # janela só abre na hora do clique
            tipo, dados = 4, {"content": "Eu estava acordando. Clique ou use o comando de novo, que agora a janela abre.", "flags": SO_QUEM_PEDIU}
        base, ids = "/webhooks/{webhook_id}/{webhook_token}", {"webhook_id": int(pedido["application_id"]), "webhook_token": pedido["token"]}
        original = base + "/messages/@original"
        do_comando = pedido["type"] == 2
        if tipo == 7 or (do_comando and dados.get("flags", 0) & SO_QUEM_PEDIU):
            sinal = {"flags": TELA_V2} if dados.get("flags", 0) & TELA_V2 else {}
            await self.request(Route("PATCH", original, **ids), sessao, payload={k: v for k, v in dados.items() if k not in ("flags", "tts")} | sinal)
            return
        if do_comando:  # o "pensando…" era particular; a rolagem é da mesa toda
            await self.request(Route("DELETE", original, **ids), sessao)
        await self.request(Route("POST", base, **ids), sessao, payload=dados)

    async def _soltar(self) -> None:
        self.guardada = None
        try:
            await self._mandar()
        except FALHOU as erro:
            self.recusada = erro

    async def soltar(self) -> None:
        async with self._vez:
            if self.guardada:
                await self._soltar()
            if self.recusada:
                raise self.recusada

    def _antes(self, mandar):
        async def depois():
            await self._confirmar()
            await self.soltar()
            return await mandar()
        return depois()

    def execute_webhook(self, *args, **kwargs):
        mandar = super().execute_webhook
        return self._antes(lambda: mandar(*args, **kwargs))

    def edit_original_interaction_response(self, *args, **kwargs):
        mandar = super().edit_original_interaction_response
        return self._antes(lambda: mandar(*args, **kwargs))


# --- dados ---------------------------------------------------------------------
class HistoricoNoBanco(Historico):
    def __init__(self, banco):
        super().__init__(Path("historico.jsonl"))
        self.banco = banco

    def registrar(self, tipo, titulo, texto="", *, usuario=None, nome="", ficha="", secreto=False, origem="bot", quando="") -> None:
        linha = {"quando": quando or datetime.now(BRASILIA).replace(tzinfo=None).isoformat(timespec="seconds"),
                 "tipo": tipo, "usuario": usuario, "nome": nome, "ficha": ficha, "titulo": titulo,
                 "texto": texto[:4000], "secreto": secreto, "origem": origem}
        if lote := atual():
            return lote.linhas.append(linha)
        try:
            self.banco.gravar([], [linha])
        except Exception as erro:  # o histórico não pode estragar a rolagem
            print("histórico não gravou:", type(erro).__name__, flush=True)

    def ler(self, quantos=15, *, usuario=None, ficha="", tipo="") -> list[dict]:
        return self.banco.ler_historico(quantos, usuario, ficha, tipo)


class Mesa:
    def __init__(self, banco, pasta: Path, guild_id: int):
        self.banco, self.pasta, self.versoes = banco, Path(pasta), {}
        (self.pasta / "dados").mkdir(parents=True, exist_ok=True)
        self._no_disco = Arquivo._gravar
        self._corredor, self._porta, self._servidor_ate = None, 0, 0.0
        self.cliente = discord.Client(intents=discord.Intents(guilds=True), allowed_mentions=discord.AllowedMentions.none())
        self.cliente.guild_id_da_mesa = guild_id
        self.arvore = bot.Arvore(self.cliente)
        bot.registrar(self.arvore)
        bot.endereco_do_painel, bot.codigo_da_sala, bot.codigo_vale = link_da_mesa, codigo_da_sala, lambda codigo: vale("sala", codigo)
        # um laço só, como no bot do PC: dois pedidos na mesma cópia não se atropelam
        self.laco = asyncio.new_event_loop()
        threading.Thread(target=self.laco.run_forever, daemon=True).start()
        self._rodar(self._ligar())

    def _rodar(self, tarefa):
        return asyncio.run_coroutine_threadsafe(tarefa, self.laco).result(60)

    async def _ligar(self) -> None:
        await self.cliente._async_setup_hook()
        # conexão nova a cada envio: uma guardada pode ter morrido enquanto o Vercel dormia
        http = self.cliente.http
        http._HTTPClient__session = aiohttp.ClientSession(connector=aiohttp.TCPConnector(force_close=True))
        http._global_over = asyncio.Event()
        http._global_over.set()
        http.request = self._depois_de_gravar(http.request)
        http.token = os.environ.get("DISCORD_TOKEN", "").strip()
        self.cliente.procurar_pessoas = self._procurar_pessoas
        self._usar_esta()

    def _depois_de_gravar(self, mandar):
        async def request(*args, **kwargs):
            await self.confirmar()
            return await mandar(*args, **kwargs)
        return request

    def _usar_esta(self, caminhos=None) -> None:
        """Põe na memória o que está gravado. caminhos: só o que depende deles."""
        mudou = lambda *quais: caminhos is None or any(c in quais for c in caminhos)  # noqa: E731
        Arquivo._gravar, dados = staticmethod(self.gravar), self.pasta / "dados"
        bot.historico = HistoricoNoBanco(self.banco)
        if mudou("dados/vinculos.json") or any(c.startswith("fichas/") for c in caminhos):
            bot.arquivo = Arquivo(self.pasta / "fichas", dados / "vinculos.json")
        if mudou("dados/monstros_da_mesa.json"):
            bot.monstros.usar(dados / "monstros_da_mesa.json")
        if mudou("dados/sessoes.json"):
            bot.sessoes = Sessoes(dados / "sessoes.json")
        if mudou("dados/sala.json"):
            bot.sala = Sala(dados / "sala.json")
        if mudou("dados/links.json"):
            bot.links = Links(dados / "links.json")
        if mudou("dados/combate.json"):
            bot.combate = Combate(dados / "combate.json")

    def fechar(self) -> None:
        self._rodar(self._desligar())
        self.laco.call_soon_threadsafe(self.laco.stop)

    async def _desligar(self) -> None:
        if self._corredor:
            await self._corredor.cleanup()
        await self.cliente.http._HTTPClient__session.close()

    def gravar(self, destino: Path, dados) -> None:
        """Entra no lugar da gravação em disco do bot. Dentro de um pedido, espera para ir tudo junto."""
        caminho = Path(destino).relative_to(self.pasta).as_posix()
        if caminho.endswith(".bak"):  # quem guarda a cópia de segurança é o banco
            return
        versao, lote = self.versoes.get(caminho), atual()
        if lote is None:
            arquivos = {caminho: (destino, dados, versao)}
            return self._gravado(arquivos, self.banco.gravar(self._em_texto(arquivos), []))
        if caminho in lote.arquivos and lote.arquivos[caminho][2] != versao:  # outra cópia mudou no meio do pedido
            raise Conflito(CONFLITO)
        lote.arquivos[caminho] = destino, dados, versao

    @staticmethod
    def _em_texto(arquivos: dict[str, tuple]) -> list[tuple]:
        return [(c, json.dumps(dados, ensure_ascii=False, indent=1), versao) for c, (_, dados, versao) in arquivos.items()]

    def _gravado(self, arquivos: dict[str, tuple], novas: list[int] | None) -> None:
        """O banco respondeu: agora sim, vale na memória. novas=None: outra cópia gravou antes."""
        if novas is None:
            for c in arquivos:
                self.versoes.pop(c, None)  # o próximo pedido relê do banco
            raise Conflito(CONFLITO)
        for (caminho, (destino, dados, _)), nova in zip(arquivos.items(), novas):
            if caminho.startswith("fichas/versoes/"):
                continue
            if nova > self.versoes.get(caminho, 0):  # outro pedido pode já ter lido uma mais nova
                self._no_disco(destino, dados)
                self.versoes[caminho] = nova
        self._usar_esta(arquivos)

    async def confirmar(self) -> None:
        if (lote := atual()) and lote.arquivos:
            await self.despejar(lote)

    async def despejar(self, lote: Lote) -> None:
        """Grava tudo o que o pedido mudou, e o histórico, numa ida ao banco e sem parar os outros jogadores."""
        arquivos, linhas = lote.tirar()
        if not arquivos and not linhas:
            return
        try:
            novas = await asyncio.to_thread(self.banco.gravar, self._em_texto(arquivos), linhas)
        except Exception as erro:  # a mensagem do erro pode trazer o endereço do banco
            print("não gravou:", type(erro).__name__, flush=True)
            if arquivos:
                raise NaoGravou from None
            return  # o histórico não pode estragar a rolagem
        self._gravado(arquivos, novas)

    async def sincronizar(self, toque: tuple[str, str] | None = None) -> bool:
        """Lê o que mudou no banco. toque: (nome, pedido) a reservar na mesma ida; False se outra cópia já ficou com ele."""
        # em outra linha de execução, para o Discord poder ser avisado enquanto o banco acorda
        meu, lidos = (await asyncio.to_thread(self.banco.tomar, *toque, dict(self.versoes)) if toque
                      else (True, await asyncio.to_thread(self.banco.mudancas, dict(self.versoes))))
        novos = [n for n in lidos if n[1] > self.versoes.get(n[0], 0)]  # outro pedido pode ter gravado durante a leitura
        for caminho, versao, texto in novos:
            alvo = self.pasta / caminho
            alvo.parent.mkdir(parents=True, exist_ok=True)
            alvo.write_text(texto, "utf-8")
            alvo.with_suffix(".bak").unlink(missing_ok=True)
            self.versoes[caminho] = versao
            if caminho == "config.json":
                self.cliente.guild_id_da_mesa = int(json.loads(texto)["guild_id"])
        if novos:
            self._usar_esta([n[0] for n in novos])
        return meu

    # --- pedidos ---------------------------------------------------------------
    def atender(self, pedido: dict) -> dict | None:
        """A resposta para o Discord, ou None se ela já saiu pela rede."""
        return {"type": 1} if pedido["type"] == 1 else self._rodar(self._atender(pedido))

    async def _atender(self, pedido: dict) -> dict | None:
        lote = Lote(self._usar_esta, self.despejar).usar()
        saida, estado = Saida(self.confirmar), "acordando" if acordou_agora() else "acordado"
        async_context.set(saida)
        dados = pedido.get("data", {})
        ligacao = self.cliente._connection
        if ligacao.user is None:  # sem ficar conectado, o bot só sabe quem ele é pelo pedido
            ligacao.user = discord.ClientUser(state=ligacao, data={"id": pedido["application_id"], "username": "IceStrahdBot",
                                                                   "discriminator": "0", "avatar": None})
        it = discord.Interaction(data=pedido, state=ligacao)
        if pedido["type"] == 3 and (janela := bot.telas.janela(dados) or it.permissions.manage_guild and bot.tela_combate.janela_de(dados)):
            await it.response.send_modal(janela)  # não depende da mesa, e não abriria depois do aviso de espera
            return saida.guardada
        inicio, tempo = time.perf_counter(), {}
        trabalho = asyncio.ensure_future(self._responder(it, pedido, saida, lote, tempo))
        if pedido["type"] != 4:  # ler, rolar, gravar: tudo conta para o prazo do Discord
            await asyncio.wait([trabalho], timeout=max(0.0, PACIENCIA - demora(pedido) / 1000))
            if not trabalho.done():
                estado += ", com aviso de espera"
                await saida.adiar(pedido, self.cliente.http._HTTPClient__session)
        await trabalho
        print(f"{pedido['type']} {dados.get('name') or dados.get('custom_id')}: {demora(pedido)} ms ({estado}), "
              f"dados {(tempo.get('leu', inicio) - inicio) * 1000:.0f} ms", flush=True)
        return saida.guardada

    async def _responder(self, it: discord.Interaction, pedido: dict, saida: Saida, lote: Lote, tempo: dict) -> None:
        dados = pedido.get("data", {})
        so_regras = pedido["type"] == 4 and dados.get("name") in ("regra", "regras") and self.cliente.guild_id_da_mesa
        toque = (nome, str(pedido["id"])) if (nome := bot.telas.toque(pedido)) else None
        try:
            if not so_regras and not await self.sincronizar(toque):  # antes de qualquer dado
                return await saida.dizer({"type": 6})
        except Exception as erro:  # a mensagem do erro pode trazer o endereço do banco
            print("banco não abriu:", type(erro).__name__, flush=True)
            return await saida.dizer({"type": 8, "data": {"choices": []}} if pedido["type"] == 4 else SEM_BANCO)
        tempo["leu"] = time.perf_counter()
        if not await saida.viva():  # o Discord desistiu antes de começar: rolar agora seria uma jogada que ninguém vê
            if toque:
                await asyncio.to_thread(self.banco.largar, *toque)
            return
        antiga = next((o for o in dados.get("options", []) if o.get("type") == 1), None) if pedido["type"] == 2 and dados.get("name") == "ficha" else None
        if antiga:
            await bot.ficha_antiga(it, antiga)
        elif pedido["type"] in (2, 4):
            try:
                await self.arvore._call(it)
            except AppCommandError as erro:
                await self.arvore.on_error(it, erro)
        else:
            await bot.clique(it, self.sincronizar)
        try:
            await self.despejar(lote)
        except ErroDeFicha as erro:  # mudou algo depois de responder, e não gravou
            await bot.explicar_erro(it, erro)

    # --- janelinha do Owlbear ---------------------------------------------------
    def sala(self, codigo: str) -> dict | None:
        return self._rodar(self._sala(codigo))

    async def _sala(self, codigo: str) -> dict | None:
        await self.sincronizar()
        if not hmac.compare_digest(codigo.encode(), bot.sala.codigo.encode()):  # assinado pelo bot, mas já trocado
            return None
        idade = await asyncio.to_thread(self.banco.idade, "dados/combate.json")
        return publica(bot.combate, bot.ordem_do_combate(), idade)

    # --- Mesa do Mestre, no navegador ------------------------------------------
    async def _conhecer_servidor(self) -> None:
        """Canais e permissões. No PC eles chegam pela conexão; aqui é preciso perguntar, de dez em dez minutos."""
        if time.monotonic() < self._servidor_ate:
            return
        self._servidor_ate = time.monotonic() + 60  # se falhar, tenta de novo daqui a pouco
        http, ligacao, guild = self.cliente.http, self.cliente._connection, self.cliente.guild_id_da_mesa
        try:
            eu, dados, canais = await asyncio.gather(http.request(Route("GET", "/users/@me")),
                                                     http.get_guild(guild), http.get_all_guild_channels(guild))
            ligacao.user = discord.ClientUser(state=ligacao, data=eu)
            membro = await http.get_member(guild, int(eu["id"]))
            ligacao._add_guild(discord.Guild(data={**dados, "channels": canais, "members": [membro]}, state=ligacao))
            self.cliente._ready.set()
            self._servidor_ate += 540
        except Exception as erro:
            print("servidor do Discord não respondeu:", type(erro).__name__, flush=True)

    async def _procurar_pessoas(self, texto: str, limit: int) -> list[discord.Member]:
        rota = Route("GET", "/guilds/{guild_id}/members/search", guild_id=self.cliente.guild_id_da_mesa)
        achados = await self.cliente.http.request(rota, params={"query": texto, "limit": limit})
        servidor = self.cliente.get_guild(self.cliente.guild_id_da_mesa)
        return [discord.Member(data=m, guild=servidor, state=self.cliente._connection) for m in achados]

    def painel(self, rota: str, filtros: dict[str, str], corpo: bytes | None) -> tuple[int, dict | list]:
        return self._rodar(self._painel_web(rota, filtros, corpo))

    @web.middleware
    async def _num_lote(self, pedido: web.Request, handler):
        """Cada pedido da Mesa também grava tudo junto. Se der erro, nada do que ele mudou vale."""
        lote = Lote(self._usar_esta, self.despejar).usar()
        try:
            resposta = await handler(pedido)
        except Exception:
            linhas = lote.linhas
            lote.descartar()
            lote.linhas = linhas
            await self.despejar(lote)
            raise
        await self.despejar(lote)
        return resposta

    async def _painel_web(self, rota: str, filtros: dict[str, str], corpo: bytes | None) -> tuple[int, dict | list]:
        """Repassa ao mesmo servidor do painel do PC, que aqui só escuta dentro desta cópia."""
        try:
            await self.sincronizar()
        except Exception as erro:
            print("banco não abriu:", type(erro).__name__, flush=True)
            return 503, {"erro": SEM_BANCO["data"]["content"]}
        await self._conhecer_servidor()
        if not self._corredor:
            app = criar_app(bot, self.cliente)
            app.middlewares.append(self._num_lote)
            self._corredor = web.AppRunner(app, access_log=None)
            await self._corredor.setup()
            await web.TCPSite(self._corredor, "127.0.0.1", 0).start()
            self._porta = self._corredor.addresses[0][1]
        async with self.cliente.http._HTTPClient__session.request(
                "GET" if corpo is None else "POST", f"http://127.0.0.1:{self._porta}/api/{rota}", params=filtros, data=corpo,
                headers={"X-Painel": "1", "Content-Type": "application/json"}) as r:
            return r.status, await r.json()


_mesa: Mesa | None = None
_trava = threading.Lock()


def mesa() -> Mesa:
    global _mesa
    with _trava:
        if _mesa is None:
            from icebot.banco import compartilhado
            guild = os.environ.get("GUILD_ID", "").strip()
            _mesa = Mesa(compartilhado(), Path(tempfile.mkdtemp(prefix="mesa")), int(guild) if guild.isdecimal() else 0)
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


# --- janelinha do Owlbear, só leitura ----------------------------------------------
def ordem_da_sala(codigo: str) -> tuple[int, dict] | tuple[int, dict, dict]:
    """O que está em icebot/sala.py, para quem tem o código. Falso, vencido ou trocado: a mesma resposta."""
    try:
        r = mesa().sala(codigo) if vale("sala", codigo) else None  # código falso não chega ao banco
    except Exception as erro:  # a mensagem do erro pode trazer o endereço do banco
        print("banco não abriu:", type(erro).__name__, flush=True)
        return 503, {"erro": SEM_BANCO["data"]["content"]}
    if r is None:
        return 404, {"erro": "Sala não encontrada."}
    # o Vercel guarda por 4 segundos: a mesa inteira olhando gasta uma consulta só. O navegador não guarda
    return 200, r, {"Cache-Control": "max-age=0", "Vercel-CDN-Cache-Control": "max-age=4"}


# --- entrada do Mestre -------------------------------------------------------------
LEITURAS, SESSAO = {"sessoes", "estado", "geral", "monstros", "monstro_guardado", "ficha", "monstro", "sugestoes", "historico", "owlbear"}, 30 * 86400
SALA = 180 * 86400


def _selo(tipo: str, ate: str) -> str:
    segredo = hashlib.sha256(b"mesa-do-mestre:" + os.environ.get("DISCORD_TOKEN", "").strip().encode()).digest()
    return hmac.new(segredo, f"{tipo}.{ate}".encode(), "sha256").hexdigest()


def assinar(tipo: str, segundos: int) -> str:
    """Um passe que só o bot sabe fazer. Trocar o token do bot no Discord cancela todos."""
    ate = str(int(time.time()) + segundos)
    return f"{ate}.{_selo(tipo, ate)}"


def vale(tipo: str, passe) -> bool:
    if not isinstance(passe, str) or not os.environ.get("DISCORD_TOKEN", "").strip():
        return False
    ate, _, selo = passe.partition(".")
    return (ate.isascii() and ate.isdigit() and hmac.compare_digest(_selo(tipo, ate).encode(), selo.encode("utf-8", "replace"))
            and int(ate) > time.time())


def link_da_mesa() -> str:
    # a chave vai depois do #, que o navegador não manda ao servidor: não fica em registro nenhum
    site = os.environ.get("VERCEL_PROJECT_PRODUCTION_URL", "ice-strahd-bot.vercel.app")
    return f"<https://{site}/mesa.html#chave={assinar('entrada', 300)}>\n-# O link vale 5 minutos e abre a mesa inteira: não passe adiante. Depois de entrar, o navegador fica lembrado por 30 dias."


def codigo_da_sala(novo: bool = False) -> str:
    """O código que liga a janelinha do Owlbear. Só vale o que está guardado: trocar cancela o antigo sem mexer no token do bot."""
    atual, prazo = bot.sala.codigo, SALA
    if vale("sala", atual):
        if not novo:
            return atual
        # o prazo é o que torna um código diferente do outro: sempre maior, para um cancelado nunca voltar
        prazo = max(SALA, int(atual.split(".")[0]) + 1 - int(time.time()))
    codigo = assinar("sala", prazo)
    bot.sala.guardar(codigo)
    return codigo


def _biscoito(valor: str, segundos: int) -> dict[str, str]:
    return {"Set-Cookie": f"mesa={valor}; Max-Age={segundos}; Path=/; HttpOnly; Secure; SameSite=Strict"}


def de_fora(cabecalhos) -> bool:
    """Outro site aberto no mesmo navegador não pode mandar comandos."""
    origem = cabecalhos.get("Origin")
    return cabecalhos.get("X-Painel") != "1" or (origem is not None and urlsplit(origem).netloc != cabecalhos.get("Host"))


def entrar(corpo: bytes) -> tuple[int, dict, dict]:
    try:
        chave = json.loads(corpo)["chave"]
    except (ValueError, KeyError, TypeError):
        chave = None
    if not vale("entrada", chave):
        return 401, {"erro": "Este link venceu. Use /mestre painel no Discord para receber outro."}, {}
    return 200, {"ok": True}, _biscoito(assinar("sessao", SESSAO), SESSAO)


def sair() -> tuple[int, dict, dict]:
    return 200, {"ok": True}, _biscoito("", 0)


def painel_do_mestre(cabecalhos, rota: str, filtros: dict[str, str], corpo: bytes | None) -> tuple[int, dict | list]:
    try:
        passe = SimpleCookie(cabecalhos.get("Cookie", ""))["mesa"].value
    except (KeyError, CookieError):
        passe = None
    if not vale("sessao", passe):
        return 401, {"erro": "Entre pelo link do comando /mestre painel, no Discord."}
    if rota not in (LEITURAS if corpo is None else {"comando"}):
        return 404, {"erro": "Não existe."}
    return mesa().painel(rota, filtros, corpo)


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
