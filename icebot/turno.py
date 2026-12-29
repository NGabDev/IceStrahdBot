"""O cartão "Meu turno" da /ficha: o que dá para fazer num turno, com o que está na ficha e nas páginas de regra da mesa.

Um traço só entra aqui se a base tiver a página dele; um teste confere se a página diz o mesmo tipo de ação. Nada é inventado.
"""
import re

import discord
from discord import ui

from . import painel
from .combate import INCAPAZ
from .condicoes import CONDICOES
from .fichas import inteiro, normalizar

ACOES = ("Dash", "Disengage", "Dodge", "Help", "Hide", "Ready", "Search", "Use an Object")
OUTRAS = ("Opportunity Attack", "Movement", "Other Activity on Your Turn")
PARADO = {"grappled", "restrained", "paralyzed", "petrified", "stunned", "unconscious"}
# traço da ficha: [(tipo de ação, nome da página em inglês, nome a mostrar se não for o da página)]
TRACOS = {
    "rage": [("bonus", "Rage", "")],
    "reckless attack": [("junto", "Reckless Attack", "")],
    "bardic inspiration": [("bonus", "Bardic Inspiration", "")],
    "wild shape": [("acao", "Wild Shape", "Forma Selvagem")],
    "starry form": [("bonus", "Starry Form", "")],
    "second wind": [("bonus", "Second Wind", "")],
    "martial arts": [("bonus", "Martial Arts", "")],
    "ki": [("bonus", "Flurry of Blows", ""), ("bonus", "Patient Defense", ""), ("bonus", "Step of the Wind", "")],
    "deflect missiles": [("reacao", "Deflect Missiles", "")],
    "slow fall": [("reacao", "Slow Fall", "")],
    "stunning strike": [("junto", "Stunning Strike", "")],
    "lay on hands": [("acao", "Lay on Hands", "")],
    "divine sense": [("acao", "Divine Sense", "")],
    "divine smite": [("junto", "Divine Smite", "")],
    "primeval awareness": [("acao", "Primeval Awareness", "")],
    "cunning action": [("bonus", "Cunning Action", "")],
    "sneak attack": [("junto", "Sneak Attack", "")],
    "uncanny dodge": [("reacao", "Uncanny Dodge", "")],
    "fey step": [("bonus", "Eladrin", "Passo Feérico")],
}


def pagina(b, ingles: str, serve=lambda tipo: tipo != "Magia") -> int | None:
    """A página cujo nome em inglês é exatamente este. Parecido não serve: "Lucky" é um traço e também um talento."""
    alvo = re.compile(rf"\({re.escape(ingles)}(?:,[^)]*)?\)(?: · .*)?$", re.I)
    return next((i for i, e in enumerate(b.regras.entradas) if serve(e["tipo"]) and alvo.search(e["nome"])), None)


def curto(nome: str) -> str:
    """O nome em português, sem o inglês e sem o detalhe: "Forma Selvagem: usos (Wild Shape)" vira "Forma Selvagem"."""
    return re.sub(r" d\d+$|, \d+ usos?$", "", nome.split(" (")[0].split(":")[0])


def tempo(texto: str) -> str:
    """Quanto custa lançar: "ação", "ação bônus" ou "reação". Vazio: leva mais que um turno, ou a página não diz."""
    m = re.search(r"(?:· |\*\*Tempo:\*\* )1 (ação bônus|ação|reação)\b", "\n".join(texto.split("\n")[:6]))  # algumas páginas começam com a errata
    return m[1] if m else ""


def lancavel(m: dict, espacos: dict) -> int | None:
    """O menor espaço que ainda dá para gastar nesta magia. 0: truque. None: não dá agora."""
    if not m["preparada"]:
        return None
    return min((n for n, (restam, _) in espacos.items() if n >= m["nivel"] and restam > 0), default=None) if m["nivel"] else 0


def parado(b, f) -> bool:
    esta = b.como_esta(f)
    return bool(PARADO & set(esta.condicoes)) or esta.exaustao >= 5


