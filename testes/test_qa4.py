"""O que a quarta passada do QA achou (29/12): concentração trocada por ataque recusado, e quem já morreu."""
import json

import bot
from celular import Celular
from test_habilidades import bruxa
from test_nuvem import lento, mesa, usar  # noqa: F401 (fixtures)
from test_telas import cel, trocar  # noqa: F401 (cel é fixture)


def guardado(mesa):  # noqa: F811
    return json.loads(mesa.banco.arquivos["dados/combate.json"][1])["feridos"]["primeira"]


def test_ataque_recusado_nao_troca_a_concentracao(cel, mesa):  # noqa: F811
    def com_raio(c):
        bruxa(c)
        c["magic"]["spells"].append({"name": "Witch Bolt", "level": 1, "prepared": True, "concentration": True})
    trocar(mesa, com_raio)
    cel.abrir()
    r = usar(mesa, "ataque", arma="Witch Bolt", dano_extra="abc")
    assert "Não entendi" in json.dumps(r, ensure_ascii=False)
    assert not (bot.combate.feridos.get("primeira") or {}).get("concentra")


def test_quem_ja_tem_tres_falhas_nao_testa_mais(cel, mesa):  # noqa: F811
    trocar(mesa, lambda c: c["combat"]["hitPoints"].update(current=0))
    tela = cel.abrir()
    f = bot.arquivo.fichas["primeira"]
    bot.combate.ferido("primeira", f.versao)
    bot.combate.marcar_morte("primeira", [1, 3])
    dito = json.dumps(usar(mesa, "morte"), ensure_ascii=False)
    assert "três falhas" in dito and "Mestre" in dito
    assert bot.combate.morte_de("primeira", f.versao) == [1, 3]
    assert tela


def test_o_botao_da_pausa_nao_carrega_a_ultima_jogada(cel, mesa):  # noqa: F811
    cel.abrir().tocar("Testar").escolher("Furtividade").tocar("Voltar").tocar("Pausa")
    nome = cel.botao("Avisar a mesa")["custom_id"]
    assert nome.endswith(".:"), nome


def test_habilidade_de_subclasse_sai_em_portugues(cel, mesa):  # noqa: F811
    def com_presenca(c):
        bruxa(c)
        c["traits"] = {"class": [{"name": "Fey Presence", "uses": {"max": 1, "remaining": 1, "recharge": "short"}}]}
    trocar(mesa, com_presenca)
    tela = cel.abrir().texto
    assert "Presença Feérica" in tela and "Fey Presence" not in tela


def test_quem_nao_tem_ficha_tambem_acha_a_pausa(mesa):  # noqa: F811
    c = Celular(mesa, 999).abrir()
    assert "ainda não tem ficha" in c.texto
    c.tocar("Pausa").tocar("Avisar a mesa")
    assert "Avisei a mesa" in c.texto and len(c.publicos) == 1
