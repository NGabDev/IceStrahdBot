"""Lê a ficha exportada do Ice5e (JSON) e calcula os bônus pelas regras de 2014."""
import json
import os
import re
import unicodedata
from pathlib import Path

ATRIBUTOS = {
    "strength": "Força", "dexterity": "Destreza", "constitution": "Constituição",
    "intelligence": "Inteligência", "wisdom": "Sabedoria", "charisma": "Carisma",
}
PERICIAS = {
    "acrobatics": ("Acrobacia", "dexterity"), "animalHandling": ("Adestrar Animais", "wisdom"),
    "arcana": ("Arcanismo", "intelligence"), "athletics": ("Atletismo", "strength"),
    "deception": ("Enganação", "charisma"), "history": ("História", "intelligence"),
    "insight": ("Intuição", "wisdom"), "intimidation": ("Intimidação", "charisma"),
    "investigation": ("Investigação", "intelligence"), "medicine": ("Medicina", "wisdom"),
    "nature": ("Natureza", "intelligence"), "perception": ("Percepção", "wisdom"),
    "performance": ("Atuação", "charisma"), "persuasion": ("Persuasão", "charisma"),
    "religion": ("Religião", "intelligence"), "sleightOfHand": ("Prestidigitação", "dexterity"),
    "stealth": ("Furtividade", "dexterity"), "survival": ("Sobrevivência", "wisdom"),
}
MAX_BYTES = 2_000_000


class ErroDeFicha(ValueError):
    """Problema na ficha; a mensagem vai para o usuário."""


def normalizar(texto) -> str:
    sem_acento = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", sem_acento.lower()).strip()


def inteiro(valor, padrao: int = 0) -> int:
    try:
        return int(valor)
    except (TypeError, ValueError, OverflowError):
        return padrao


def numero(valor) -> float:
    try:
        n = float(valor)
    except (TypeError, ValueError):
        return 0.0
    return n if abs(n) < 1e9 else 0.0


def com_sinal(n: int) -> str:
    return f"{n:+d}".replace("-", "−")


