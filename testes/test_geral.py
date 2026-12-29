"""Visão geral do painel: o grupo inteiro lado a lado e o que falta resolver em cada ficha."""
import bot
from icebot.fichas import PERICIAS
from test_bot import mesa  # noqa: F401 (mesa é fixture)
from test_painel import cli, ok  # noqa: F401 (cli é fixture)


def geral(cli, chave="ana"):  # noqa: F811
    return next(p for p in ok(cli("/api/geral"))["personagens"] if p["chave"] == chave)


def test_numeros_do_grupo(cli):  # noqa: F811
    f, p = bot.achar("ana"), geral(cli)
    assert p["nome"] == f.nome and p["iniciativa"] == f.iniciativa and p["nivel"] == f.nivel
    assert p["passivas"] == {k: 10 + f.pericia(k) for k in ("perception", "insight", "investigation")}
    assert p["pericias"] == {k: f.pericia(k) for k in PERICIAS} and len(p["salvas"]) == 6
    assert p["cd"] == (f.conjuracao[1] if f.conjuracao else None) and p["escuro"] is False


def test_talento_observador_soma_5(cli):  # noqa: F811
    antes = geral(cli)["passivas"]
    bot.achar("ana").c.setdefault("traits", {}).setdefault("feats", []).append({"name": "Observant"})
    assert geral(cli)["passivas"] == {k: v + (5 if k != "insight" else 0) for k, v in antes.items()}


def test_visao_no_escuro_e_deslocamento(cli):  # noqa: F811
    f = bot.achar("ana")
    f.c.setdefault("traits", {})["species"] = [{"name": "Superior Darkvision"}]
    f.combate["speed"] = {"walk": 30, "fly": 0, "climb": 20}
    p = geral(cli)
    assert p["escuro"] is True and p["desloca"] == {"walk": 30, "climb": 20}
    f.combate["speed"] = "30"
    assert geral(cli)["desloca"] == {}


def test_o_que_falta_vem_da_conferencia(cli):  # noqa: F811
    from icebot.analise import analisar
    f = bot.achar("ana")
    f.c["equipment"]["currency"] = {"gold": -3}
    corrigir, confirmar = analisar(f)
    p = geral(cli)
    assert p["corrigir"] == corrigir and p["confirmar"] == confirmar and any("negativas" in t for t in corrigir)

