"""Histórico, pedidos e a entrada das fichas exportadas do Ice5e. Tudo com ficha inventada."""
import asyncio
import copy
import json
import sys
from pathlib import Path

import pytest

import bot
from icebot.fichas import Arquivo, ErroDeFicha, Ficha
from icebot.ice5e import Pedidos, Vigia, veio_de_outro_site
from test_bot import dados_ficha, interacao, mesa  # noqa: F401 (mesa é fixture)

VELHA, NOVA = "2026-12-26T10:00:00.000Z", "2026-12-27T03:00:00.000Z"


def ficha(nome="Ana", quando=NOVA, pv=38):
    d = copy.deepcopy(dados_ficha(nome))
    d["exportedAt"] = quando
    d["character"]["combat"]["hitPoints"]["current"] = pv
    return d


def quadro(it):
    return it.response.send_message.call_args.kwargs["embed"]


@pytest.fixture
def downloads(tmp_path, monkeypatch):
    a = Arquivo(tmp_path / "fichas", tmp_path / "v.json")
    a.salvar(Ficha(ficha(quando=VELHA)))
    a.vincular(1, "Ana")
    pasta = tmp_path / "Downloads"
    pasta.mkdir()
    monkeypatch.setattr(bot, "arquivo", a)
    monkeypatch.setattr(bot, "vigia", Vigia(pasta, a, bot.ensaiar))
    return pasta


def por(pasta, dados, nome="Ana.json"):
    p = pasta / nome
    p.write_text(dados if isinstance(dados, str) else json.dumps(dados), "utf-8")
    return p


def test_ficha_nova_entra_apaga_de_downloads_e_fecha_o_pedido(downloads):
    it = interacao()
    asyncio.run(bot.ficha_atualizar.callback(it))
    assert "Ana" in it.response.send_message.call_args.args[0] and "ana" in bot.pedidos.abertos
    p = por(downloads, ficha(pv=7))
    bot.receber_fichas()
    assert bot.arquivo.fichas["ana"].combate["hitPoints"]["current"] == 7
    assert not p.exists() and not bot.pedidos.abertos
    assert len(list((bot.arquivo.pasta / "versoes" / "ana").glob("*.json"))) == 2
    assert [e["tipo"] for e in bot.historico.ler()].count("analise") == 1
    # continua valendo depois de reiniciar
    outro = Arquivo(bot.arquivo.pasta, bot.arquivo.arq)
    assert outro.do_jogador(1).combate["hitPoints"]["current"] == 7


def test_versao_velha_nao_troca_a_atual(downloads):
    p = por(downloads, ficha(quando="2026-12-01T00:00:00.000Z", pv=1))
    bot.receber_fichas()
    assert bot.arquivo.fichas["ana"].combate["hitPoints"]["current"] == 38 and not p.exists()
    assert len(list((bot.arquivo.pasta / "versoes" / "ana").glob("*.json"))) == 2


def test_duas_versoes_juntas_fica_a_mais_nova(downloads):
    por(downloads, ficha(pv=5, quando=NOVA), "a.json")
    por(downloads, ficha(pv=9, quando="2026-12-26T20:00:00.000Z"), "Ana (1).json")
    bot.receber_fichas()
    assert bot.arquivo.fichas["ana"].combate["hitPoints"]["current"] == 5


@pytest.mark.parametrize("dados", ["{", "[]", '{"a": 1}', "", ficha("Desconhecida")])
def test_outros_json_ficam_onde_estao(downloads, dados):
    p = por(downloads, dados, "outro.json")
    bot.receber_fichas()
    assert p.exists() and bot.historico.ler() == [] and list(bot.arquivo.fichas) == ["ana"]


def test_sem_data_e_recusada(downloads):
    d = ficha(pv=1)
    del d["exportedAt"]
    p = por(downloads, d)
    bot.receber_fichas()
    assert p.exists() and bot.arquivo.fichas["ana"].combate["hitPoints"]["current"] == 38


