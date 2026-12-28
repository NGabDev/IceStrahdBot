"""O que a avaliação de usabilidade de 28/12 achou: cada teste é um problema que não pode voltar."""
import pytest

import bot
from test_bot import mesa  # noqa: F401 (mesa é fixture)
from test_painel import cli, ok, texto  # noqa: F401 (cli é fixture)
from test_vez import luta  # noqa: F401 (luta é fixture)


# --- 6, 13, 15: o resultado se explica
def test_resultado_do_ataque_nao_parece_veredito(luta):  # noqa: F811
    r = texto(ok(luta(("monstro_atacar", {"qual": "Vulto", "golpe": 0, "vantagem": 1}))))
    assert "Ataque: " in r and "Acerto: " not in r and "com vantagem [" in r
    r = texto(ok(luta(("ataque", {"personagem": "Ana", "arma": "Rapier", "vantagem": -1}))))
    assert "Ataque: " in r and "com desvantagem [" in r


def test_dano_de_dois_tipos_traz_o_total(luta, monkeypatch):  # noqa: F811
    monkeypatch.setattr("random.randint", lambda a, b: max(a, b - 1))
    ok(luta(("monstro_editar", {"qual": "Capanga", "texto": "- **Garra:** +4 para acertar. Acerto: 1d6+2 de corte mais 1d4 de fogo."})))
    assert "7 de corte + 3 de fogo = 10" in texto(ok(luta(("monstro_atacar", {"qual": "Capanga", "golpe": 0}))))


# --- 10, 17: limite dito, nunca silencioso
@pytest.mark.parametrize("quais, dito", [("99 lobos", "20"), ("N" * 80 + " +2", "60"), ("Fulano Inexistente", "bônus de iniciativa")])
def test_limite_e_avisado(cli, quais, dito):  # noqa: F811
    [(status, corpo)] = cli(("monstro_adicionar", {"quais": quais}))
    assert status == 400 and dito in corpo["erro"] and not bot.combate.monstros