class Ficha:
    def __init__(self, dados: dict):
        try:
            self.c = dados["character"]
            self.nome = str(self.c["details"]["name"]).strip()[:80]
            self.combate = self.c["combat"]
            for a in ATRIBUTOS:
                int(self.c["attributes"][a]["score"])
            validos = (isinstance(self.combate, dict) and isinstance(self.c["skills"], dict)
                       and isinstance(self.c["equipment"], dict))
        except (KeyError, TypeError, ValueError):
            validos = False
        if not validos or not normalizar(self.nome):
            raise ErroDeFicha("Esse arquivo não parece uma ficha exportada do Ice5e (Exportar JSON do ICE).")
        self.dados = dados
        quando = dados.get("exportedAt")
        # hora UTC em que o Ice5e gerou o arquivo; no formato ISO, comparar texto é comparar data
        self.exportada = quando if isinstance(quando, str) and re.match(r"\d{4}-\d\d-\d\dT\d\d:\d\d", quando) else ""

    @property
    def ajustes(self) -> dict:
        """Valores que o jogador fixou à mão no Ice5e (ex.: hp.max). O app mostra estes, não os calculados."""
        lista = self.c.get("overrides")
        return {o["target"]: inteiro(o.get("value")) for o in lista if isinstance(o, dict) and o.get("op") == "set"
                and isinstance(o.get("target"), str)} if isinstance(lista, list) else {}

    @property
    def pv_maximo(self) -> int:
        return self.ajustes.get("hp.max", inteiro((self.combate.get("hitPoints") or {}).get("maximum")))

    @classmethod
    def de_bytes(cls, bruto: bytes) -> "Ficha":
        if len(bruto) > MAX_BYTES:
            raise ErroDeFicha("Arquivo grande demais para ser uma ficha.")
        try:
            dados = json.loads(bruto.decode("utf-8-sig"))
        except (UnicodeDecodeError, ValueError, RecursionError):
            raise ErroDeFicha("O arquivo não é um JSON válido.") from None
        return cls(dados)

    # --- identidade
    @property
    def classes(self) -> list[dict]:
        return [k for k in self.c["details"].get("classes") or [] if isinstance(k, dict)]

    @property
    def nivel(self) -> int:
        soma = sum(inteiro(k.get("level")) for k in self.classes)
        return max(1, soma or inteiro(self.c["details"].get("level"), 1))

    def tem_traco(self, nome: str, *grupos: str) -> bool:
        tracos = self.c.get("traits") or {}
        return any(isinstance(t, dict) and t.get("name") == nome
                   for g in (grupos or tracos.keys()) for t in tracos.get(g) or [])

    def tem_estilo(self, nome: str) -> bool:
        """Estilo de Luta (Fighting Style) escolhido na ficha."""
        return any(isinstance(t, dict) and (t.get("name") == nome or
                   nome in json.dumps(t.get("choicesMade"), ensure_ascii=False))
                   for t in (self.c.get("traits") or {}).get("class") or [])

    # --- bônus
    @property
    def proficiencia(self) -> int:
        return 2 + (self.nivel - 1) // 4 + inteiro(self.combate.get("proficiencyBonusAdjustment"))

    def mod(self, atributo: str) -> int:
        return (inteiro(self.c["attributes"][atributo]["score"], 10) - 10) // 2

    @property
    def _meia_proficiencia(self) -> int:
        return self.proficiencia // 2 if self.tem_traco("Jack of All Trades", "class") else 0

    def teste_atributo(self, atributo: str) -> int:
        return self.mod(atributo) + self._meia_proficiencia

    def pericia(self, chave: str) -> int:
        p = self.c["skills"].get(chave) or {}
        if p.get("expertise"):
            extra = 2 * self.proficiencia
        elif p.get("proficiency"):
            extra = self.proficiencia
        else:
            extra = self._meia_proficiencia
        return self.mod(PERICIAS[chave][1]) + extra + inteiro(p.get("bonus"))

    def salvaguarda(self, atributo: str) -> int:
        prof = self.c["attributes"][atributo].get("savingThrowProficiency")
        return self.mod(atributo) + (self.proficiencia if prof else 0)

    @property
    def iniciativa(self) -> int:
        bonus = inteiro(self.combate.get("initiative"))
        if self.tem_traco("Alert", "feats") and not bonus:
            bonus = 5
        return self.teste_atributo("dexterity") + bonus

    @property
    def sortudo(self) -> bool:
        return self.tem_traco("Lucky", "species")  # Pequenino; o talento Lucky é outra regra

    @property
    def exaustao(self) -> int:
        return inteiro(self.combate.get("exhaustion"))

    @property
    def desvantagem_furtividade(self) -> bool:
        return any(a.get("equipped") and a.get("stealthDisadvantage") for a in self.armaduras)

    # --- combate
    @property
    def armaduras(self) -> list[dict]:
        return [a for a in self.combate.get("armor") or [] if isinstance(a, dict)]

    @property
    def armas(self) -> list[dict]:
        return [a for a in self.combate.get("weapons") or [] if isinstance(a, dict) and a.get("name")]

    def arma(self, nome: str) -> dict | None:
        return next((a for a in self.armas if normalizar(a["name"]) == normalizar(nome)), None)

    def ataque(self, arma: dict, duas_maos: bool = False) -> tuple[int, str]:
        """Devolve (bônus de ataque, expressão de dano)."""
        forca, destreza = self.mod("strength"), self.mod("dexterity")
        if arma.get("isRanged"):
            mod = destreza
        elif arma.get("isFinesse"):
            mod = max(forca, destreza)
        else:
            mod = forca
        magico = inteiro(arma.get("magicBonus"))
        acerto = mod + magico + inteiro(arma.get("attackBonus"))
        if arma.get("isProficient"):
            acerto += self.proficiencia
        if arma.get("isRanged") and self.tem_estilo("Archery"):
            acerto += 2
        dado = str(arma.get("damage") or "1")
        if duas_maos and "versatile" in str(arma.get("properties")).lower():
            dado = {"1d6": "1d8", "1d8": "1d10", "1d10": "1d12"}.get(dado, dado)
        return acerto, f"{dado}{mod + magico:+d}" if mod + magico else dado

    @property
    def conjuracao(self) -> tuple[int, int] | None:
        """(bônus de ataque mágico, CD) ou None."""
        atributo = (self.c.get("magic") or {}).get("spellcastingAbility")
        if atributo not in ATRIBUTOS:
            return None
        bonus = self.mod(atributo) + self.proficiencia
        return bonus, 8 + bonus

    # --- equipamento
    @property
    def itens(self) -> list[dict]:
        return [i for i in self.c["equipment"].get("items") or [] if isinstance(i, dict) and i.get("name")]

    @property
    def moedas(self) -> dict[str, int]:
        m = self.c["equipment"].get("currency") or {}
        nomes = (("platinum", "pl"), ("gold", "po"), ("electrum", "pe"), ("silver", "pp"), ("copper", "pc"))
        return {curto: inteiro(m.get(k)) for k, curto in nomes if inteiro(m.get(k))}

    @property
    def peso(self) -> float:
        # no Ice5e, "weight" é por unidade
        return sum(numero(i.get("weight")) * numero(i.get("quantity", 1)) for i in self.itens)