@pytest.mark.skipif(sys.platform != "win32", reason="a marca de origem é do Windows")
@pytest.mark.parametrize("url, aceita", [("https://cdn.discordapp.com/x/Ana.json", False), ("https://ice5e.com.golpe.net/a", False),
                                         ("https://ice5e.com/app", True), ("blob:https://ice5e.com/123", True)])
def test_json_mandado_por_alguem_e_recusado(downloads, url, aceita):
    p = por(downloads, ficha(pv=1))
    Path(f"{p}:Zone.Identifier").write_text(f"[ZoneTransfer]\nZoneId=3\nHostUrl={url}\n")
    assert veio_de_outro_site(p) is not aceita
    bot.receber_fichas()
    assert (bot.arquivo.fichas["ana"].combate["hitPoints"]["current"] == 1) is aceita and p.exists() is not aceita


def test_historico_de_cada_um(mesa):  # noqa: F811
    bot.arquivo.vincular(2, "Bia")
    ana, bia = interacao(1), interacao(2)
    asyncio.run(bot.cmd_teste.callback(ana, "p:stealth", secreto=True))
    asyncio.run(bot.cmd_ataque.callback(ana, "Rapier"))
    asyncio.run(bot.ficha_analisar.callback(ana))
    asyncio.run(bot.cmd_regra.callback(ana, "agarrar"))
    asyncio.run(bot.cmd_rolar.callback(bia, "2d6+3"))
    asyncio.run(bot.cmd_historico.callback(bia))
    assert "2d6+3" in quadro(bia).description and "Ana" not in quadro(bia).description
    assert bia.response.send_message.call_args.kwargs["ephemeral"] is True
    mestre = interacao(9, mestre=True)
    asyncio.run(bot.mestre_historico.callback(mestre))
    texto = quadro(mestre).description
    assert "Furtividade" in texto and "🔒" in texto and "2d6+3" in texto and "Conferência" in texto
    asyncio.run(bot.mestre_historico.callback(mestre, "Ana", "analise"))
    assert "Conferência" in quadro(mestre).description and "Furtividade" not in quadro(mestre).description
    with pytest.raises(ErroDeFicha):
        asyncio.run(bot.mestre_historico.callback(mestre, "Ninguém"))


def test_historico_cabe_no_discord_e_aguenta_linha_estragada():
    for _ in range(60):
        bot.historico.registrar("analise", "x" * 250, "y" * 5000, usuario=1, nome="z" * 32)
    with bot.historico.arq.open("a", encoding="utf-8") as f:
        f.write('lixo\n[]\n{"quando": 1}\n')
    entradas = bot.historico.ler(30)
    assert len(entradas) == 30 and len(bot.quadro_historico("t", entradas, True).description) <= 4000


def test_disco_com_problema_nao_estraga_a_rolagem(mesa, tmp_path):  # noqa: F811
    bot.historico.arq = tmp_path  # uma pasta: não dá para escrever
    it = interacao()
    asyncio.run(bot.cmd_rolar.callback(it, "1d20"))
    it.response.send_message.assert_awaited_once()


def test_pedidos_sobrevivem_ao_reinicio(tmp_path):
    p = Pedidos(tmp_path / "p.json")
    p.abrir("ana", "2026-12-27T00:00:00")
    assert Pedidos(p.arq).abertos == {"ana": "2026-12-27T00:00:00"}
    p.fechar("ana")
    assert Pedidos(p.arq).abertos == {}


def test_lista_de_pedidos(downloads, monkeypatch):
    monkeypatch.setattr(bot, "LINKS", {"ana": "https://ice5e.com/app/character/x"})
    it = interacao(9, mestre=True)
    asyncio.run(bot.mestre_pedidos.callback(it))
    assert "Nenhum" in quadro(it).description
    asyncio.run(bot.ficha_atualizar.callback(interacao()))
    asyncio.run(bot.mestre_pedidos.callback(it))
    assert "[Ana](https://ice5e.com/app/character/x)" in quadro(it).description