def do_turno(b, f) -> dict[str, list[tuple[str, int]]]:
    """{tipo: [(nome, página)]}: o que este personagem tem, além das ações que todos têm."""
    achados = {"acao": [], "bonus": [], "reacao": [], "junto": []}
    grupos = f.c.get("traits") if isinstance(f.c.get("traits"), dict) else {}
    nomes = [normalizar(str(t.get("name"))) for lista in grupos.values() if isinstance(lista, list) for t in lista if isinstance(t, dict)]
    usos = {r["ingles"]: f" ({r['restam']} de {r['total']})" for r in b.recursos.de(b, f)}
    for nome in dict.fromkeys(nomes):
        for tipo, ingles, mostrar in TRACOS.get(nome, ()):
            i = pagina(b, ingles)
            if i is not None:
                achados[tipo].append(((mostrar or curto(b.regras.entradas[i]["nome"])) + usos.get(nome, ""), i))
    onde = {e["texto"]: i for i, e in enumerate(b.regras.entradas) if e["tipo"] == "Magia"}
    espacos = painel.espacos_de(b, f)
    for m in painel.magias_de(b, f)["lista"]:
        custa = {"ação bônus": "bonus", "reação": "reacao"}.get(tempo(m["texto"]))
        if custa and m["texto"] in onde and lancavel(m, espacos) is not None:
            achados[custa].append((f"✨ {m['nome']}", onde[m["texto"]]))
    return achados


def anda(b, f) -> str:
    """Quanto dá para andar, em pés, metros e quadrados do mapa."""
    andar, esta = f.combate.get("speed"), b.como_esta(f)
    pes = inteiro(andar.get("walk")) if isinstance(andar, dict) else inteiro(andar)
    if pes <= 0:
        return ""
    presos = [CONDICOES[c] for c in esta.condicoes if c in PARADO] + ["exaustão"] * (esta.exaustao >= 5)
    if presos:
        return f"👣 Andar: **0 pés**, porque você está com: {', '.join(presos)}."
    pes = pes // 2 if esta.exaustao >= 2 else pes
    metros = f"{pes * 0.3:.1f}".rstrip("0").rstrip(".").replace(".", ",")
    return (f"👣 Andar até {pes} pés ({metros} m, {pes // 5} quadrados), antes da ação, depois ou dividido."
            + " Metade do normal, pela exaustão." * (esta.exaustao >= 2) + "\n🛌 Você está caído. Levantar gasta metade do deslocamento." * ("prone" in esta.condicoes))


