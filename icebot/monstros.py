"""Monstros do SRD 5.1 e os que a mesa guardou. Fica fora da busca de regras de propósito: só o Mestre consulta."""
import difflib
import json
import re
from pathlib import Path

from icebot.fichas import Arquivo, ErroDeFicha, normalizar


class Monstros:
    def __init__(self, caminho: Path, da_mesa: Path | None = None):
        self._srd: list[dict] = json.loads(caminho.read_text("utf-8"))
        self._da_mesa, self.meus, self.grupos, self._estragado = None, {}, [], False
        self._montar([], {})
        self.usar(da_mesa)

    def usar(self, da_mesa: Path | None) -> None:
        """Junta os monstros que a mesa guardou: {"monstros": [...], "apelidos": {"Nome": ["outro nome"]}}. Nome igual ao do SRD: vale o da mesa."""
        self.arq = da_mesa
        texto = da_mesa.read_text("utf-8") if da_mesa and da_mesa.exists() else None
        if texto == self._da_mesa:
            return
        self._da_mesa, self.meus, self.grupos, self._estragado = texto, {}, [], False
        try:
            dados = json.loads(texto or "{}")
            meus, apelidos = dados.get("monstros", []), dados.get("apelidos", {})
            for m in meus:
                if not all(isinstance(m[k], str) for k in ("nome", "en", "nd", "tipo", "texto")) or not re.search(r"DES \d+ \([+-]\d+\)", m["texto"]):
                    raise ValueError("ficha incompleta")
            self._montar(meus, {normalizar(nome): list(outros) for nome, outros in apelidos.items()})
            self.meus = {normalizar(m["nome"]): m for m in meus}
            self.grupos = [g for g in dados.get("grupos", []) if isinstance(g, dict) and isinstance(g.get("nome"), str) and isinstance(g.get("quais"), str)]
        except (ValueError, KeyError, TypeError, AttributeError) as erro:
            print("monstros da mesa ignorados:", type(erro).__name__, flush=True)
            self._estragado = True
            self._montar([], {})

    def _montar(self, meus: list[dict], apelidos: dict[str, list[str]]) -> None:
        trocados = {normalizar(m["nome"]) for m in meus}
        self.todos = [m for m in self._srd if normalizar(m["nome"]) not in trocados] + meus
        self._chaves = [tuple(map(normalizar, (m["nome"], m["en"], *m.get("apelidos", ()), *apelidos.get(normalizar(m["nome"]), ())))) for m in self.todos]
        # "vampiro" quer dizer o Vampiro, não a Cria de Vampiro; das formas dele, primeiro a que luta
        self._bases = [tuple(normalizar(m[k].split(",")[0]) if "," in m[k] else "" for k in ("nome", "en")) for m in self.todos]
        self._principal = [m["nome"].endswith(("forma de vampiro", "forma híbrida")) for m in self.todos]
        self._tipos = [normalizar(m["tipo"]) for m in self.todos]

    # --- o que o Mestre muda pelo painel
    def achar(self, nome: str) -> dict:
        m = next((m for m in self.todos if normalizar(m["nome"]) == normalizar(nome)), None)
        if not m:
            raise ErroDeFicha("Esse monstro não está mais na lista.")
        return m

    def do_livro(self, nome: str) -> bool:
        return any(normalizar(m["nome"]) == normalizar(nome) for m in self._srd)

    def apelidos_de(self, m: dict) -> list[str]:
        extras = json.loads(self._da_mesa or "{}").get("apelidos", {}) if not self._estragado else {}
        return [*m.get("apelidos", ()), *next((v for k, v in extras.items() if normalizar(k) == normalizar(m["nome"])), ())]

    def _gravar(self, monstros: list[dict] | None = None, grupos: list[dict] | None = None) -> None:
        if self._estragado:  # gravar por cima apagaria o que ainda dá para salvar
            raise ErroDeFicha("O arquivo dos monstros da mesa está estragado, e eu não gravo por cima dele. Peça ajuda antes de continuar.")
        dados = json.loads(self._da_mesa or "{}")
        dados |= {"monstros": list(self.meus.values()) if monstros is None else monstros, "grupos": self.grupos if grupos is None else grupos}
        Arquivo._gravar(self.arq, dados)
        self.usar(self.arq)

    def guardar(self, antes: str, nome: str, texto: str, apelidos: list[str]) -> dict:
        """Cria ou troca um monstro da mesa. Mudar um do livro guarda uma cópia, que passa a valer no lugar dele."""
        nome, texto = " ".join(nome.split()), texto.replace("\r\n", "\n").strip()
        velho = self.achar(antes) if antes else {}
        mesmo = bool(velho) and normalizar(velho["nome"]) == normalizar(nome)
        if not normalizar(nome) or not mesmo and re.search(r"[,=*]|^\d|[+-]\s*\d+$", nome):
            raise ErroDeFicha("O nome não pode ficar vazio, começar com número, terminar com bônus nem ter vírgula, * ou =.")
        if not mesmo and any(normalizar(m["nome"]) == normalizar(nome) for m in self.todos):
            raise ErroDeFicha(f"Já existe um monstro chamado **{nome}**.")
        novo = {"en": nome, "fonte": "Criado no painel"} | velho | {"nome": nome, "texto": texto, "apelidos": apelidos} | conferir(texto)
        meus = {k: m for k, m in self.meus.items() if k != normalizar(antes)} | {normalizar(nome): novo}
        self._gravar(monstros=list(meus.values()))
        return novo

    def apagar(self, nome: str) -> None:
        if normalizar(nome) not in self.meus:
            raise ErroDeFicha("Só dá para apagar os monstros que a mesa guardou.")
        self._gravar(monstros=[m for k, m in self.meus.items() if k != normalizar(nome)])

    def guardar_grupo(self, nome: str, quais: str) -> None:
        self._gravar(grupos=[g for g in self.grupos if normalizar(g["nome"]) != normalizar(nome)] + [{"nome": nome, "quais": quais}])

    def apagar_grupo(self, nome: str) -> None:
        self._gravar(grupos=[g for g in self.grupos if normalizar(g["nome"]) != normalizar(nome)])

    def buscar(self, texto: str, limite: int = 5) -> list[dict]:
        """Por nome (português, inglês ou apelido), com erro de digitação, e por 'nd 1/4' e tipo."""
        texto = texto.strip()
        nd = re.search(r"\bnd\s*(\d+(?:/\d+)?)", texto, re.I)
        alvo = normalizar(texto.replace(nd[0], " ") if nd else texto)
        notas = []
        for i, (m, chaves) in enumerate(zip(self.todos, self._chaves)):
            if nd and m["nd"] != nd[1]:
                continue
            nota = max(self._nota(alvo, c) for c in chaves)
            if alvo and alvo in self._bases[i]:
                nota = 0.96 if self._principal[i] else 0.95
            if self._tipos[i] == alvo:
                nota = max(nota, 0.7)
            if not alvo or nota >= 0.7:
                notas.append((-nota, len(chaves[0]), i))
        if not notas and len(alvo) > 3:  # só procura erro de digitação quando nada bateu: é a parte lenta
            for i, chaves in enumerate(self._chaves):
                if not nd or self.todos[i]["nd"] == nd[1]:
                    nota = max(difflib.SequenceMatcher(None, alvo, c).ratio() for c in chaves)
                    if nota >= 0.8:
                        notas.append((-nota, len(chaves[0]), i))
        return [self.todos[i] for *_, i in sorted(notas)[:limite]]

    @staticmethod
    def _nota(alvo: str, chave: str) -> float:
        if alvo == chave:
            return 1
        if f" {chave}".find(f" {alvo}") >= 0:
            return 0.9
        if set(alvo.split()) <= set(chave.split()):
            return 0.85
        return 0