class Arquivo:
    """Guarda as fichas em disco e quem joga com quem."""

    def __init__(self, pasta_fichas: Path, arquivo_vinculos: Path):
        self.pasta, self.arq = Path(pasta_fichas), Path(arquivo_vinculos)
        self.pasta.mkdir(parents=True, exist_ok=True)
        self.fichas: dict[str, Ficha] = {}
        self.problemas: list[str] = []
        for p in sorted(self.pasta.glob("*.json")):
            try:
                f = Ficha.de_bytes(p.read_bytes())
                chave = normalizar(f.nome)
                if chave not in self.fichas or f.exportada >= self.fichas[chave].exportada:
                    self.fichas[chave] = f
            except ErroDeFicha as e:
                self.problemas.append(f"{p.name}: {e}")
        # {id do usuário no Discord: chave da ficha}
        self.vinculos: dict[str, str] = json.loads(self.arq.read_text("utf-8")) if self.arq.exists() else {}

    @staticmethod
    def _gravar(destino: Path, dados) -> None:
        temp = destino.with_suffix(".tmp")
        temp.write_text(json.dumps(dados, ensure_ascii=False, indent=1), "utf-8")
        os.replace(temp, destino)

    def guardar_versao(self, ficha: Ficha) -> None:
        """Toda versão fica em fichas/versoes/<personagem>/, para dar para voltar ou comparar."""
        pasta = self.pasta / "versoes" / normalizar(ficha.nome).replace(" ", "_")
        pasta.mkdir(parents=True, exist_ok=True)
        self._gravar(pasta / f"{re.sub(r'[^0-9]', '', ficha.exportada)[:14] or 'sem_data'}.json", ficha.dados)

    def salvar(self, ficha: Ficha) -> bool:
        """Grava a ficha; True se já existia uma com esse nome."""
        chave = normalizar(ficha.nome)
        existia = chave in self.fichas
        self.guardar_versao(ficha)
        self._gravar(self.pasta / f"{chave.replace(' ', '_')}.json", ficha.dados)
        self.fichas[chave] = ficha
        return existia

    def buscar(self, nome: str) -> Ficha | None:
        return self.fichas.get(normalizar(nome))

    def do_jogador(self, usuario_id: int) -> Ficha | None:
        return self.fichas.get(self.vinculos.get(str(usuario_id), ""))

    def vincular(self, usuario_id: int, nome: str) -> Ficha:
        chave = normalizar(nome)
        if chave not in self.fichas:
            raise ErroDeFicha("Não tenho ficha com esse nome.")
        self.vinculos = {u: k for u, k in self.vinculos.items() if k != chave}
        self.vinculos[str(usuario_id)] = chave
        self._gravar(self.arq, self.vinculos)
        return self.fichas[chave]
