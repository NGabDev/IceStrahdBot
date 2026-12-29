"""/ficha link, /mestre link e /ficha atualizar pelo link. Tudo com ficha inventada, sem internet."""
import asyncio
import copy
import re
import subprocess
import sys
from pathlib import Path

import pytest

import bot
from icebot.fichas import Arquivo, ErroDeFicha, Ficha
from icebot.link import ErroDeLink
from test_bot import dados_ficha, interacao, mesa  # noqa: F401 (mesa é fixture)

BOM = "https://sheet.ice5e.com/AbCdEfGh12345678.json"


def nova(nome="Ana", quando="2099-01-01T00:00:00.000Z", ouro=None, **mais):
    d = copy.deepcopy(dados_ficha(nome)) | {"exportedAt": quando, "calculated": {}} | mais
    if ouro is not None:
        d["character"]["equipment"]["currency"] = {"gold": ouro}
    return Ficha(d)


@pytest.fixture
def site(monkeypatch):
    """site['resposta'] é a ficha que o link devolve, ou o erro que ele dá."""
    s = {"resposta": nova(), "pedidos": []}

    async def baixar(url):
        s["pedidos"].append(url)
        if isinstance(s["resposta"], Exception):
            raise s["resposta"]
        return s["resposta"]
    monkeypatch.setattr(bot.link, "baixar", baixar)
    return s


def rodar(comando, it, *a):
    asyncio.run(comando.callback(it, *a))
    c = it.followup.send.call_args
    return (c.args[0] if c.args else c.kwargs.get("content") or ""), c.kwargs


def tudo_que_foi_dito(it):
    return str(it.response.send_message.call_args_list) + str(it.followup.send.call_args_list) + str(bot.historico.ler())


def test_ficha_link_guarda_troca_e_ninguem_mais_ve(mesa, site):
    it = interacao()
    site["resposta"] = nova(ouro=11)
    texto, k = rodar(bot.ficha_link, it, f" <{BOM}> ")
    it.response.defer.assert_awaited_once_with(ephemeral=True)
    assert k["ephemeral"] and "**Atualizar**" in texto
    assert bot.links.de("ana") == BOM and mesa.fichas["ana"].moedas["po"] == 11
    assert "AbCdEfGh" not in tudo_que_foi_dito(it)


def test_link_da_ficha_de_outra_pessoa_e_recusado(mesa, site):
    site["resposta"] = nova("Bia")
    antes = mesa.fichas["bia"]
    with pytest.raises(ErroDeFicha, match="Ana"):
        rodar(bot.ficha_link, interacao(), BOM)
    assert bot.links.de("ana") is None and bot.links.de("bia") is None and mesa.fichas["bia"] is antes


def test_sem_personagem_ou_com_endereco_errado_nem_consulta_o_site(mesa, site):
    with pytest.raises(ErroDeFicha):
        rodar(bot.ficha_link, interacao(usuario=99), BOM)
    with pytest.raises(ErroDeFicha):
        rodar(bot.ficha_link, interacao(), "https://golpe.com/a.json")
    assert site["pedidos"] == []


def test_link_que_nao_responde_nao_apaga_o_que_ja_funcionava(mesa, site):
    rodar(bot.ficha_link, interacao(), BOM)
    site["resposta"] = ErroDeLink("fora")
    with pytest.raises(ErroDeLink):
        rodar(bot.ficha_link, interacao(), BOM.replace("AbCd", "ZzZz"))
    assert bot.links.de("ana") == BOM


def test_atualizar_troca_na_hora_e_diz_o_que_mudou(mesa, site):
    site["resposta"] = nova(ouro=10)
    rodar(bot.ficha_link, interacao(), BOM)
    site["resposta"] = nova(ouro=11, quando="2099-01-02T00:00:00.000Z")
    it = interacao()
    texto, k = rodar(bot.ficha_atualizar, it)
    assert k["ephemeral"] and "10" in texto and "11 po" in texto and k["embed"]
    assert mesa.fichas["ana"].moedas["po"] == 11
    assert Arquivo(mesa.pasta, mesa.arq).do_jogador(1).moedas["po"] == 11  # vale depois de reiniciar
    assert "AbCdEfGh" not in tudo_que_foi_dito(it)


