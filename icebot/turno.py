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
        tempo = re.search(r"· 1 (ação bônus|reação)\b", m["texto"].partition("\n")[0])
        if tempo and m["preparada"] and m["texto"] in onde and (not m["nivel"] or any(n >= m["nivel"] and restam > 0 for n, (restam, _) in espacos.items())):
            achados["bonus" if "bônus" in tempo[1] else "reacao"].append((f"✨ {m['nome']}", onde[m["texto"]]))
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
        return [*t.cabeca("🧭 Meu turno", f"{dizer}\n⚰️ Você está com 0 PV: no começo da sua vez, faça o teste contra a morte."),
                ui.ActionRow(*[t.botao("Contra a morte", "mor", "vez", t.b.telas.VERMELHO, "⚰️")] * (max(bons, ruins) < 3), *fim, t.voltar())]
    if parado := [CONDICOES[x] for x in esta.condicoes if x in INCAPAZ]:
        return [*t.cabeca("🧭 Meu turno", f"{dizer}\n🚫 Você está com: {', '.join(parado)}. Nesta vez, **não pode agir nem reagir**."), ui.ActionRow(*fim, t.voltar())]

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
            t.menu("sel", "t", "Como funciona cada uma?", [(f"r.{i}.0", n, d, False) for i, (n, d) in ler.items()]),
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


def sugestoes(t) -> list[str]:
    b, f = t.b, t.f
    (pv, maximo), espacos, tem = painel.pv_de(b, f), painel.espacos_de(b, f), do_turno(b, f)
    livre = lambda m: not m["nivel"] or any(n >= m["nivel"] and r > 0 for n, (r, _) in espacos.items())  # noqa: E731
    magias = [m for m in t.magias() if m["preparada"] and livre(m)]
    ideias = []
    if pv <= maximo / 2:
        ideias.append(f"🛡️ **Proteja-se.** Você está com {pv} de {maximo} PV. Esquivar dificulta os ataques contra você; Desengajar deixa você recuar sem levar ataque.")
        cura = next((m["nome"] for m in magias if any(r["para"] == "cura" for r in m["rolagens"])), "")
        cura = cura or next((n for lista in tem.values() for n, _ in lista if n.startswith(("Cura pelas Mãos", "Retomar o Fôlego")) and "(0 de" not in n), "")
        ideias += [f"💚 **{cura}.** Recupera PV."] * bool(cura)
    dano = max(((media(r["dados"]) * m["vezes"], m) for m in magias if m["nivel"] for r in m["rolagens"] if r["para"] == "dano"), key=lambda x: x[0], default=None)
    ataques = _por_ataque(t)
    if ataques:
        vezes = f", e você faz {f.ataques} ataques" if f.ataques > 1 else ""
        ideias.append(f"⚔️ **Ataque com {ataques[0][1]}.** Quando acerta, causa {round(ataques[0][0])} de dano em média{vezes}.")
    if dano and dano[0] > (ataques[0][0] if ataques else 0):
        ideias.append(f"✨ **{dano[1]['nome']}.** Causa {round(dano[0])} de dano em média e gasta um espaço de {dano[1]['nivel']}º nível.")
    if len(ideias) < 2:
        ideias.append("🤝 **Ajudar.** Dá vantagem a um aliado: numa tarefa, ou no primeiro ataque contra um inimigo a até 5 pés de você.")
    return ideias[:3]


def tela_nao(t) -> list:
    return [*t.cabeca("🤔 Não sei o que fazer", "São opções, não ordens. Escolha a que combina com o seu personagem."), ui.TextDisplay("\n\n".join(sugestoes(t))),
            ui.ActionRow(t.botao("Atacar", "ir", "atk.0", t.b.telas.AZUL, "⚔️"), *[t.botao("Magias", "ir", "mag", t.b.telas.AZUL, "✨")] * any(m["preparada"] for m in t.magias()),
                         t.voltar("vez"))]
