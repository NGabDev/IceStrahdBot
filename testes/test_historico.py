"""Histórico e vínculos: privacidade, limites do Discord e arquivos estragados. Tudo com ficha inventada."""
import asyncio
import json

import pytest

import bot
from icebot.fichas import Arquivo, ErroDeFicha, Ficha
from icebot.historico import Historico
from test_bot import dados_ficha, interacao, mesa  # noqa: F401 (mesa é fixture)


def quadro(it):
    return it.response.send_message.call_args.kwargs["embed"]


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


def test_queda_no_meio_da_gravacao_nao_perde_a_proxima_rolagem(tmp_path):
    h = bot.Historico(tmp_path / "h.jsonl")
    h.registrar("rolagem", "antes")
    with h.arq.open("ab") as f:
        f.write(b'{"quando": "2026-12')
    h.registrar("rolagem", "depois")
    assert {e["titulo"] for e in h.ler()} == {"antes", "depois"}


@pytest.mark.parametrize("estrago", ["", '{"1": "an', "[]", "null", '{"1": 5}', "\x00\x00"])
def test_vinculos_estragados_voltam_da_copia(tmp_path, estrago):
    a = Arquivo(tmp_path / "f", tmp_path / "v.json")
    a.salvar(Ficha.de_bytes(json.dumps(dados_ficha("Ana")).encode()))
    a.vincular(1, "Ana")
    a.arq.write_text(estrago, "utf-8")
    assert Arquivo(tmp_path / "f", a.arq).vinculos == {"1": "ana"}
    a.arq.with_suffix(".bak").unlink()
    sem_copia = Arquivo(tmp_path / "f", a.arq)
    assert sem_copia.vinculos == {} and "vincular" in sem_copia.problemas[0]


def test_rolagem_feita_no_ice5e_vem_marcada():
    """`ferramentas/importar_feed.py` traz para o histórico o que foi rolado dentro do Ice5e."""
    bot.historico.registrar("rolagem", "Iniciativa", "12", usuario=1, origem="ice5e")
    bot.historico.registrar("rolagem", "Furtividade", "9", usuario=1)
    marcadas = ["(Ice5e)" in linha for linha in bot.quadro_historico("t", bot.historico.ler(), False).description.splitlines() if "**" in linha]
    assert sorted(marcadas) == [False, True]


def test_no_mesmo_segundo_o_ultimo_vem_primeiro(tmp_path):
    h = Historico(tmp_path / "h.jsonl")
    for n in range(3):
        h.registrar("rolagem", str(n), quando="2026-12-27T20:00:00")
    assert [e["titulo"] for e in h.ler(3)] == ["2", "1", "0"]
