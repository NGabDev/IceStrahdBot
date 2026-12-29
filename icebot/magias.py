"""Lê a página de uma magia: o teste de resistência e os dados que ela rola. Tudo sai do texto da base de regras."""
import re

from . import luta

_ATRIBUTO = "Força|Destreza|Constituição|Inteligência|Sabedoria|Carisma"
_SALVA = re.compile(rf"[Tt]este de resistência(?::\*\*| de) \**({_ATRIBUTO})")
_DADO = re.compile(r"(\d+)d(\d+)(?: ?\+ ?(?:(\d+)(?!d|\d)|((?:o )?seu modificador[^*.,;]*?conjuração)))?")
_NUMEROS = {"dois": 2, "três": 3, "quatro": 4}
_OUTROS_NOMES = {"cortante": "corte", "perfurante": "perfuração", "contundente": "concussão", "trovejante": "trovão", "venenoso": "veneno"}
_TIPO = re.compile(rf"^\W*(?:de )?(?:dano )?(?:de )?({'|'.join((*luta.TIPOS, *_OUTROS_NOMES))})\b")


def _do_truque(linha: str, nivel: int, lados: str) -> int | None:
    """Quantos dados o truque rola neste nível. None: a frase não diz de um jeito que dê para ler."""
    passos = {int(n): int(q) for q, d, n in re.findall(r"(\d+)d(\d+) no (\d+)º", linha) if d == lados}
    return max((q for n, q in passos.items() if n <= nivel), default=None)


def _mais(dados: str, quantos: int = 0, fixo: int = 0, teto: int = 0) -> str:
    n, lados, soma = re.fullmatch(r"(\d+)d(\d+)([+-]\d+)?", dados).groups()
    n, soma = int(n) + quantos, int(soma or 0) + fixo
    return f"{min(n, teto) if teto else n}d{lados}" + (f"{soma:+d}" if soma else "")


def _crescer(frase: str, rolagens: list[dict]) -> tuple[dict | None, str]:
    """(como cresce, o que falta) da frase "Em níveis superiores". Só o que ela diz com todas as letras: na dúvida, falta "dados".

    falta "outro": a frase muda alvos ou duração, e não os dados.
    """
    frase = frase.replace("*", "")
    desde, antes_do_teto, teto = re.search(r"acima do (\d)º", frase), frase.split("até o máximo")[0], re.search(r"até o máximo de (\d+)d", frase)
    dados = [(int(q), lados) for q, lados in re.findall(r"(?:\+ ?|\bem )(\d+)d(\d+)", antes_do_teto)]
    sobe = {"desde": int(desde[1]) if desde else 0, "cada": 2 if "a cada dois níveis" in frase else 1, "dados": [0] * len(rolagens),
            "fixo": 0, "vezes": 0, "teto": int(teto[1]) if teto else 0}
    if m := re.search(r"\+(\d+) (?:dardo|raio)", frase):
        sobe["vezes"] = int(m[1])
    elif m := re.search(r"\+(\d+) PV temporários", frase):
        sobe["fixo"] = int(m[1])
    elif not dados:
        return None, "outro"
    if not desde or "à sua escolha" in frase:
        return None, "dados"
    for lados in {d for _, d in dados}:
        mesmos = [i for i, r in enumerate(rolagens) if re.search(rf"d{lados}\b", r["dados"])]
        quais = [i for i in mesmos if rolagens[i]["para"] != "outro"] or mesmos
        somas = [q for q, d in dados if d == lados]
        if len(somas) == 1 and re.search(r"os dois (?:danos|tipos)", frase):
            somas *= 2
        if len(somas) != len(quais):
            return None, "dados"
        for i, q in zip(quais, somas):
            sobe["dados"][i] = q
    return sobe, ""


