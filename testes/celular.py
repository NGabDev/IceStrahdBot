"""Um celular de mentira: abre a /ficha ou o /combate, enxerga os botões e toca neles, pelo mesmo caminho do Vercel."""
import json
from itertools import count

from test_nuvem import JOGADORA, MESA, comando, pedido

V2, SO_EU = 32768, 64
MENSAGEM = {"id": "9", "channel_id": "5", "author": {"id": "8", "username": "b", "discriminator": "0", "avatar": None}, "content": "",
            "timestamp": "2026-12-28T00:00:00+00:00", "edited_timestamp": None, "tts": False, "mention_everyone": False, "mentions": [],
            "mention_roles": [], "attachments": [], "embeds": [], "pinned": False, "type": 0, "flags": V2 | SO_EU}

NUMEROS = count(1000)


def tudo(pecas):
    for p in pecas:
        yield p
        yield from tudo(p.get("components", []))
        if p.get("accessory"):
            yield p["accessory"]


def conferir_limites(pecas):
    """O que o Discord recusaria. Uma tela recusada é um botão que não responde."""
    lista = list(tudo(pecas))
    assert len(lista) <= 40, f"{len(lista)} componentes"
    assert sum(len(p["content"]) for p in lista if p["type"] == 10) <= 4000
    assert all(p["content"].strip() for p in lista if p["type"] == 10)
    nomes = [p["custom_id"] for p in lista if "custom_id" in p]
    assert len(nomes) == len(set(nomes)), "dois botões com o mesmo nome"
    assert all(0 < len(n) <= 100 for n in nomes), max(nomes, key=len)
    for p in lista:
        if p["type"] == 1:
            assert 1 <= len(p["components"]) <= 5
        if p["type"] == 2:
            assert 0 < len(p["label"]) <= 18 and any(c.isalpha() for c in p["label"]), p["label"]  # cabe no celular, e nunca é só um desenho
        if p["type"] == 3:
            assert 1 <= len(p["options"]) <= 25 and len(p.get("placeholder") or "") <= 150
            valores = [o["value"] for o in p["options"]]
            assert len(valores) == len(set(valores)), valores
            assert all(0 < len(o["label"]) <= 100 and 0 < len(o["value"]) <= 100 and len(o.get("description") or "") <= 100 for o in p["options"])
            assert 0 <= p["min_values"] <= p["max_values"] <= len(p["options"])


class Celular:
    def __init__(self, mesa, quem=JOGADORA, servidor=MESA):
        self.mesa, self.quem, self.servidor, self.pecas, self.janela, self.publicos, self.particulares = mesa, quem, servidor, [], None, [], []

        self.mensagem = MENSAGEM | {"id": str(next(NUMEROS))}

    def _mandar(self, tipo, dados, **extra):
        antes = len(self.mesa.enviados)
        r = self.mesa.atender(pedido(tipo, dados, self.quem, self.servidor, **extra))
        self.janela = None
        chegaram = [(c, p) for c, p in self.mesa.enviados[antes:] if p]
        if r:
            chegaram.append(("/callback", r))
        for caminho, p in chegaram:
            corpo = p.get("data") or {} if "/callback" in caminho else p
            if p.get("type") == 9 and "/callback" in caminho:
                self.janela = p["data"]
            elif corpo.get("components") and corpo.get("flags", 0 if corpo.get("embeds") else V2) & V2:
                conferir_limites(corpo["components"])
                assert corpo["allowed_mentions"] == {"parse": []} and not corpo.get("content") and not corpo.get("embeds")
                self.pecas = corpo["components"]
            elif corpo.get("embeds") or corpo.get("content"):
                (self.particulares if corpo.get("flags", 0) & SO_EU else self.publicos).append(corpo)
        return r

    def abrir(self, qual="ficha"):
        self.mensagem = MENSAGEM | {"id": str(next(NUMEROS))}  # cada /ficha é uma mensagem nova
        self._mandar(2, comando(qual))
        return self

    @property
    def texto(self):
        return "\n".join(p["content"] for p in tudo(self.pecas) if p["type"] == 10)

    @property
    def botoes(self):
        return {p["label"]: p for p in tudo(self.pecas) if p["type"] == 2}

    @property
    def menus(self):
        return [p for p in tudo(self.pecas) if p["type"] == 3]

    def botao(self, texto):
        achados = [p for nome, p in self.botoes.items() if texto in nome]
        assert achados, f"não há botão {texto!r}: {list(self.botoes)}"
        return achados[0]

    def tocar(self, texto):
        p = self.botao(texto)
        assert not p.get("disabled"), f"{texto} está apagado"
        return self.clicar(p["custom_id"])

    def atacar(self, arma):
        """O botão ao lado da linha da arma."""
        p = next(p for p in tudo(self.pecas) if p["type"] == 9 and arma in p["components"][0]["content"])
        return self.clicar(p["accessory"]["custom_id"])

    def clicar(self, nome, valores=None):
        dados = {"custom_id": nome, "component_type": 2 if valores is None else 3} | ({} if valores is None else {"values": valores})
        self._mandar(3, dados, message=self.mensagem)
        return self

    def escolher(self, *opcoes):
        """Escolhe pelo texto da opção, em qualquer menu da tela."""
        for m in self.menus:
            valores = [o["value"] for q in opcoes for o in m["options"] if q in o["label"]][:len(opcoes)]
            if len(valores) == len(opcoes):
                return self.clicar(m["custom_id"], valores)
        raise AssertionError(f"não há opção {opcoes}: {[[o['label'] for o in m['options']] for m in self.menus]}")

    def escrever(self, **campos):
        assert self.janela, "nenhuma janela aberta"
        self._mandar(5, {"custom_id": self.janela["custom_id"], "components": [
            {"type": 1, "components": [{"type": 4, "custom_id": k, "value": v}]} for k, v in campos.items()]}, message=self.mensagem)
        return self

    def dito(self):
        return json.dumps([self.pecas, self.publicos, self.particulares], ensure_ascii=False)