def cartao(t) -> list:
    """As peças da tela. t: a telas.Tela de quem pediu."""
    b, f, c = t.b, t.f, t.b.combate
    lutando = c.aberto and c.rolado
    agora = next((o["nome"] for o in b.ordem_do_combate() if o["quem"] == c.vez), "") if lutando else ""
    minha = bool(agora) and c.vez == f"j:{t.chave}"
    nome = discord.utils.escape_markdown(f.nome)
    dizer = (f"▶️ **É a sua vez, {nome}!** Rodada {c.rodada}" if minha else f"Agora é a vez de {discord.utils.escape_markdown(agora)}. Aproveite para pensar." if agora
             else f"{nome}: o que dá para fazer num turno de combate.")
    fim = [t.botao("Terminei", "", "", emoji="✅")] * minha
    for botao in fim:
        botao.custom_id = f"t:fic:{t.b.tela_vez.marca(c)}:{t.e.quem}"
    esta, pv = b.como_esta(f), painel.pv_de(b, f)[0]
    if pv <= 0 and f.pv_maximo:
        bons, ruins = c.morte_de(t.chave, f.versao)
        agora = ("💀 Três falhas. Fale com o Mestre." if ruins >= 3 else "🕯️ Você está estável, e continua inconsciente até recuperar PV." if bons >= 3
                 else "⚰️ Você já fez o teste contra a morte nesta rodada." if c.testou_agora(t.chave) else "⚰️ Você está com 0 PV: no começo da sua vez, faça o teste contra a morte.")
        return [*t.cabeca("🧭 Meu turno", f"{dizer}\n{agora}"),
                ui.ActionRow(*[t.botao("Contra a morte", "mor", "vez", t.b.telas.VERMELHO, "⚰️", apagado=c.testou_agora(t.chave))] * (max(bons, ruins) < 3), *fim, t.voltar())]
    if esta.exaustao >= 6:
        return [*t.cabeca("🧭 Meu turno", f"{dizer}\n💀 Exaustão 6. Fale com o Mestre."), ui.ActionRow(*fim, t.voltar())]
    if incapaz := [CONDICOES[x] for x in esta.condicoes if x in INCAPAZ]:
        return [*t.cabeca("🧭 Meu turno", f"{dizer}\n🚫 Você está com: {', '.join(incapaz)}. Nesta vez, **não pode agir nem reagir**."), ui.ActionRow(*fim, t.voltar())]

    tem, entradas = do_turno(b, f), b.regras.entradas
    gerais = [(curto(entradas[i]["nome"]), i) for i in map(lambda n: pagina(b, n), ACOES) if i is not None]
    reacoes = [(curto(entradas[i]["nome"]), i) for i in [pagina(b, "Opportunity Attack")] if i is not None] + tem["reacao"]
    bonus = tem["bonus"] + [("Atacar com a outra mão", pagina(b, "Two-Weapon Fighting"))] * any(a[1].get("outra_mao") for a in t.ataques())
    juntar = lambda lista: ", ".join(n for n, _ in lista)  # noqa: E731
    magias = any(m["preparada"] for m in t.magias())
    textos = [anda(b, f),
              "⚔️ **UMA ação:** Atacar" + ", lançar uma magia" * magias + "".join(f", {n}" for n, _ in tem["acao"] + gerais) + ".",
              f"💥 **Junto do ataque:** {juntar(tem['junto'])}." if tem["junto"] else "",
              f"⚡ **UMA ação bônus:** {juntar(bonus)}." if bonus else "⚡ **UMA ação bônus:** Você não tem nenhuma agora, e tudo bem.",
              f"🛡️ **UMA reação,** mesmo fora da sua vez: {juntar(reacoes)}.",
              "🗣️ **De graça:** falar pouco e mexer em um objeto, como sacar a arma ou abrir uma porta."]
    ler = {i: (n.removeprefix("✨ "), d) for d, lista in (("Ação", tem["acao"] + gerais), ("Junto do ataque", tem["junto"]), ("Ação bônus", bonus), ("Reação", reacoes),
                                                       ("No turno", [("Andar", pagina(b, "Movement")), ("De graça", pagina(b, "Other Activity on Your Turn"))])) for n, i in lista if i is not None}
    cor = t.b.telas.AZUL
    return [*t.cabeca("🧭 Meu turno", dizer), ui.TextDisplay("\n".join(filter(None, textos))),
            ui.ActionRow(t.botao("Atacar", "ir", "atk.0", cor, "⚔️"), *[t.botao("Magias", "ir", "mag", cor, "✨")] * magias, *fim),
            *[t.menu("sel", f"t{i}", "Como funciona cada uma?" if not i else "Como funciona? (mais)", [(f"r.{p}.0", n, d, False) for p, (n, d) in list(ler.items())[i:i + 25]])
              for i in range(0, min(len(ler), 75), 25)],
            ui.ActionRow(t.botao("Me dê uma ideia", "ir", "nao", emoji="🤔"), t.voltar())]


# --- não sei o que fazer: regra fixa, sempre com o porquê, e nunca sobre os monstros --------------------------
def media(dados: str) -> float:
    """O valor médio de "2d6+3"."""
    total = 0.0
    for sinal, quantos, faces, fixo in re.findall(r"([+-]?)\s*(?:(\d*)d(\d+)|(\d+))", dados):
        total += (-1 if sinal == "-" else 1) * (int(quantos or 1) * (int(faces) + 1) / 2 if faces else int(fixo))
    return total