def sobre(texto: str, dados: str, usados: str) -> str:
    """A frase da base que diz para que serve este dado. usados: os do espaço gasto, que tomam o lugar dos da frase."""
    dado, usado = dados.split("+")[0].split("-")[0], usados.split("+")[0].split("-")[0]
    frase = next((f for f in re.split(r"(?<=[.;])\s|\n", texto) if re.search(rf"(?<!\d){dado}(?!\d)", f)), "").strip(" -")
    frase = re.sub(rf"^Role \**{dado}\**: ", "", frase).replace(dado, usado)
    return frase[:1].upper() + frase[1:400]


def no_espaco(lida: dict, espaco: int) -> dict:
    """As rolagens e quantos dardos ou raios saem com um espaço desse nível. Abaixo do nível da magia, é como no dela."""
    sobe, vezes = lida["sobe"], lida["vezes"]
    if not sobe or not (passos := max(0, espaco - sobe["desde"]) // sobe["cada"]):
        return {"rolagens": lida["rolagens"], "vezes": vezes}
    return {"rolagens": [r | {"dados": _mais(r["dados"], q * passos, sobe["fixo"] * passos, sobe["teto"])} for r, q in zip(lida["rolagens"], sobe["dados"])],
            "vezes": vezes + sobe["vezes"] * passos}


def ler(texto: str, nivel: int, mod: int | None) -> dict:
    """{salva, metade, rolagens: [{dados, para: dano|cura|temporarios|outro, tipo}], vezes, cada, sobe, falta}. O que não dá para calcular fica de fora: o texto está na tela."""
    corpo = texto.split("\n__")[0].partition("\n")[2]  # sem o cabeçalho e sem Erros comuns e Exemplo
    cresce = next((li for li in corpo.split("\n") if "Aumento do truque" in li), "")
    frase = next((li for li in corpo.split("\n") if re.match(r"^\W*Em níveis superiores", li)), "")
    corpo = "\n".join(li for li in corpo.split("\n") if not re.match(r"^\W*(?:Em níveis superiores|Aumento do truque)", li))
    salva = next((m[1] for m in _SALVA.finditer(corpo) if "vantagem" not in corpo[max(0, m.start() - 25):m.start()]), "")
    rolagens = []
    for linha in corpo.split("\n"):
        for m in _DADO.finditer(linha):
            quantos, depois = int(m[1]), linha[m.end():]
            if m[4] and mod is None or re.match(r"\W*×", depois):
                continue
            if cresce and nivel >= 5 and not (quantos := _do_truque(cresce, nivel, m[2])):
                continue
            soma = int(m[3]) if m[3] else mod if m[4] else 0
            tipo = _TIPO.match(depois)
            para = "temporarios" if re.match(r"\W*PV temporários", depois) else "cura" if "recuper" in linha[:m.start()] and re.match(r"\W*(?:em |de )?PV", depois) else "dano" if tipo else "outro"
            r = {"dados": f"{quantos}d{m[2]}" + (f"{soma:+d}" if soma else ""), "para": para, "tipo": _OUTROS_NOMES.get(tipo[1], tipo[1]) if tipo else ""}
            if r not in rolagens:
                rolagens.append(r)
    rolagens = rolagens[:4]
    sobe, falta = _crescer(frase, rolagens) if frase and rolagens else (None, "")
    vezes, cada = 1, ""  # dardos, raios ou feixes: cada um rola o seu dano
    if m := re.search(r"\+\d+ (dardo|raio)", frase):
        cada, n = m[1], re.search(rf"(\d+|{'|'.join(_NUMEROS)}) {m[1]}s", corpo.replace("*", ""))
        vezes = _NUMEROS.get(n[1]) or int(n[1]) if n else 1
    elif m := re.search(r"Mais feixes:\W*(.+)", corpo):
        cada, vezes = "feixe", max((int(q) for q, n in re.findall(r"(\d) no (\d+)º", m[1]) if int(n) <= nivel), default=1)
    return {"salva": salva, "metade": bool(re.search(r"[Ss]ucesso: metade|metade no sucesso|metade d(?:esse|o) dano", corpo)), "rolagens": rolagens,
            "vezes": vezes, "cada": cada, "sobe": sobe, "falta": falta}