def test_atualizar_sem_mudanca_avisa(mesa, site):
    rodar(bot.ficha_link, interacao(), BOM)
    texto, _ = rodar(bot.ficha_atualizar, interacao())
    assert "Nada mudou" in texto


def test_link_falhou_mantem_a_ficha_e_o_mestre_ve_no_historico(mesa, site):
    rodar(bot.ficha_link, interacao(), BOM)
    antes = mesa.fichas["ana"]
    site["resposta"] = ErroDeLink("O Ice5e não respondeu.")
    texto, k = rodar(bot.ficha_atualizar, interacao())
    assert "não respondeu" in texto and k["ephemeral"] and mesa.fichas["ana"] is antes
    assert "Link não funcionou: Ana" in [e["titulo"] for e in bot.historico.ler()]


def test_formato_novo_do_ice5e_e_recusado(mesa, site):
    rodar(bot.ficha_link, interacao(), BOM)
    antes = mesa.fichas["ana"]
    ruim = nova()
    ruim.c["skills"] = {k: 3 for k in ruim.c["skills"]}  # número no lugar do quadro da perícia
    site["resposta"] = ruim
    with pytest.raises(ErroDeFicha):
        rodar(bot.ficha_atualizar, interacao())
    assert mesa.fichas["ana"] is antes


def test_personagem_renomeado_no_ice5e_nao_cria_ficha_nova(mesa, site):
    rodar(bot.ficha_link, interacao(), BOM)
    site["resposta"] = nova("Ana Maria")
    with pytest.raises(ErroDeFicha, match="Ana Maria"):
        rodar(bot.ficha_atualizar, interacao())
    assert set(mesa.fichas) == {"ana", "bia"}


def test_resposta_atrasada_nao_passa_por_cima_da_mais_nova(mesa, site):
    rodar(bot.ficha_link, interacao(), BOM)
    site["resposta"] = nova(ouro=1, quando="2098-01-01T00:00:00.000Z")
    texto, _ = rodar(bot.ficha_atualizar, interacao())
    assert mesa.fichas["ana"].moedas.get("po") != 1 and "mais nova" in texto and "Moedas" not in texto


def test_resposta_sem_data_e_recusada(mesa, site):
    rodar(bot.ficha_link, interacao(), BOM)
    antes, site["resposta"] = mesa.fichas["ana"], nova(ouro=1, quando=None)
    with pytest.raises(ErroDeFicha):
        rodar(bot.ficha_atualizar, interacao())
    assert mesa.fichas["ana"] is antes


@pytest.mark.parametrize("campo, valor", [("combat.weapons", 5), ("traits", [None]), ("skills.stealth", "x"), ("equipment.items", True),
                                          ("details.species", {}), ("details.classes", 3.5), ("equipment.currency", "x")])
def test_ficha_que_quebraria_o_bot_e_recusada_e_a_antiga_fica(mesa, site, campo, valor):
    rodar(bot.ficha_link, interacao(), BOM)
    antes, ruim = mesa.fichas["ana"], nova()
    *meio, fim = campo.split(".")
    alvo = ruim.c
    for k in meio:
        alvo = alvo[k]
    alvo[fim] = valor
    site["resposta"] = ruim
    with pytest.raises(ErroDeFicha):
        rodar(bot.ficha_atualizar, interacao())
    assert mesa.fichas["ana"] is antes


def test_toda_versao_diferente_fica_guardada(mesa, site):
    for dia, ouro in ((1, 1), (2, 2), (3, 2)):  # a terceira é igual à segunda
        site["resposta"] = nova(ouro=ouro, quando=f"2099-01-0{dia}T00:00:00.000Z")
        rodar(bot.ficha_link, interacao(), BOM)
    assert [p.name[:8] for p in sorted((mesa.pasta / "versoes" / "ana").glob("2099*"))] == ["20990101", "20990102"]


