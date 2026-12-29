"""Concentração (PDF 204): uma magia por vez, um teste por fonte de dano, e acaba com 0 PV ou incapacitado."""
import pytest

import bot
from icebot.combate import Combate
from test_avaliacao import dano, jogador
from test_bot import mesa  # noqa: F401 (mesa é fixture)
from test_magias import maga  # noqa: F401 (maga é fixture)
from test_painel import cli, ok, texto  # noqa: F401 (cli é fixture)
from test_vez import luta  # noqa: F401 (luta é fixture)

DESFAZER = ("combate_desfazer", {})


@pytest.fixture
def sabia(maga):  # noqa: F811
    f = bot.achar("ana")
    f.c["magic"]["spells"] += [{"name": n, "level": 1, "prepared": True, "concentration": True} for n in ("Bless", "Entangle")]
    return maga


def conjura(cli, magia, **k):  # noqa: F811
    return ok(cli(("magia", {"personagem": "Ana", "magia": magia} | k)))


def marca(cli):  # noqa: F811
    return jogador(cli)["concentra"]


def responde(cli, como, **k):  # noqa: F811
    return cli(("concentracao", {"personagem": "Ana", "como": como} | k))


def d20(monkeypatch, valor):
    monkeypatch.setattr("icebot.dados.random.randint", lambda a, b: min(valor, b))


def test_magia_de_concentracao_marca_e_a_comum_nao(sabia):
    assert marca(sabia) is None
    conjura(sabia, "Sleep")
    assert marca(sabia) is None
    assert "Concentração" in texto(conjura(sabia, "Bless", espaco=1))
    assert marca(sabia) == {"magia": "Bênção", "cds": []}
    conjura(sabia, "Sleep")  # magia sem concentração não atrapalha
    assert marca(sabia)["magia"] == "Bênção"
    assert Combate(bot.combate.arq).feridos == bot.combate.feridos  # sobrevive a desligar


def test_outra_magia_de_concentracao_troca_a_marca_e_avisa(sabia):
    conjura(sabia, "Bless")
    ok(sabia(("jogador_dano", dano("4"))))
    dito = texto(conjura(sabia, "Entangle"))
    assert "Bênção" in dito and "acabou" in dito
    assert marca(sabia)["cds"] == [] and marca(sabia)["magia"] != "Bênção"


def test_a_mesma_magia_de_novo_nao_apaga_o_teste_que_falta(sabia):
    conjura(sabia, "Bless")
    ok(sabia(("jogador_dano", dano("4"))))
    conjura(sabia, "Bless")  # segundo dado da mesma conjuração
    assert marca(sabia) == {"magia": "Bênção", "cds": [10]}


@pytest.mark.parametrize("quanto, cd", [("1", 10), ("21", 10), ("22", 11), ("30", 15), ("33", 16)])
def test_dano_pede_o_teste_com_a_cd_certa(sabia, quanto, cd):
    conjura(sabia, "Bless")
    dito = texto(ok(sabia(("jogador_dano", dano(quanto)))))
    assert f"CD {cd}" in dito and "Constituição" in dito and "Bênção" in dito
    assert marca(sabia) == {"magia": "Bênção", "cds": [cd]}


def test_cada_fonte_de_dano_e_um_teste_e_dois_tipos_no_mesmo_golpe_sao_um_so(sabia):
    conjura(sabia, "Bless")
    ok(sabia(("jogador_dano", {"personagem": "Ana", "partes": [{"quanto": "12", "tipo": "fogo"}, {"quanto": "12", "tipo": "corte"}]})))
    ok(sabia(("jogador_dano", dano("2"))))
    assert marca(sabia)["cds"] == [12, 10]
    ok(responde(sabia, "manteve"))
    assert marca(sabia)["cds"] == [10]
    ok(responde(sabia, "perdeu"))  # a magia acabou: o outro teste não existe mais
    assert marca(sabia) is None


def test_dano_zero_nao_pede_teste(sabia):
    conjura(sabia, "Bless")
    ok(sabia(("jogador_dano", dano("0"))))
    assert marca(sabia)["cds"] == []


def test_sem_concentracao_o_dano_nao_fala_dela(sabia):
    assert "oncentra" not in texto(ok(sabia(("jogador_dano", dano("5")))))


def test_com_zero_pv_acaba(sabia):
    conjura(sabia, "Bless")
    assert "acabou" in texto(ok(sabia(("jogador_dano", dano("99")))))
    assert marca(sabia) is None
    ok(sabia(DESFAZER))
    assert marca(sabia) == {"magia": "Bênção", "cds": []}
    ok(sabia(("jogador_editar", {"personagem": "Ana", "pv": 0})))  # escrito na mão também
    assert marca(sabia) is None


@pytest.mark.parametrize("condicao, acaba", [("incapacitated", True), ("paralyzed", True), ("petrified", True), ("stunned", True), ("unconscious", True),
                                             ("poisoned", False), ("restrained", False), ("prone", False)])
def test_ficar_incapacitado_acaba(sabia, condicao, acaba):
    conjura(sabia, "Bless")
    dito = texto(ok(sabia(("jogador_condicao", {"personagem": "Ana", "condicao": condicao, "nivel": 1}))))
    assert (marca(sabia) is None) == acaba == ("Bênção" in dito)