def conferir(texto: str) -> dict[str, str]:
    """O que o resto do sistema lê do texto. Faltou algo, diz qual linha escrever."""
    primeira = re.match(r"\*[^*·]+ · ([^*·]+?)(?: · [^*]*)?\*", texto)
    nd = re.search(r"\*\*ND:\*\* *(\d+(?:/\d+)?)", texto)
    for certo, falta in ((primeira, "Primeira linha: tamanho e tipo, como `*Médio · fera · sem tendência*`."),
                         (re.search(r"\*\*CA:\*\* *\d+", texto), "Falta a CA, como `**CA:** 13`."),
                         (re.search(r"\*\*PV:\*\* *\d+", texto), "Faltam os PV, como `**PV:** 11 (2d8+2)`."),
                         (re.search(r"DES \d+ \([+-]\d+\)", texto), "Falta a Destreza, que dá a iniciativa, como `DES 15 (+2)`."),
                         (nd, "Falta o ND, como `**ND:** 1/4 (50 XP)`.")):
        if not certo:
            raise ErroDeFicha(falta + " Nada foi gravado.")
    return {"tipo": primeira[1].split("(")[0].strip(), "nd": nd[1]}


def partes(texto: str, limite: int = 3900) -> list[str]:
    """Divide em pedaços que cabem no Discord, sem cortar uma linha ao meio (só se ela sozinha passar do limite)."""
    saida = [""]
    for linha in texto.split("\n"):
        while len(linha) > limite:
            corte = linha.rfind(" ", 0, limite)
            saida.append(linha[:corte])
            linha = linha[corte + 1:]
        if len(saida[-1]) + len(linha) + 1 > limite:
            saida.append("")
        saida[-1] += linha + "\n"
    return [s.strip("\n") for s in saida if s.strip()]
