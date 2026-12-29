"""Gravar na nuvem: uma ida ao banco por toque, tudo ou nada, sem travar quem está na mesma cópia do bot."""
import json
import threading
import time

import pytest

import bot
from celular import Celular
from icebot import nuvem
from icebot.fichas import normalizar
from test_nuvem import JOGADORA, MESTRE, OUTRO, mesa, passos, pedido, usar  # noqa: F401 (mesa é fixture)
from test_telas import maga, trocar


@pytest.fixture
def idas(mesa, monkeypatch):  # noqa: F811
    """Anota cada ida ao banco; idas.atraso faz a gravação demorar, e idas.erro faz ela falhar."""
    ler, gravar = mesa.banco.mudancas, mesa.banco.gravar

    class Idas(list):
        atraso, erro = 0, None
    lista = Idas()

    def lendo(*a):
        lista.append("ler")
        return ler(*a)

    def gravando(arquivos, linhas=()):
        lista.append(("gravar", [a[0] for a in arquivos], len(linhas)))
        time.sleep(lista.atraso)
        if lista.erro:
            raise lista.erro
        return gravar(arquivos, linhas)
    monkeypatch.setattr(mesa.banco, "mudancas", lendo)
    monkeypatch.setattr(mesa.banco, "gravar", gravando)
    return lista


@pytest.fixture
def cel(mesa):  # noqa: F811
    trocar(mesa, maga)
    return Celular(mesa).abrir()


def restam(mesa):  # noqa: F811
    return json.loads(mesa.banco.arquivos.get("dados/combate.json", (0, "{}"))[1]).get("gastos", {})


def missil(cel):
    return cel.tocar("Magias").escolher(bot.nome_da_magia("Magic Missile"))


def test_magia_com_espaco_e_uma_ida_so_para_gravar(cel, mesa, idas):  # noqa: F811
    missil(cel)
    idas.clear()
    cel.tocar("1º")
    assert idas == ["ler", ("gravar", ["dados/combate.json"], 1)]  # o espaço e a linha do histórico, juntos
    assert mesa.banco.linhas[-1]["tipo"] == "rolagem"


def test_so_olhar_nao_grava_nada(cel, mesa, idas):  # noqa: F811
    cel.tocar("Atacar").tocar("Voltar")
    assert set(idas) == {"ler"}


@pytest.mark.parametrize("erro", [OSError("caiu"), RuntimeError("banco"), TimeoutError()])
def test_falha_ao_gravar_nao_deixa_gasto_que_nao_houve(cel, mesa, idas, erro):  # noqa: F811
    missil(cel)
    linhas = len(mesa.banco.linhas)
    idas.erro = erro
    cel.tocar("1º")
    assert "Não consegui gravar" in cel.texto and not cel.publicos and not cel.particulares and not restam(mesa)
    assert "2 de 2" in "".join(cel.botoes) and bot.painel_web.espacos_de(bot, bot.arquivo.do_jogador(JOGADORA))[1] == (2, 2)
    idas.erro = None
    cel.tocar("1º")  # tocar de novo vale, e gasta um só
    assert len(cel.publicos) == 1 and restam(mesa)[normalizar(mesa.f.nome)]["restam"] == {"1": 1} and len(mesa.banco.linhas) == linhas + 1


def test_historico_que_nao_grava_nao_estraga_a_rolagem(cel, mesa, idas):  # noqa: F811
    idas.erro = OSError("caiu")
    cel.tocar("Atacar").atacar("Rapieira")
    assert len(cel.publicos) == 1 and "⚠️ Não" not in cel.texto


def test_falha_ao_gravar_pelo_painel_do_mestre(mesa, idas):  # noqa: F811
    usar(mesa, "combate", MESTRE)
    antes = list(bot.combate.jogadores)
    idas.erro = OSError("caiu")
    codigo, r = mesa.painel("comando", {}, json.dumps({"comando": "combate_jogadores", "campos": {"quais": []}}).encode())
    assert codigo == 400 and "Não consegui gravar" in r["erro"] and bot.combate.jogadores == antes != []


def test_gravacao_lenta_tambem_avisa_o_discord(cel, mesa, idas, monkeypatch):  # noqa: F811
    missil(cel)
    idas.atraso = 0.4
    monkeypatch.setattr(nuvem, "PACIENCIA", 0.1)
    mesa.enviados.clear()
    cel.tocar("1º")
    assert passos(mesa)[0] == "callback" and mesa.enviados[0][1] == {"type": 6}
    assert len(cel.publicos) == 1 and "resta 1 de 2" in cel.texto


