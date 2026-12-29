"""Banco online (Postgres, no Neon) no lugar dos arquivos do PC. Uma linha por arquivo, com o número da versão.

A versão impede que duas mudanças feitas ao mesmo tempo se apaguem: só grava quem partiu da última.
"""
import json
import os
import threading

import psycopg

TABELAS = """
CREATE TABLE IF NOT EXISTS arquivos (
    caminho text PRIMARY KEY, versao bigint NOT NULL DEFAULT 1, conteudo text NOT NULL, quando timestamptz NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS historico (id bigserial PRIMARY KEY, linha jsonb NOT NULL);
"""
# quem pegou cada toque da /ficha: o dedo que bate duas vezes pode cair em duas cópias do bot
TOQUES = "CREATE TABLE IF NOT EXISTS toques (chave text PRIMARY KEY, dono text NOT NULL, quando timestamptz NOT NULL DEFAULT now())"
TRAVA = 30  # segundos. Depois disso o botão volta a valer: a resposta pode ter se perdido
HISTORICO = "INSERT INTO historico (linha) SELECT l FROM jsonb_array_elements(%s::jsonb) WITH ORDINALITY AS t(l, n) {se} ORDER BY n"
MUDANCAS = ("SELECT caminho, versao, conteudo FROM arquivos WHERE caminho NOT LIKE %s "
            "AND versao IS DISTINCT FROM (%s::jsonb ->> caminho)::bigint")
VERSOES = "fichas/versoes/%"  # cópias antigas das fichas: guardadas, mas não são lidas a cada comando