def test_arquivo_ainda_aberto_pelo_navegador_e_tentado_de_novo(downloads, monkeypatch):
    p = por(downloads, ficha(pv=3))
    ler = Path.read_bytes
    monkeypatch.setattr(Path, "read_bytes", lambda s: (_ for _ in ()).throw(PermissionError()) if s == p else ler(s))
    bot.receber_fichas()
    assert bot.arquivo.fichas["ana"].combate["hitPoints"]["current"] == 38
    monkeypatch.setattr(Path, "read_bytes", ler)
    bot.receber_fichas()
    assert bot.arquivo.fichas["ana"].combate["hitPoints"]["current"] == 3


@pytest.mark.parametrize("campo, valor", [("combat.weapons", 5), ("traits", [None]), ("skills.stealth", "x"), ("equipment.items", True),
                                          ("details.species", {}), ("details.classes", 3.5), ("equipment.currency", "x")])
def test_ficha_que_quebraria_o_bot_e_recusada_e_a_antiga_fica(downloads, campo, valor):
    d = ficha(pv=1)
    alvo = d["character"]
    *meio, fim = campo.split(".")
    for k in meio:
        alvo = alvo[k]
    alvo[fim] = valor
    p = por(downloads, d)
    bot.receber_fichas()
    assert bot.arquivo.fichas["ana"].combate["hitPoints"]["current"] == 38 and p.exists()
    assert bot.historico.ler()[0]["titulo"] == "Arquivo recusado"


def test_queda_no_meio_da_gravacao_nao_perde_a_proxima_rolagem(tmp_path):
    h = bot.Historico(tmp_path / "h.jsonl")
    h.registrar("rolagem", "antes")
    with h.arq.open("ab") as f:
        f.write(b'{"quando": "2026-12')
    h.registrar("rolagem", "depois")
    assert {e["titulo"] for e in h.ler()} == {"antes", "depois"}


@pytest.mark.parametrize("estrago", ["", '{"1": "an', "[]", "null", '{"1": 5}', "\x00\x00"])
def test_vinculos_estragados_voltam_da_copia(tmp_path, estrago):
    from icebot.fichas import Arquivo, Ficha
    from icebot.ice5e import Pedidos
    a = Arquivo(tmp_path / "f", tmp_path / "v.json")
    a.salvar(Ficha.de_bytes(json.dumps(ficha()).encode()))
    a.vincular(1, "Ana")
    a.arq.write_text(estrago, "utf-8")
    assert Arquivo(tmp_path / "f", a.arq).vinculos == {"1": "ana"}
    a.arq.with_suffix(".bak").unlink()
    sem_copia = Arquivo(tmp_path / "f", a.arq)
    assert sem_copia.vinculos == {} and "vincular" in sem_copia.problemas[0]
    p = Pedidos(a.arq)
    p.abrir("ana", "2026-12-27T00:00:00")
    assert Pedidos(a.arq).abertos == {"ana": "2026-12-27T00:00:00"}


def test_varias_fichas_juntas_com_copias_e_lixo(downloads):
    bot.arquivo.salvar(Ficha(ficha("Bia", quando=VELHA)))
    for nome in ("Ana", "Bia"):
        por(downloads, ficha(nome, pv=5), f"{nome}.json")
        por(downloads, ficha(nome, pv=5), f"{nome} (1).json")
    por(downloads, "[1, 2]", "lista.json")
    por(downloads, "", "vazio.json")
    por(downloads, ficha("Desconhecida"), "outra.json")
    bot.receber_fichas()
    assert [bot.arquivo.fichas[k].combate["hitPoints"]["current"] for k in ("ana", "bia")] == [5, 5]
    assert {p.name for p in downloads.iterdir()} == {"lista.json", "vazio.json", "outra.json"}
