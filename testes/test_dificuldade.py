"""O aviso de combate perigoso. Os exemplos são os das Regras Básicas de 2014 (Building Combat Encounters, páginas 165 e 166 da versão 1.0)."""
import pytest

import bot
from icebot.dificuldade import LIMIARES, avaliar, multiplicador, xp_de
from test_bot import mesa  # noqa: F401 (mesa é fixture)
from test_painel import cli, ok  # noqa: F401 (cli é fixture)


def test_tabela_cobre_os_vinte_niveis_e_sempre_sobe():
    assert sorted(LIMIARES) == list(range(1, 21))
    assert all(a < b < c < d for a, b, c, d in LIMIARES.values())
    assert all(x < y for n in range(1, 20) for x, y in zip(LIMIARES[n], LIMIARES[n + 1]))


def test_exemplo_do_livro():
    """Três de 3º nível e um de 2º, contra um bugbear (200 XP) e três hobgoblins (100 cada): 1.000 XP, difícil."""
    r = avaliar([3, 3, 3, 2], [("Bugbear", 1, 200), ("3 hobgoblins", 3, 100)])
    assert r["nivel"] == "difícil" and r["vale"] == 1000 and r["limiares"] == [275, 550, 825, 1400]


@pytest.mark.parametrize("monstros, cinco, sete, dois", [
    (1, 1, 0.5, 1.5), (2, 1.5, 1, 2), (3, 2, 1.5, 2.5), (6, 2, 1.5, 2.5), (7, 2.5, 2, 3), (10, 2.5, 2, 3), (11, 3, 2.5, 4), (14, 3, 2.5, 4), (15, 4, 3, 5), (40, 4, 3, 5)])
def test_multiplicador_pelo_numero_de_monstros_e_de_personagens(monstros, cinco, sete, dois):
    assert [multiplicador(monstros, n) for n in (3, 5, 6, 7, 2, 1)] == [cinco, cinco, sete, sete, dois, dois]


@pytest.mark.parametrize("xp, nivel", [(24, "mais leve que fácil"), (25, "fácil"), (49, "fácil"), (50, "médio"), (75, "difícil"), (99, "difícil"), (100, "mortal"), (5000, "mortal")])
def test_no_limiar_exato_ja_vale(xp, nivel):
    assert avaliar([1] * 4, [("x", 1, xp * 4)])["nivel"] == nivel


def test_sem_xp_nao_e_zero():
    r = avaliar([1] * 7, [("Capanga", 1, None)])
    assert r["nivel"] == "sem conta" and r["faltam"] == ["Capanga"]
    r = avaliar([1] * 7, [("Capanga", 1, None), ("2 ogros", 2, 450)])  # 900 XP, × 1, contra 700
    assert r["nivel"] == "pelo menos mortal" and r["faltam"] == ["Capanga"]
    assert avaliar([1] * 7, [("Sapo", 1, 0)])["nivel"] == "mais leve que fácil"  # 0 XP escrito é um número


def test_sem_ninguem_de_um_dos_lados_nao_ha_aviso():
    assert avaliar([], [("Lobo", 1, 50)]) is None and avaliar([1], []) is None and avaliar([1], [("Lobo", 0, 50)]) is None


def test_xp_sai_do_texto_da_ficha():
    assert xp_de("**ND:** 1/4 (50 XP) · **Proficiência:** +2") == 50 and xp_de("**ND:** 10 (5.900 XP)") == 5900
    assert xp_de("**ND:** 0 (0 XP)") == 0 and xp_de("**ND:** 1/4") is None and xp_de("") is None and xp_de("Vale 300 XP") is None
    assert all(xp_de(m["texto"]) is not None for m in bot.monstros.todos)


# --- na Mesa
def perigo(cli):  # noqa: F811
    return ok(cli("/api/estado"))["combate"]["perigo"]


@pytest.fixture
def luta(cli):  # noqa: F811
    cli.mesa.vincular(2, "Bia")
    ok(cli(("combate_montar", {}), ("combate_jogadores", {"quais": ["ana", "bia"]})))
    return cli


def test_a_mesa_faz_a_conta_do_grupo_escolhido(luta):
    assert perigo(luta) is None
    ok(luta(("monstro_adicionar", {"quais": "3 lobos, Vulto = ogro"})))
    r, niveis = perigo(luta), [bot.achar(n).nivel for n in ("Ana", "Bia")]
    assert r["vale"] == (3 * 50 + 450) * 2.5 and r["limiares"] == [sum(LIMIARES[n][i] for n in niveis) for i in range(4)]
    conta = "\n".join(r["conta"])
    assert "3 lobos" in conta and "Vulto" in conta and "600 XP" in conta and "× 2,5" in conta and "1.500 XP" in conta
    ok(luta(("combate_jogadores", {"quais": ["ana"]})))
    assert perigo(luta)["limiares"] == list(LIMIARES[niveis[0]])


def test_quem_caiu_nao_conta_e_so_com_bonus_fica_sem_conta(luta):
    ok(luta(("monstro_adicionar", {"quais": "3 lobos"}), ("monstro_editar", {"qual": "3 lobos", "pv": [11, 0, 0]})))
    assert perigo(luta)["vale"] == 50 * 1.5
    ok(luta(("monstro_adicionar", {"quais": "Capanga +2"})))
    assert perigo(luta)["faltam"] == ["Capanga"]