class Banco:
    def __init__(self, endereco: str):
        self._endereco, self._conexao, self._trava = endereco, None, threading.RLock()

    def _usar(self, sql: str, dados=(), repetir: bool = False) -> list[tuple]:
        """repetir: só para leitura. A conexão pode ter caído enquanto o Vercel dormia."""
        with self._trava:
            for tentativa in (1, 2):
                try:
                    if self._conexao is None or self._conexao.closed:
                        # sem comandos preparados: o Neon divide as conexões entre as cópias do bot
                        self._conexao = psycopg.connect(self._endereco, autocommit=True, prepare_threshold=None, connect_timeout=8)
                    cursor = self._conexao.execute(sql, dados)
                    return cursor.fetchall() if cursor.description else []
                except (psycopg.OperationalError, psycopg.InterfaceError):
                    if self._conexao is not None:
                        self._conexao.close()
                    self._conexao = None
                    if tentativa == 2 or not repetir:
                        raise

    def conectar(self) -> None:
        self._usar("SELECT 1", repetir=True)

    def mudancas(self, versoes: dict[str, int]) -> list[tuple[str, int, str]]:
        """O que mudou desde as versões que esta cópia já tem."""
        return self._usar(MUDANCAS, (VERSOES, json.dumps(versoes)), repetir=True)

    def tomar(self, chave: str, dono: str, versoes: dict[str, int]) -> tuple[bool, list[tuple[str, int, str]]]:
        """Lê o que mudou e, na mesma ida, reserva o toque. False: outro pedido já ficou com ele. Só um dono consegue, em qualquer cópia."""
        sql = ("WITH meu AS (INSERT INTO toques (chave, dono) VALUES (%s, %s) ON CONFLICT (chave) DO UPDATE SET dono = excluded.dono, quando = now() "
               "WHERE toques.dono = excluded.dono OR toques.quando < now() - make_interval(secs => %s) RETURNING 1), "
               "velhos AS (DELETE FROM toques WHERE quando < now() - interval '1 day' AND chave <> %s) "
               f"SELECT '', (SELECT count(*) FROM meu), '' UNION ALL ({MUDANCAS})")
        dados = chave, dono, TRAVA, chave, VERSOES, json.dumps(versoes)
        for _ in range(3):
            try:
                (_, meu, _), *lidos = self._usar(sql, dados, repetir=True)
                return bool(meu), lidos
            except psycopg.errors.UndefinedTable:  # a primeira vez neste banco
                try:
                    self._usar(TOQUES)
                except (psycopg.errors.UniqueViolation, psycopg.errors.DuplicateTable):
                    pass  # outra cópia criou agora mesmo
        raise RuntimeError("a tabela dos toques não abriu")

    def largar(self, chave: str, dono: str) -> None:
        """O pedido não chegou a fazer nada: tocar de novo vale."""
        self._usar("DELETE FROM toques WHERE chave = %s AND dono = %s", (chave, dono))

    def gravar(self, arquivos: list[tuple[str, str, int | None]], linhas: list[dict] = ()) -> list[int] | None:
        """Tudo o que um pedido mudou, ou nada. arquivos: (caminho, texto, versão de onde partiu). Devolve as versões novas.

        None: outra cópia gravou antes, e nada foi gravado. O comum, um arquivo e o histórico, é uma ida só ao banco.
        """
        historico = json.dumps(list(linhas), ensure_ascii=False)
        if not arquivos:
            self._usar(HISTORICO.format(se=""), (historico,))
            return []
        if len(arquivos) == 1:
            sql, dados = self._um(*arquivos[0])
            feito = self._usar(f"WITH g AS ({sql}), h AS ({HISTORICO.format(se='WHERE EXISTS (SELECT 1 FROM g)')}) SELECT versao FROM g", (*dados, historico))
            return [feito[0][0]] if feito else None
        with self._trava:
            self.conectar()
            novas = []
            with self._conexao.transaction() as tudo_junto:
                for sql, dados in (self._um(*a) for a in arquivos):
                    linha = self._conexao.execute(sql, dados).fetchone()
                    if not linha:
                        raise psycopg.Rollback(tudo_junto)
                    novas.append(linha[0])
                self._conexao.execute(HISTORICO.format(se=""), (historico,))
        return novas if len(novas) == len(arquivos) else None

    @staticmethod
    def _um(caminho: str, texto: str, versao: int | None) -> tuple[str, tuple]:
        if caminho.startswith(VERSOES[:-1]):
            return ("INSERT INTO arquivos (caminho, conteudo) VALUES (%s, %s) ON CONFLICT (caminho) DO UPDATE "
                    "SET conteudo = excluded.conteudo, versao = arquivos.versao + 1, quando = now() RETURNING versao"), (caminho, texto)
        if versao is None:
            return "INSERT INTO arquivos (caminho, conteudo) VALUES (%s, %s) ON CONFLICT DO NOTHING RETURNING versao", (caminho, texto)
        return ("UPDATE arquivos SET conteudo = %s, versao = versao + 1, quando = now() "
                "WHERE caminho = %s AND versao = %s RETURNING versao"), (texto, caminho, versao)

    def idade(self, caminho: str) -> int:
        """Há quantos segundos o arquivo mudou."""
        linhas = self._usar("SELECT floor(extract(epoch FROM now() - quando))::int FROM arquivos WHERE caminho = %s", (caminho,), repetir=True)
        return linhas[0][0] if linhas else 0

    def ler_historico(self, quantos: int, usuario, ficha: str, tipo: str) -> list[dict]:
        linhas = self._usar("SELECT linha FROM historico WHERE (%s = '' OR linha ->> 'usuario' = %s) AND (%s = '' OR linha ->> 'ficha' = %s) "
                            "AND (%s = '' OR linha ->> 'tipo' = %s) ORDER BY linha ->> 'quando' DESC, id DESC LIMIT %s",
                            (*[str(usuario) if usuario is not None else ""] * 2, *[ficha] * 2, *[tipo] * 2, quantos), repetir=True)
        return [e for e, in linhas]

    def importar(self, arquivos: dict[str, str], historico: list[dict]) -> int:
        """Traz os dados do PC. O que já está no banco nunca é trocado."""
        with self._trava:
            self.conectar()
            with self._conexao.transaction():
                self._conexao.execute(TABELAS)
                novos = sum(self._conexao.execute("INSERT INTO arquivos (caminho, conteudo) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                                                  par).rowcount for par in arquivos.items())
                if historico and not self._conexao.execute("SELECT 1 FROM historico LIMIT 1").fetchone():
                    with self._conexao.cursor() as c:
                        c.executemany("INSERT INTO historico (linha) VALUES (%s::jsonb)",
                                      [(json.dumps(e, ensure_ascii=False),) for e in historico])
        return novos

    def tudo(self) -> tuple[dict[str, str], list[dict]]:
        return (dict(self._usar("SELECT caminho, conteudo FROM arquivos", repetir=True)),
                [e for e, in self._usar("SELECT linha FROM historico ORDER BY id", repetir=True)])


_unico, _trava = None, threading.Lock()


def compartilhado() -> Banco:
    global _unico
    with _trava:
        if _unico is None:
            _unico = Banco(os.environ.get("DATABASE_URL", ""))
        return _unico


def aquecer() -> None:
    """Acorda o banco enquanto o resto do programa ainda carrega."""
    try:
        compartilhado().conectar()
    except Exception as erro:  # quem precisar do banco tenta de novo e avisa
        print("banco não abriu ao acordar:", type(erro).__name__, flush=True)
