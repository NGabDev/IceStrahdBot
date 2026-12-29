"""O que a quarta passada do QA achou (29/12): concentração trocada por ataque recusado, e quem já morreu."""
import json

import bot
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
