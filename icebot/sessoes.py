"""O caderno do Mestre: anotações por sessão, itens entregues e lembretes. Só o painel lê; nenhum comando do Discord chega aqui."""
import json
from pathlib import Path

from icebot.fichas import Arquivo, ErroDeFicha

CAMPOS = {"sessoes": {"nome": "", "dia": "", "notas": ""}, "itens": {"o_que": "", "com": "", "sessao": 0}, "lembretes": {"o_que": "", "feito": 0}}
MAX_NOTAS, MAX_LINHAS = 50_000, 1000


class Sessoes:
    def __init__(self, arq: Path):
        self.arq, self.dados, self.proximo, self._estragado = Path(arq), {k: [] for k in CAMPOS}, 1, False
        if not self.arq.exists():
            return
        try:
            lido = json.loads(self.arq.read_text("utf-8"))
            for lista, campos in CAMPOS.items():
                for x in lido.get(lista, []):
                    if type(x["id"]) is not int or any(type(x.get(c, padrao)) is not type(padrao) for c, padrao in campos.items()):
                        raise ValueError("linha errada")
                self.dados[lista] = [{"id": x["id"]} | {c: x.get(c, padrao) for c, padrao in campos.items()} for x in lido.get(lista, [])]
            self.proximo = max([int(lido.get("proximo", 1)), *(x["id"] + 1 for l in self.dados.values() for x in l)])
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as erro:
            print("caderno das sessões ignorado:", type(erro).__name__, flush=True)
            self.dados, self._estragado = {k: [] for k in CAMPOS}, True

    def tudo(self) -> dict:
        return self.dados

    def _gravar(self, dados: dict, proximo: int) -> None:
        if self._estragado:  # gravar por cima apagaria o que ainda dá para salvar
            raise ErroDeFicha("O arquivo das sessões está estragado, e eu não gravo por cima dele. Peça ajuda antes de continuar.")
        Arquivo._gravar(self.arq, dados | {"proximo": proximo})
        self.dados, self.proximo = dados, proximo

    def _onde(self, lista: str, numero: int) -> int:
        onde = next((i for i, x in enumerate(self.dados[lista]) if x["id"] == numero), None)
        if onde is None:
            raise ErroDeFicha("Isso não está mais no caderno. Pode ter sido apagado em outra tela.")
        return onde

    def guardar(self, lista: str, numero: int, mudancas: dict) -> None:
        """Número 0 cria; outro número muda só os campos que vieram."""
        principal = next(iter(CAMPOS[lista]))
        if mudancas.get("sessao"):
            self._onde("sessoes", mudancas["sessao"])
        if principal in mudancas or not numero:
            mudancas = mudancas | {principal: " ".join(mudancas.get(principal, "").split())}
            if not mudancas[principal]:
                raise ErroDeFicha("Escreva alguma coisa antes de guardar.")
        linhas = list(self.dados[lista])
        if numero:
            onde = self._onde(lista, numero)
            linhas[onde] = linhas[onde] | mudancas
        elif len(linhas) >= MAX_LINHAS:
            raise ErroDeFicha(f"O caderno guarda até {MAX_LINHAS} de cada. Apague o que não usa mais.")
        else:
            linhas.append({"id": self.proximo} | CAMPOS[lista] | mudancas)
        self._gravar(self.dados | {lista: linhas}, self.proximo + (not numero))

    def apagar(self, lista: str, numero: int) -> None:
        onde = self._onde(lista, numero)
        dados = self.dados | {lista: self.dados[lista][:onde] + self.dados[lista][onde + 1:]}
        if lista == "sessoes":  # o item continua com quem ficou
            dados["itens"] = [i | {"sessao": 0} if i["sessao"] == numero else i for i in dados["itens"]]
        self._gravar(dados, self.proximo)
