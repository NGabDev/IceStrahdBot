"""O combate que o Mestre montou: quem está nele, os monstros e o que cada um já rolou. Fica salvo, para aguentar uma queda do bot."""
import copy
import json
import re
from contextlib import contextmanager
from pathlib import Path

from .condicoes import CONDICOES
from .fichas import Arquivo, ErroDeFicha, normalizar

MAX_MONSTROS = 20
MAX_IGUAIS = 20  # quantos do mesmo grupo têm PV à parte
MAX_TEXTO = 20_000


def _inteiro(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _de_ate(v, menor: int, maior: int) -> bool:
    return _inteiro(v) and menor <= v <= maior


# o que o Mestre pode mudar na ficha de um monstro do combate, e o que cada campo aceita
CONFERE = {
    "nome": lambda v: isinstance(v, str) and 0 < len(v.strip()) <= 60,
    "bonus": lambda v: _de_ate(v, -20, 50),
    "total": lambda v: v is None or _de_ate(v, -30, 99),
    "ca": lambda v: _de_ate(v, 0, 99),
    "pv_maximo": lambda v: _de_ate(v, 1, 9999),
    "pv": lambda v: isinstance(v, list) and 0 < len(v) <= MAX_IGUAIS and all(_de_ate(p, 0, 9999) for p in v),
    "notas": lambda v: isinstance(v, str) and len(v) <= 2000,
    "texto": lambda v: isinstance(v, str) and len(v) <= MAX_TEXTO,
}


# o que dizer quando um valor não serve: sem o campo e o limite, o Mestre fica tentando no escuro
LIMITES = {
    "nome": "O nome precisa ter de 1 a 60 letras.", "bonus": "O bônus de iniciativa vai de -20 a 50.", "total": "A iniciativa vai de -30 a 99.",
    "ca": "A CA vai de 0 a 99.", "pv_maximo": "O PV máximo vai de 1 a 9999.", "pv": "Os PV vão de 0 a 9999.",
    "notas": "As anotações podem ter até 2000 letras.", "texto": f"A ficha pode ter até {MAX_TEXTO} letras.",
}


def _morte_certa(v) -> bool:
    return isinstance(v, list) and len(v) == 2 and all(_de_ate(n, 0, 3) for n in v)


def _condicoes_certas(v, quantos: int) -> bool:
    return isinstance(v, list) and len(v) == quantos and all(
        isinstance(c, dict) and all(_nivel_certo(k, n) for k, n in c.items()) for c in v)


def _nivel_certo(condicao, nivel) -> bool:
    return _de_ate(nivel, 1, 6) if condicao == "exhaustion" else condicao in CONDICOES and _de_ate(nivel, 1, 1)


# PDF 292 e 293: estas condições incluem ficar incapacitado
INCAPAZ = {"incapacitated", "paralyzed", "petrified", "stunned", "unconscious"}


def _concentra_certa(v) -> bool:
    return isinstance(v, dict) and set(v) == {"magia", "cds"} and isinstance(v["magia"], str) and 0 < len(v["magia"]) <= 100 \
        and isinstance(v["cds"], list) and len(v["cds"]) <= 99 and all(_de_ate(cd, 10, 9999) for cd in v["cds"])


def abalar(estado: dict, soma: int, pv: int) -> str:
    """O que um golpe (ou uma condição, com soma 0) faz com a concentração. Um teste por fonte de dano. PDF 204."""
    c = estado.get("concentra")
    if not c:
        return ""
    if not pv or INCAPAZ & set(estado["condicoes"]):
        del estado["concentra"]
        return f"A concentração em **{c['magia']}** acabou."
    if not soma:
        return ""
    cd = max(10, soma // 2)
    c["cds"] = [*c["cds"], cd][-99:]
    return f"Concentração em **{c['magia']}**: falta o teste de resistência de Constituição, **CD {cd}**."


def _prazo_certo(v) -> bool:
    return isinstance(v, list) and len(v) == 2 and _de_ate(v[0], 0, 99999) and (v[1] is None or isinstance(v[1], str))


def _gasto_certo(v) -> bool:
    return isinstance(v, dict) and isinstance(v.get("versao"), str) and isinstance(v.get("restam"), dict) and all(
        re.fullmatch("[1-9]", n) and _de_ate(r, 0, 99) for n, r in v["restam"].items()) and isinstance(v.get("usos", {}), dict) and all(
        _de_ate(r, 0, 999) for r in v.get("usos", {}).values())


DO_COMBATE = ("aberto", "rolado", "jogadores", "monstros", "rolados", "vez", "rodada", "frente", "prazos")  # o que acaba junto com ele


def _quantos(nome: str) -> int:
    """"3 lobos" são três; "Capanga" é um."""
    n = re.match(r"(\d+)\s*x?\s+\S", nome)
    return max(1, min(MAX_IGUAIS, int(n[1]))) if n else 1


class Combate:
    def __init__(self, arq: Path):
        self.arq = Path(arq)
        # os dois não acabam com o combate: valem até o Ice5e mandar outra versão da ficha
        self.gastos: dict[str, dict] = {}  # personagem: {"versao" da ficha, "restam": {nível: espaços}, "usos": {habilidade: restam}}
        self.feridos: dict[str, dict] = {}  # personagem: {"versao", "pv", "condicoes", "morte", "temp": PV temporários que restam}
        self._zerar()
        try:
            d = json.loads(self.arq.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if isinstance(d, dict):
            self._ler(d)

    def _ler(self, d: dict) -> None:
        """O que estiver estragado volta ao começo, sem derrubar o resto."""
        lista = lambda k: d[k] if isinstance(d.get(k), list) else []  # noqa: E731
        gastos = d.get("gastos") if isinstance(d.get("gastos"), dict) else {}
        self.gastos = {k: v for k, v in gastos.items() if _gasto_certo(v)}
        self.aberto, self.rolado = d.get("aberto") is True, d.get("rolado") is True
        self.jogadores = [j for j in lista("jogadores") if isinstance(j, str)]
        self.monstros = [m for m in lista("monstros") if isinstance(m, dict) and isinstance(m.get("nome"), str)
                         and isinstance(m.get("de"), str) and _inteiro(m.get("bonus")) and (m.get("total") is None or _inteiro(m["total"]))]
        for m in self.monstros:  # campo da ficha estragado volta ao valor do livro, sem perder o monstro
            for k in ("ca", "pv_maximo", "pv", "notas", "texto"):
                if k in m and not CONFERE[k](m[k]):
                    del m[k]
            if not _de_ate(m.get("quantos"), 1, MAX_IGUAIS):
                m["quantos"] = _quantos(m["nome"])
            if not _condicoes_certas(m.get("condicoes"), m["quantos"]):
                m.pop("condicoes", None)
        rolados = d.get("rolados") if isinstance(d.get("rolados"), dict) else {}
        self.rolados = {k: v for k, v in rolados.items() if isinstance(v, list) and len(v) == 2 and _inteiro(v[0]) and isinstance(v[1], str)}
        self.vez = d["vez"] if isinstance(d.get("vez"), str) else None
        self.rodada = d["rodada"] if _de_ate(d.get("rodada"), 0, 9999) else 0
        self.frente = [q for q in lista("frente") if isinstance(q, str)]
        self.prazos = {k: v for k, v in d["prazos"].items() if _prazo_certo(v)} if isinstance(d.get("prazos"), dict) else {}
        feridos = d.get("feridos") if isinstance(d.get("feridos"), dict) else {}
        self.feridos = {k: v for k, v in feridos.items() if isinstance(v, dict) and (v.get("pv") is None or _de_ate(v["pv"], 0, 9999))
                        and _condicoes_certas([v.get("condicoes")], 1)}
        for v in self.feridos.values():
            if not _morte_certa(v.get("morte", [0, 0])):
                del v["morte"]
            if not isinstance(v.get("versao", ""), str):
                del v["versao"]
            if "testou" in v and not _de_ate(v["testou"], 1, 9999):
                del v["testou"]
            if "temp" in v and not _de_ate(v["temp"], 0, 9999):
                del v["temp"]
            if not _concentra_certa(v.get("concentra")):
                v.pop("concentra", None)
        self.desfazer = [u for u in lista("desfazer") if isinstance(u, list) and len(u) == 3 and isinstance(u[0], str) and isinstance(u[1], str)
                         and (u[2] is None or isinstance(u[2], dict))]

    def _zerar(self) -> None:
        self.aberto = False
        self.rolado = False  # a mesa já viu uma ordem deste combate
        self.jogadores: list[str] = []
        self.monstros: list[dict] = []  # nome, bonus, de (de onde veio o bônus: só o Mestre vê), total
        self.rolados: dict[str, list] = {}  # personagem: [total, detalhe]
        self.vez: str | None = None  # "j:chave" ou "m:nome"
        self.rodada = 0
        self.frente: list[str] = []  # quem o Mestre pôs na frente num empate
        self.prazos: dict[str, list] = {}  # "quem|n|condição": [rodada em que acaba, na vez de quem]
        self.desfazer: list[list] = []  # [o que foi, em quem, como estava antes]

    @contextmanager
    def tudo_ou_nada(self):
        """Uma jogada recusada no meio não deixa rastro. Na nuvem o lote já faz isso."""
        antes = copy.deepcopy(vars(self))
        try:
            yield
        except ValueError:
            vars(self).update(antes)
            self.gravar()
            raise

    def esquecer(self, chave: str) -> None:
        """A ficha mudou com a pessoa fora da luta: o que estava anotado, e os passos para voltar a isso, eram da ficha velha."""
        if not self.feridos.pop(chave, None):
            return
        quem, passos = f"j:{chave}", []
        self.prazos = {k: v for k, v in self.prazos.items() if not k.startswith(quem + "|")}
        for o_que, em, antes in self.desfazer:
            if em == quem:
                continue
            if em == "*" and "varios" in (antes or {}):
                antes = antes | {"varios": [v for v in antes["varios"] if v[0] != quem]}
                if not antes["varios"]:
                    continue
            for parte in ("descanso", "combate"):
                if em == "*" and isinstance((antes or {}).get(parte), dict) and isinstance(antes[parte].get("feridos"), dict):
                    antes = antes | {parte: antes[parte] | {"feridos": {k: v for k, v in antes[parte]["feridos"].items() if k != chave}}}
            passos.append([o_que, em, antes])
        self.desfazer = passos
        self.gravar()

    def encerrar(self, versoes: dict[str, str] | None = None) -> None:
        """versoes: {personagem: versão da ficha}. Os PV e as condições ficam, e valem enquanto essa for a versão."""
        if self.aberto:
            for k, v in self.feridos.items():
                v["versao"] = (versoes or {}).get(k, "")
                v.pop("testou", None)
            antes = copy.deepcopy({k: getattr(self, k) for k in DO_COMBATE})
            passos = self.desfazer
            self._zerar()
            self.desfazer = [*passos, ["fim do combate", "*", {"combate": antes}]][-10:]
        self.gravar()

    def gravar(self) -> None:
        try:
            Arquivo._gravar(self.arq, {k: getattr(self, k) for k in (*DO_COMBATE, "feridos", "desfazer", "gastos")})
        except Exception:
            self.__init__(self.arq)  # não gravou: na memória também não aconteceu
            raise

    def abrir(self, todos: list[str], versoes: dict[str, str] | None = None) -> None:
        if not self.aberto:
            self._zerar()
            if versoes is not None:  # ferimento de uma ficha que já mudou não volta
                self.feridos = {k: v for k, v in self.feridos.items() if k in versoes and v.get("versao") == versoes[k]}
            self.aberto, self.jogadores = True, list(todos)
            self.gravar()

    def escolher(self, chaves: list[str], saiu: str = "") -> None:
        if saiu:
            self.desfazer = [*self.desfazer, [f"saída de {saiu}", "*", {"jogadores": self.jogadores}]][-10:]
        self.jogadores = list(chaves)  # o que já foi rolado fica guardado: um clique errado não perde o número
        self.gravar()

    def adicionar(self, novos: list[tuple[str, int, str]]) -> list[str]:
        if len(self.monstros) + len(novos) > MAX_MONSTROS:
            raise ErroDeFicha(f"Cabem até {MAX_MONSTROS} monstros ou grupos. Monstros iguais podem ir juntos: `3 lobos`.")
        nomes = []
        for nome, bonus, de in novos:
            usados, n, livre = {normalizar(m["nome"]) for m in self.monstros}, 1, nome
            while normalizar(livre) in usados:
                n += 1
                livre = f"{nome} {n}"
            self.monstros.append({"nome": livre, "bonus": bonus, "de": de, "total": None, "quantos": _quantos(nome)})
            nomes.append(livre)
        self.gravar()
        return nomes

    def remover(self, texto: str) -> str:
        alvo = normalizar(texto)
        iguais = [m for m in self.monstros if normalizar(m["nome"]) == alvo]
        achados = iguais or [m for m in self.monstros if alvo and alvo in normalizar(m["nome"])]
        if len(achados) != 1:
            nomes = ", ".join(m["nome"] for m in achados or self.monstros) or "nenhum monstro"
            raise ErroDeFicha(("Mais de um monstro combina com isso" if achados else "Esse monstro não está no combate") + f". Tenho: {nomes}.")
        onde = self.monstros.index(achados[0])
        self.desfazer = [*self.desfazer, [f"saída de {achados[0]['nome']}", "*", {"monstro": self.monstros.pop(onde), "onde": onde}]][-10:]
        self.gravar()
        return achados[0]["nome"]

    # --- vida e condições de quem joga, e desfazer
    def ferido(self, chave: str, versao: str | None = None) -> dict:
        """O que mudar aqui muda a vida do personagem. Fora do combate também vale: poção não espera a próxima luta."""
        if self.aberto and chave not in self.jogadores:
            raise ErroDeFicha("Esse personagem não está no combate. Marque-o em **Jogadores no combate**.")
        if versao is not None:
            if not self.estado_de(chave, versao):
                self.feridos.pop(chave, None)
            self.feridos.setdefault(chave, {"pv": None, "condicoes": {}})["versao"] = versao
        return self.feridos.setdefault(chave, {"pv": None, "condicoes": {}})

    def estado_de(self, chave: str, versao: str) -> dict:
        """{"pv", "condicoes", "morte", "concentra"} guardado. Na luta, vale sempre; fora dela, até a ficha mudar no Ice5e."""
        v = self.feridos.get(chave, {})
        return v if self.aberto or v.get("versao") == versao else {}

    def condicoes_de(self, chave: str, versao: str) -> dict:
        return {} if self.aberto and chave not in self.jogadores else self.estado_de(chave, versao).get("condicoes", {})

    def mudar_pv(self, chave: str, pv: int) -> None:
        if not _de_ate(pv, 0, 9999):
            raise ErroDeFicha("Os PV vão de 0 a 9999.")
        self.ferido(chave)["pv"] = pv
        abalar(self.feridos[chave], 0, pv)
        if pv:  # recuperou PV: as marcas do teste contra a morte zeram
            self.feridos[chave].pop("morte", None)
            self.feridos[chave].pop("testou", None)
        self.gravar()

    def morte_de(self, chave: str, versao: str) -> list[int]:
        """[sucessos, falhas] do teste contra a morte. Só vale com 0 PV."""
        return list(self.estado_de(chave, versao).get("morte", [0, 0]))

    def testou_agora(self, chave: str) -> bool:
        """O teste contra a morte é um por turno (PDF 198). Sem a vez correndo, não dá para saber."""
        return bool(self.aberto and self.vez) and self.feridos.get(chave, {}).get("testou") == self.rodada

    def marcar_teste(self, chave: str) -> None:
        if self.aberto and self.vez and chave in self.feridos:
            self.feridos[chave]["testou"] = self.rodada
            self.gravar()

    def marcar_morte(self, chave: str, morte: list[int]) -> None:
        if not _morte_certa(morte):
            raise ErroDeFicha("São até 3 sucessos e até 3 falhas.")
        self.ferido(chave)["morte"] = list(morte)
        self.gravar()

    def condicao_de_jogador(self, chave: str, qual: str, nivel: int) -> None:
        if qual not in (*CONDICOES, "exhaustion") or nivel != 0 and not _nivel_certo(qual, nivel):
            raise ErroDeFicha("Não conheço essa condição, ou o nível não serve. A exaustão vai de 1 a 6.")
        condicoes = self.ferido(chave)["condicoes"]
        condicoes.pop(qual, None)
        if nivel:
            condicoes[qual] = nivel
        abalar(self.feridos[chave], 0, 1)
        self.gravar()

    def escrever_iniciativa(self, chave: str, total: int | None) -> None:
        """O dado foi rolado na mesa de verdade. None, antes da ordem sair: a Mesa volta a rolar."""
        if not self.aberto or chave not in self.jogadores:
            raise ErroDeFicha("Esse personagem não está no combate. Marque-o em **Jogadores no combate**.")
        if total is None and self.rolado:
            raise ErroDeFicha("A ordem já saiu: escreva o número da iniciativa.")
        if total is None:
            self.rolados.pop(chave, None)
        else:
            self.rolados[chave] = [total, "digitado"]
        self.gravar()

    def marcar_prazo(self, quem: str, n: int, condicao: str, rodadas: int) -> None:
        """Chamar ao pôr a condição, antes do que grava. 0: sem prazo. Tirar a condição não mexe aqui: assim o Desfazer devolve as duas."""
        chave = f"{quem}|{n}|{condicao}"
        self.prazos.pop(chave, None)
        if rodadas and self.aberto:
            self.prazos[chave] = [max(1, self.rodada) + rodadas, self.vez]

    def prazo_de(self, lugar: dict[str, int], quem: str, n: int, condicao: str) -> int | None:
        """Rodadas que faltam, 0 se o tempo acabou, None se não tem prazo. lugar: {quem: posição na ordem}."""
        if not (p := self.prazos.get(f"{quem}|{n}|{condicao}")):
            return None
        fim, vez = p
        falta = fim - max(1, self.rodada)
        chegou = self.vez is not None and lugar.get(self.vez, 0) >= lugar.get(vez, 0)
        return falta if falta > 0 else 0 if falta < 0 or chegou else 1

    def prazos_de(self, lugar: dict[str, int], quem: str, n: int, condicoes: dict) -> dict[str, int]:
        return {c: p for c in condicoes if (p := self.prazo_de(lugar, quem, n, c)) is not None}

    def concentra_de(self, chave: str, versao: str) -> dict | None:
        """{"magia", "cds" dos testes que faltam}, ou None."""
        return None if self.aberto and chave not in self.jogadores else self.estado_de(chave, versao).get("concentra")

    def concentrar(self, chave: str, versao: str, nome: str, magia: str) -> None:
        """Começa a se concentrar; a magia de antes acaba. Quem está fora da luta aberta não é acompanhado."""
        if self.aberto and chave not in self.jogadores or (self.concentra_de(chave, versao) or {}).get("magia") == magia:
            return
        estado = self.ferido(chave, versao)
        self.lembrar(f"concentração de {nome}", f"j:{chave}")
        estado["concentra"] = {"magia": magia[:100], "cds": []}
        self.gravar()

    def testar_concentracao(self, chave: str, nome: str, manteve: bool) -> None:
        self.lembrar(f"concentração de {nome}", f"j:{chave}")
        if manteve:
            self.feridos[chave]["concentra"]["cds"].pop(0)
        else:
            del self.feridos[chave]["concentra"]
        self.gravar()

    def espacos_de(self, chave: str, versao: str, da_ficha: dict) -> dict[int, tuple[int, int]]:
        """{nível: (restam, total)}: os da ficha com o que a Mesa gastou. Ficha exportada de novo volta a mandar."""
        gasto = self.gastos.get(chave, {})
        restam = gasto["restam"] if gasto.get("versao") == versao else {}
        return {n: (max(0, min(restam.get(str(n), r), total)), total) for n, (r, total) in da_ficha.items()}

    def mudar_espaco(self, chave: str, versao: str, nivel: int, restam: int, o_que: str) -> None:
        self.mudar_espacos(chave, versao, {nivel: restam}, o_que)

    def usos_de(self, chave: str, versao: str) -> dict[str, int]:
        """{habilidade: usos que restam}, só do que foi gasto aqui com esta ficha."""
        gasto = self.gastos.get(chave, {})
        return gasto.get("usos", {}) if gasto.get("versao") == versao else {}

    def mudar_espacos(self, chave: str, versao: str, restam: dict[int, int], o_que: str, usos: dict[str, int] | None = None) -> None:
        """Vários níveis e habilidades de uma vez: uma gravação e um passo no Desfazer."""
        antes = self.gastos.get(chave)
        self.desfazer = [*self.desfazer, [o_que, "*", {"gastos": chave, "antes": antes}]][-10:]
        niveis = antes["restam"] if antes and antes["versao"] == versao else {}
        self.gastos[chave] = {"versao": versao, "restam": niveis | {str(n): r for n, r in restam.items()}, "usos": self.usos_de(chave, versao) | (usos or {})}
        self.gravar()

    def descansar(self, quem: dict[str, dict]) -> None:
        """Descanso longo (PDF 187). quem: {personagem: {"versao", "pv" depois do descanso, "espacos": {nível: total}, "usos": {habilidade: total}}}."""
        self.desfazer = [*self.desfazer, ["descanso longo", "*", {"descanso": copy.deepcopy({"feridos": self.feridos, "gastos": self.gastos})}]][-10:]
        for k, d in quem.items():
            condicoes = dict(self.estado_de(k, d["versao"]).get("condicoes", {}))
            if (exaustao := condicoes.pop("exhaustion", 0)) > 1:
                condicoes["exhaustion"] = exaustao - 1
            self.feridos[k] = {"pv": d["pv"], "condicoes": condicoes, "versao": d["versao"], "temp": 0}  # os temporários acabam no descanso longo (PDF 199)
            if d["espacos"] or d["usos"]:
                self.gastos[k] = {"versao": d["versao"], "restam": {str(n): total for n, total in d["espacos"].items()},
                                  "usos": self.usos_de(k, d["versao"]) | d["usos"]}
        self.gravar()

    def _estado_de(self, quem: str) -> dict | None:
        if quem[0] == "j":
            return copy.deepcopy(self.feridos.get(quem[2:]))
        m = self.monstro(quem[2:])
        return copy.deepcopy({k: m[k] for k in ("pv", "condicoes") if k in m})

    def lembrar(self, o_que: str, quem: str) -> None:
        """Chamar antes de mudar vida ou condição. Quem grava é a mudança."""
        self.desfazer = [*self.desfazer, [o_que, quem, self._estado_de(quem)]][-10:]

    def mudar_varios(self, o_que: str, novos: dict[str, dict]) -> None:
        """Dano em área: muda todos, grava uma vez e guarda um passo só para desfazer. novos: {quem: {"pv", "condicoes", ...}}."""
        self.desfazer = [*self.desfazer, [o_que, "*", {"varios": [[q, self._estado_de(q)] for q in novos]}]][-10:]
        for quem, novo in novos.items():
            self._voltar(quem, copy.deepcopy(novo))
        self.gravar()

    def _voltar(self, quem: str, estado: dict | None) -> bool:
        """Põe vida e condições como em estado. False: já saiu do combate."""
        if quem[:1] == "j":
            self.feridos.pop(quem[2:], None)
            if estado:
                self.feridos[quem[2:]] = estado
            return True
        m = next((m for m in self.monstros if m["nome"] == quem[2:]), None)
        if m is None:
            return False
        for k in ("pv", "condicoes"):
            m.pop(k, None)
        m.update(estado or {})
        return True

    def voltar_atras(self) -> str:
        while self.desfazer:
            o_que, quem, antes = self.desfazer.pop()
            if quem == "*":  # alguém saiu: volta como estava
                m = (antes or {}).get("monstro")
                if isinstance((antes or {}).get("combate"), dict):
                    self._ler(antes["combate"] | {k: getattr(self, k) for k in ("feridos", "gastos", "desfazer")})
                elif isinstance((antes or {}).get("descanso"), dict):
                    self._ler({k: getattr(self, k) for k in (*DO_COMBATE, "desfazer")} | {k: antes["descanso"].get(k) for k in ("feridos", "gastos")})
                elif isinstance(m, dict) and all(x["nome"] != m.get("nome") for x in self.monstros):
                    self.monstros.insert(antes.get("onde", 0), m)
                elif isinstance((antes or {}).get("jogadores"), list):
                    self.jogadores = antes["jogadores"]
                elif isinstance((antes or {}).get("gastos"), str):
                    self.gastos.pop(antes["gastos"], None)
                    if _gasto_certo(antes.get("antes")):
                        self.gastos[antes["gastos"]] = antes["antes"]
                elif isinstance((antes or {}).get("varios"), list):
                    if not any([self._voltar(q, a) for q, a in antes["varios"]]):  # a lista faz todos voltarem, e não só o primeiro
                        continue
                else:
                    continue
            elif not self._voltar(quem, antes):  # já saiu do combate: desfaz o anterior
                continue
            self.gravar()
            return o_que
        self.gravar()
        raise ErroDeFicha("Não há nada para desfazer.")

    # --- de quem é a vez: ordem é [{"quem", "nome", "total", "caiu"}], de quem joga antes para quem joga depois
    def passar(self, ordem: list[dict], passo: int) -> None:
        """Anda uma vez para a frente (1) ou para trás (-1), pulando quem caiu. No fim da lista, muda a rodada."""
        if not self.rolado or not ordem:
            raise ErroDeFicha("Role a iniciativa antes: é ela que dá a ordem.")
        if all(o["caiu"] for o in ordem):
            raise ErroDeFicha("Todos do combate caíram.")
        onde, rodada = next((i for i, o in enumerate(ordem) if o["quem"] == self.vez), None), max(1, self.rodada)
        if onde is None:
            onde = -1 if passo > 0 else 0
        while True:
            onde += passo
            if not 0 <= onde < len(ordem):
                onde, rodada = onde % len(ordem), rodada + passo
            if rodada < 1:
                raise ErroDeFicha("Já está no começo do combate.")
            if not ordem[onde]["caiu"]:
                break
        self.vez, self.rodada = ordem[onde]["quem"], rodada
        self.gravar()

    def dar_a_vez(self, ordem: list[dict], quem: str) -> None:
        if not self.rolado or not any(o["quem"] == quem for o in ordem):
            raise ErroDeFicha("Quem você escolheu não está na ordem do combate.")
        self.vez, self.rodada = quem, max(1, self.rodada)
        self.gravar()

    def desempatar(self, quem: str) -> None:
        self.frente = [quem] + [q for q in self.frente if q != quem]
        self.gravar()

    def acertar_a_vez(self, antes: list[dict], agora: list[dict]) -> None:
        """Quem tinha a vez saiu do combate: ela passa para o seguinte."""
        ficaram = [o["quem"] for o in agora]
        if self.vez is None or self.vez in ficaram:
            return
        onde = next((i for i, o in enumerate(antes) if o["quem"] == self.vez), len(antes))
        self.vez = next((o["quem"] for o in antes[onde + 1:] if o["quem"] in ficaram and not o["caiu"]), None)
        if not self.vez and ficaram:
            self.vez, self.rodada = next((o["quem"] for o in agora if not o["caiu"]), ficaram[0]), self.rodada + 1
        self.gravar()

    def monstro(self, nome: str) -> dict:
        achado = next((m for m in self.monstros if normalizar(m["nome"]) == normalizar(nome)), None)
        if not achado:
            raise ErroDeFicha("Esse monstro não está mais no combate.")
        return achado

    @staticmethod
    def ficha(m: dict, livro: dict | None) -> dict:
        """O que o Mestre mudou, por cima do que está no livro (livro=None: monstro que só tem bônus)."""
        texto = livro["texto"] if livro else ""
        numero = lambda sigla: int(n[1]) if (n := re.search(rf"\*\*{sigla}:\*\* (\d+)", texto)) else None  # noqa: E731
        ca, maximo = m.get("ca", numero("CA")), m.get("pv_maximo", numero("PV"))
        pv = m.get("pv") if maximo else None
        if not pv or len(pv) != m["quantos"]:
            pv = [maximo] * m["quantos"]
        for sigla, valor in (("CA", ca), ("PV", maximo)):  # o texto acompanha os campos
            texto = re.sub(rf"(\*\*{sigla}:\*\* )\d+", rf"\g<1>{valor}", texto, count=1)
        return {"nome": m["nome"], "de": m["de"], "bonus": m["bonus"], "total": m["total"], "ca": ca, "pv_maximo": maximo,
                "pv": [min(p, maximo) if maximo else None for p in pv], "notas": m.get("notas", ""),
                "condicoes": m.get("condicoes") or [{} for _ in pv],
                "texto": m.get("texto", texto), "texto_mudado": "texto" in m}

    def individuo(self, nome: str, quem: int) -> dict:
        m = self.monstro(nome)
        if not _de_ate(quem, 0, m["quantos"] - 1):
            raise ErroDeFicha("Esse grupo não tem tantos assim.")
        return m

    def condicao(self, nome: str, quem: int, qual: str, nivel: int) -> None:
        """nivel 0 tira a condição."""
        m = self.individuo(nome, quem)
        if qual not in (*CONDICOES, "exhaustion") or nivel != 0 and not _nivel_certo(qual, nivel):
            raise ErroDeFicha("Não conheço essa condição, ou o nível não serve. A exaustão vai de 1 a 6.")
        todas = m.setdefault("condicoes", [{} for _ in range(m["quantos"])])
        todas[quem].pop(qual, None)
        if nivel:
            todas[quem][qual] = nivel
        self.gravar()

    def editar(self, nome: str, mudancas: dict, livro: dict | None) -> None:
        """Muda só este monstro, só neste combate. Um valor errado recusa tudo."""
        m = self.monstro(nome)
        antes = self.ficha(m, livro)
        if not mudancas or not all(k in CONFERE and (CONFERE[k](v) or k == "texto" and v is None) for k, v in mudancas.items()):
            ruim = next((k for k, v in mudancas.items() if k in CONFERE and not CONFERE[k](v)), "")
            raise ErroDeFicha(LIMITES.get(ruim, "Não entendi o que mudar neste monstro.") + " O valor de antes continua.")
        novo, troca = m | mudancas, {}
        if "nome" in mudancas:
            novo["nome"] = mudancas["nome"].strip()
            if any(o is not m and normalizar(o["nome"]) == normalizar(novo["nome"]) for o in self.monstros):
                raise ErroDeFicha(f"Outro monstro do combate já se chama **{novo['nome']}**.")
            troca = {f"m:{m['nome']}": f"m:{novo['nome']}"}
            velho = f"m:{m['nome']}|"
            self.prazos = {f"m:{novo['nome']}|{k[len(velho):]}" if k.startswith(velho) else k: v for k, v in self.prazos.items()}
        if novo.get("texto", "") is None:
            del novo["texto"]  # volta ao do livro
        maximo = novo.get("pv_maximo", antes["pv_maximo"])
        if "pv" in mudancas and (not maximo or len(novo["pv"]) != m["quantos"] or max(novo["pv"]) > maximo):
            raise ErroDeFicha("Os PV precisam ficar entre 0 e o máximo. Preencha antes o **PV máximo**.")
        if "pv_maximo" in mudancas and "pv" not in mudancas:  # quem estava inteiro continua inteiro
            novo["pv"] = [maximo if p in (None, antes["pv_maximo"]) else min(p, maximo) for p in antes["pv"]]
        m.clear()
        m.update(novo)
        self.vez, self.frente = troca.get(self.vez, self.vez), [troca.get(q, q) for q in self.frente]
        self.desfazer = [[o, troca.get(q, q), a if not (a or {}).get("varios") else {"varios": [[troca.get(x, x), y] for x, y in a["varios"]]}]
                         for o, q, a in self.desfazer]
        self.gravar()