def test_sem_link_ensina_a_cadastrar_so_para_quem_pediu(mesa, site):
    it = interacao()
    asyncio.run(bot.ficha_atualizar.callback(it))
    c = it.response.send_message.call_args
    assert "**Link do Ice5e**" in c.args[0] and "Ferramentas" in c.args[0] and c.kwargs["ephemeral"] and site["pedidos"] == []


def test_caminho_antigo_foi_embora(mesa):
    """O link de dados substituiu a vigia de Downloads e a lista de pedidos."""
    comandos = {c.name for c in bot.grupo_mestre.commands}
    assert "pedidos" not in comandos and {"link", "enviar"} <= comandos
    assert not any(hasattr(bot, n) for n in ("vigia", "pedidos", "receber_fichas", "LINKS"))


def test_mestre_cadastra_o_link_de_um_jogador(mesa, site):
    site["resposta"] = nova("Bia", ouro=3)
    texto, k = rodar(bot.mestre_link, interacao(mestre=True), "Bia", BOM)
    assert k["ephemeral"] and "Bia" in texto and bot.links.de("bia") == BOM and mesa.fichas["bia"].moedas["po"] == 3
    it = interacao(mestre=True)
    asyncio.run(bot.mestre_fichas.callback(it))
    linhas = it.response.send_message.call_args.kwargs["embed"].description.splitlines()
    assert ["🔗" in x for x in linhas] == ["Bia" in x for x in linhas] and "AbCdEfGh" not in str(linhas)


def test_jogadores_ao_mesmo_tempo(mesa, site):
    mesa.vincular(2, "Bia")
    bot.links.guardar("ana", BOM)
    bot.links.guardar("bia", BOM.replace("AbCd", "BiaB"))

    async def baixar(url):
        await asyncio.sleep(0.01)
        return nova("Bia", ouro=2) if "BiaB" in url else nova("Ana", ouro=1)
    bot.link.baixar = baixar

    async def todos():
        await asyncio.gather(*(bot.ficha_atualizar.callback(interacao(usuario=u)) for u in (1, 2, 1, 2)))
    asyncio.run(todos())
    assert (mesa.fichas["ana"].moedas["po"], mesa.fichas["bia"].moedas["po"]) == (1, 2)


def test_testes_longos_nunca_usam_os_links_de_verdade():
    """Eles usam as fichas reais: com um link cadastrado, consultariam o Ice5e e gravariam na ficha de alguém."""
    extras = Path(__file__).parent / "extras"
    soltos = [p.name for p in extras.glob("*.py") if p.name != "isolar.py" and re.search(r"^\s*import .*\bbot\b", p.read_text("utf-8"), re.M)
              and "import isolar" not in p.read_text("utf-8")]
    assert soltos == []
    fora = subprocess.run([sys.executable, "-c", "import sys; sys.path[:0]=['.','testes/extras']; import isolar, bot, asyncio\n"
                           "assert not bot.links._links\ntry: asyncio.run(bot.link.baixar('x'))\nexcept AssertionError: print('ok')"],
                          cwd=bot.RAIZ, capture_output=True, text=True)
    assert fora.stdout.strip() == "ok", fora.stderr[-500:]


def test_buscar_uma_ficha_igual_nao_devolve_os_espacos_gastos(mesa, site):
    """O gasto vale para uma versão da ficha. Baixar de novo o mesmo conteúdo só muda a data, e devolvia tudo."""
    bot.links.guardar("ana", BOM)
    antes = mesa.fichas["ana"]
    bot.combate.mudar_espaco("ana", antes.versao, 1, 0, "teste")
    site["resposta"] = Ficha(copy.deepcopy(antes.dados) | {"exportedAt": "2099-05-05T00:00:00.000Z"})
    texto, _ = rodar(bot.ficha_atualizar, interacao())
    depois = mesa.fichas["ana"]
    assert "Nada mudou" in texto and depois.exportada.startswith("2099-05") and bot.combate.gastos["ana"]["versao"] == depois.versao
