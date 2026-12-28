"""Rolagem de dados. Não sabe nada de Discord nem de fichas."""
import random
import re
from dataclasses import dataclass

MAX_DADOS = 100
MAX_LADOS = 1000
_TERMO = re.compile(r"([+-]?)(?:(\d*)d(\d+)(?:k(h|l)?(\d+))?|(\d+))")


class ErroDeDado(ValueError):
    """Expressão que o bot não entende; a mensagem vai para o usuário."""


@dataclass
class Rolagem:
    total: int
    detalhe: str


def rolar(expressao: str, critico: bool = False, rng=random) -> Rolagem:
    """Rola "2d6+3", "1d20-1", "4d6k3" (fica com os 3 maiores) ou "2d20kl1" (o menor).

    critico=True dobra a quantidade de dados, mas não os bônus fixos.
    """
    texto = expressao.lower().replace(" ", "")
    if not texto or len(texto) > 100:
        raise ErroDeDado("Escreva algo como `2d6+3`.")
    pos = total = quantidade = 0
    partes = []
    while pos < len(texto):
        m = _TERMO.match(texto, pos)
        if not m or (pos > 0 and not m[1]):
            raise ErroDeDado(f"Não entendi `{expressao[:50]}`. Use algo como `2d6+3`.")
        pos = m.end()
        sinal = -1 if m[1] == "-" else 1
        if m[6]:
            valor, texto_parte = int(m[6]), m[6]
        else:
            n, lados = int(m[2] or 1), int(m[3])
            if critico:
                n *= 2
            quantidade += n
            if n < 1 or quantidade > MAX_DADOS or not 2 <= lados <= MAX_LADOS:
                raise ErroDeDado(f"O limite é de {MAX_DADOS} dados, de 2 a {MAX_LADOS} lados.")
            dados = [rng.randint(1, lados) for _ in range(n)]
            ficam = dados
            if m[5]:
                manter = int(m[5])
                if not 1 <= manter <= n:
                    raise ErroDeDado("A quantidade de dados mantidos precisa caber na rolagem.")
                ficam = sorted(dados, reverse=m[4] != "l")[:manter]
            valor = sum(ficam)
            texto_parte = f"{n}d{lados} [{', '.join(map(str, dados))}]"
            if m[5]:
                texto_parte += f" → {', '.join(map(str, ficam))}"
        total += sinal * valor
        partes.append(("− " if sinal < 0 else "+ " if partes else "") + texto_parte)
    return Rolagem(total, " ".join(partes))


@dataclass
class D20:
    natural: int
    total: int
    detalhe: str

    @property
    def critico(self) -> bool:
        return self.natural == 20

    @property
    def falha_critica(self) -> bool:
        return self.natural == 1


def rolar_d20(bonus: int, vantagem: int = 0, sortudo: bool = False, rng=random) -> D20:
    """vantagem: 1 vantagem, -1 desvantagem, 0 normal. sortudo: traço Lucky do Pequenino."""
    dados = [rng.randint(1, 20) for _ in range(2 if vantagem else 1)]
    nota = ""
    if sortudo and 1 in dados:  # o traço rola de novo um único dado
        i = dados.index(1)
        dados[i] = rng.randint(1, 20)
        nota = f" (Sortudo: 1 → {dados[i]})"
    natural = min(dados) if vantagem < 0 else max(dados)
    sinal = "−" if bonus < 0 else "+"
    return D20(natural, natural + bonus, f"d20{' com vantagem' if vantagem > 0 else ' com desvantagem' if vantagem < 0 else ''} [{', '.join(map(str, dados))}]{nota} {sinal} {abs(bonus)}")