def _por_ataque(t) -> list[tuple[float, str]]:
    com_nivel = {m["ataque"] for m in t.magias() if m["ataque"] and m["nivel"]}
    lista = []
    for _, campos, nome, _, texto in t.ataques():
        if campos["arma"] in com_nivel or campos.get("outra_mao") or "Quantidade 0" in texto:
            continue
        if m := re.search(r"Dano ([\dd+ -]+)", texto):
            lista.append((media(m[1]), nome))
    return sorted(lista, key=lambda x: -x[0])


def _de_magia(t, para: str) -> tuple[float, str, str] | None:
    """(valor médio, nome, o que gasta) da melhor magia que cabe neste turno. Dano sem ataque nem resistência costuma cair em quem lança."""
    espacos, achadas = painel.espacos_de(t.b, t.f), []
    for m in t.magias():
        custa, espaco = tempo(m["texto"]), lancavel(m, espacos)
        if not custa or custa == "reação" or not espaco or para == "dano" and not (m["ataque"] or m["salva"] or m["valor"] == "Magic Missile"):
            continue
        como = painel.lancada(m, espaco)
        for r in como["rolagens"]:
            if r["para"] == para:
                gasta = f"gasta um espaço de {espaco}º nível" + (" e a ação bônus" if custa == "ação bônus" else "")
                achadas.append((media(r["dados"]) * como["vezes"], m["nome"], gasta))
    return max(achadas, default=None)


def sugestoes(t) -> list[str]:
    (pv, maximo), tem, ideias = painel.pv_de(t.b, t.f), do_turno(t.b, t.f), []
    if pv <= maximo / 2:
        if not parado(t.b, t.f):  # sem andar, Esquivar não vale e não dá para recuar
            ideias.append(f"🛡️ **Proteja-se.** Você está com {pv} de {maximo} PV. Esquivar dificulta os ataques contra você; Desengajar deixa você recuar sem levar ataque.")
        if cura := _de_magia(t, "cura"):
            ideias.append(f"💚 **{cura[1]}.** Recupera {_conta(cura[0])} PV em média e {cura[2]}.")
        elif traco := next((n for lista in tem.values() for n, _ in lista if n.startswith(("Cura pelas Mãos", "Retomar o Fôlego")) and "(0 de" not in n), ""):
            ideias.append(f"💚 **{traco}.** Recupera PV.")
    dano, ataques = _de_magia(t, "dano"), _por_ataque(t)
    if ataques:
        vezes = f", e você faz {t.f.ataques} ataques" if t.f.ataques > 1 else ""
        ideias.append(f"⚔️ **Ataque com {ataques[0][1]}.** Quando acerta, causa {_conta(ataques[0][0])} de dano em média{vezes}.")
    if dano and dano[0] > (ataques[0][0] if ataques else 0):
        ideias.append(f"✨ **{dano[1]}.** Causa {_conta(dano[0])} de dano em média e {dano[2]}.")
    if len(ideias) < 2:
        ideias.append("🤝 **Ajudar.** Dá vantagem a um aliado: numa tarefa, ou no primeiro ataque contra um inimigo a até 5 pés de você.")
    return ideias[:3]


def _conta(valor: float) -> int:
    return int(valor + 0.5)


def tela_nao(t) -> list:
    return [*t.cabeca("🤔 Não sei o que fazer", "São opções, não ordens. Escolha a que combina com o seu personagem."), ui.TextDisplay("\n\n".join(sugestoes(t))),
            ui.ActionRow(t.botao("Atacar", "ir", "atk.0", t.b.telas.AZUL, "⚔️"), *[t.botao("Magias", "ir", "mag", t.b.telas.AZUL, "✨")] * any(m["preparada"] for m in t.magias()),
                         t.voltar("vez"))]