def test_dano_em_area_tambem_pede_e_guarda_a_marca(sabia):
    conjura(sabia, "Bless")
    area = lambda n, passou, **k: ("dano_area", {"alvos": [{"quem": "j:ana", "n": 0, "passou": passou}], "partes": [{"quanto": n, "tipo": "fogo"}] if n else [], "origem": "magia", "metade": True} | k)  # noqa: E731
    dito = texto(ok(sabia(area(24, False))))
    assert "CD 12" in dito and marca(sabia)["cds"] == [12]
    ok(sabia(area(6, True)))
    assert marca(sabia)["cds"] == [12, 10]
    ok(sabia(DESFAZER))
    assert marca(sabia)["cds"] == [12]
    assert "acabou" in texto(ok(sabia(area(0, False, condicao="stunned"))))
    assert marca(sabia) is None


@pytest.mark.parametrize("dado, fica", [(20, True), (1, False)])
def test_rolar_resolve_sozinho_e_a_mesa_ve_o_teste(sabia, monkeypatch, dado, fica):
    conjura(sabia, "Bless")
    ok(sabia(("jogador_dano", dano("30"))))
    d20(monkeypatch, dado)
    dito = texto(ok(responde(sabia, "rolar")))
    assert "Salvaguarda de Constituição" in dito and "CD 15" in dito and ("continua" in dito) == fica
    assert marca(sabia) == ({"magia": "Bênção", "cds": []} if fica else None)


def test_empatar_com_a_cd_mantem(sabia, monkeypatch):
    conjura(sabia, "Bless")
    ok(sabia(("jogador_dano", dano("5"))))
    d20(monkeypatch, 10 - bot.achar("ana").salvaguarda("constitution"))
    ok(responde(sabia, "rolar"))
    assert marca(sabia) == {"magia": "Bênção", "cds": []}


def test_extra_da_bencao_e_vantagem_entram_na_conta(sabia, monkeypatch):
    conjura(sabia, "Bless")
    ok(sabia(("jogador_dano", dano("5"))))
    d20(monkeypatch, 1)
    assert "extra" in texto(ok(responde(sabia, "rolar", extra="30", vantagem=1)))
    assert marca(sabia) == {"magia": "Bênção", "cds": []}


def test_acabar_quando_quiser_e_desfazer(sabia):
    conjura(sabia, "Bless")
    ok(responde(sabia, "perdeu"))
    assert marca(sabia) is None
    ok(sabia(DESFAZER))
    assert marca(sabia)["magia"] == "Bênção"


@pytest.mark.parametrize("como", ["rolar", "manteve", "perdeu"])
def test_sem_nada_para_resolver_recusa_sem_rolar(sabia, como):
    (codigo, r), = responde(sabia, como)
    assert codigo == 400 and "oncentra" in str(r)
    if como != "perdeu":
        conjura(sabia, "Bless")
        (codigo, r), = responde(sabia, como)
        assert codigo == 400 and "Salvaguarda" not in str(r)
        assert marca(sabia) == {"magia": "Bênção", "cds": []}


def test_descanso_longo_termina(sabia):
    conjura(sabia, "Bless")
    ok(sabia(("combate_encerrar", {})))
    assert marca(sabia)["magia"] == "Bênção"  # caçada que dura uma hora não some com a luta
    ok(sabia(("descanso_longo", {"quais": ["ana"]})))
    assert marca(sabia) is None


def test_quem_esta_fora_da_luta_aberta_conjura_sem_erro(sabia):
    ok(sabia(("combate_jogadores", {"quais": []})))
    conjura(sabia, "Bless")
    assert marca(sabia) is None


@pytest.mark.parametrize("ruim", [5, {}, {"magia": 1, "cds": []}, {"magia": "x" * 200, "cds": []}, {"magia": "Bênção", "cds": ["10"]}, {"magia": "Bênção", "cds": [True]}, {"magia": "Bênção"}])
def test_marca_estragada_no_arquivo_some_sem_levar_o_resto(sabia, ruim):
    import json
    conjura(sabia, "Bless")
    d = json.loads(bot.combate.arq.read_text("utf-8"))
    d["feridos"]["ana"] |= {"concentra": ruim, "pv": 7}
    bot.combate.arq.write_text(json.dumps(d), "utf-8")
    novo = Combate(bot.combate.arq).feridos["ana"]
    assert "concentra" not in novo and novo["pv"] == 7


def test_a_mesa_so_ve_o_teste_com_o_resultado_ja_guardado(sabia):
    """Se a gravação falha depois de falar, a mesa viu uma rolagem que não valeu."""
    conjura(sabia, "Bless")
    ok(sabia(("jogador_dano", dano("5"))))
    faltava = []

    async def send(*_, **__):
        c = bot.combate.concentra_de("ana", bot.achar("ana").versao)
        faltava.append(len(c["cds"]) if c else 0)
    sabia.discord.canal.send = send
    ok(sabia(("concentracao", {"personagem": "Ana", "como": "rolar"}, {"canal": "77"})))
    assert faltava == [0]


@pytest.mark.parametrize("erro", [{"dano_extra": "xx"}, {"acerto_extra": "zz"}, {"arma": "Nada"}])
def test_ataque_recusado_nao_troca_a_concentracao(sabia, erro):
    bot.achar("ana").c["magic"]["spells"].append({"name": "Witch Bolt", "level": 1, "prepared": True, "concentration": True})
    conjura(sabia, "Bless")
    antes = [str(bot.combate.feridos), str(bot.combate.gastos), str(bot.combate.desfazer)]
    [(status, _)] = sabia(("ataque", {"personagem": "Ana", "arma": "Ataque mágico", "magia": "Witch Bolt", "espaco": 1} | erro))
    assert status == 400 and [str(bot.combate.feridos), str(bot.combate.gastos), str(bot.combate.desfazer)] == antes