def test_historico_lento_nao_segura_a_resposta(cel, mesa, idas, monkeypatch):  # noqa: F811
    """Em segredo só há uma resposta, a que volta no próprio pedido: ela não pode esperar o histórico passar dos 3 segundos."""
    idas.atraso = 0.4
    monkeypatch.setattr(nuvem, "PACIENCIA", 0.1)
    mesa.enviados.clear()
    cel.clicar("f:sal:n1....:dexterity")
    assert mesa.enviados[0][1]["type"] == 7 and "Destreza" in cel.texto and not cel.publicos


def test_quem_grava_devagar_nao_trava_os_outros(cel, mesa, idas):  # noqa: F811
    outro = Celular(mesa, OUTRO).abrir()
    missil(cel)
    idas.atraso = 1
    fio = threading.Thread(target=cel.tocar, args=("1º",))
    fio.start()
    time.sleep(0.2)
    inicio = time.perf_counter()
    assert mesa.atender(pedido(3, {"custom_id": outro.botao("Atacar")["custom_id"], "component_type": 2}, OUTRO, message=outro.mensagem))
    assert time.perf_counter() - inicio < 0.6
    fio.join()
    assert restam(mesa)


def test_quem_olha_no_meio_nao_ve_o_que_ainda_nao_gravou(cel, mesa, idas):  # noqa: F811
    missil(cel)
    idas.atraso, idas.erro = 0.4, OSError("caiu")
    fio = threading.Thread(target=cel.tocar, args=("1º",))
    fio.start()
    time.sleep(0.2)
    assert bot.painel_web.espacos_de(bot, bot.arquivo.do_jogador(JOGADORA))[1] == (2, 2)
    fio.join()


def test_duas_pessoas_na_mesma_copia_gravam_juntas_e_ninguem_perde(cel, mesa, idas):  # noqa: F811
    trocar(mesa, maga, "fichas/b.json")
    outro = Celular(mesa, OUTRO).abrir()
    missil(cel), missil(outro)
    nomes = [c.botao("1º")["custom_id"] for c in (cel, outro)]
    idas.atraso = 0.2
    fios = [threading.Thread(target=mesa.atender, args=(pedido(3, {"custom_id": n, "component_type": 2}, q, message=c.mensagem),))
            for n, q, c in zip(nomes, (JOGADORA, OUTRO), (cel, outro))]
    [f.start() for f in fios], [f.join() for f in fios]
    assert {k: v["restam"] for k, v in restam(mesa).items()} == {normalizar(f.nome): {"1": 1} for f in (mesa.f, mesa.g)}


def test_outra_copia_mudou_no_meio_do_pedido(mesa):  # noqa: F811
    """Um pedido que espera a rede entre duas mudanças não grava por cima do que chegou nesse meio tempo."""
    async def demorado():
        lote = nuvem.Lote(mesa._usar_esta).usar()
        bot.combate.gravar()
        versao, texto = mesa.banco.arquivos.get("dados/combate.json", (0, "{}"))
        mesa.banco.arquivos["dados/combate.json"] = (versao + 1, texto)
        await mesa.sincronizar()
        with pytest.raises(nuvem.Conflito):
            bot.combate.gravar()
        lote.descartar()
    usar(mesa, "ajuda")
    mesa._rodar(demorado())


def test_no_pc_o_disco_cheio_tambem_volta_atras(tmp_path, monkeypatch):
    from icebot.combate import Combate
    from icebot.fichas import Arquivo
    c = Combate(tmp_path / "c.json")
    c.mudar_espaco("a", "v", 1, 1, "x")

    def cheio(*_):
        raise OSError("disco cheio")
    monkeypatch.setattr(Arquivo, "_gravar", staticmethod(cheio))
    with pytest.raises(OSError):
        c.mudar_espaco("a", "v", 1, 0, "x")
    assert c.gastos["a"]["restam"] == {"1": 1} and len(c.desfazer) == 1




def test_recuperar_todos_grava_uma_vez_e_desfaz_num_passo(cel, mesa, idas):  # noqa: F811
    def niveis(c):
        maga(c)
        c["magic"]["spellSlots"] = {f"level{i}": {"max": 2, "remaining": 0} for i in range(1, 6)}
    trocar(mesa, niveis, quando="2026-12-22T10:00:00Z")
    cel.abrir().tocar("Magias").tocar("Recuperar")
    idas.clear()
    cel.tocar("Todos")
    assert [i for i in idas if i != "ler"] == [("gravar", ["dados/combate.json"], 0)]
    chave = normalizar(mesa.f.nome)
    assert restam(mesa)[chave]["restam"] == {str(n): 2 for n in range(1, 6)} and len(bot.combate.desfazer) == 1
    bot.combate.voltar_atras()
    assert chave not in bot.combate.gastos and "●●" not in cel.abrir().tocar("Magias").texto
