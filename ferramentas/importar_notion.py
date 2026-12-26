"""Monta dados/regras_notion.json com as páginas de regras do Notion que os jogadores podem ver.

Uso: python ferramentas/importar_notion.py <arquivo.jsonl>
O .jsonl é o registro local da conversa do Claude Code em que as páginas foram lidas.
Só entra o que está em PAGINAS. Se sobrar um termo da campanha, o script para sem gravar.
"""
import json
import re
import sys
from pathlib import Path

from montar_regras import fatiar

ERRATA = "442cd4004be981ad8d30feda2b7af8e7"
GLOSSARIO = "430cd4004be981888d67c1436ce1774c"
CAP9 = "430cd4004be981f1a4ebe8329c45e29a"  # índice: as subpáginas dele são permitidas
SUPLEMENTOS = {
    "441cd4004be981498222c229bdffdf14", "441cd4004be98133a20ee9621c8b8b23", "441cd4004be9818db04bd53a8b719fb0",
    "441cd4004be981a2b54cedd54a06b13a", "441cd4004be98134911edc600078a4ac", "441cd4004be981b8bf95f8771dd2663f",
    "441cd4004be981efb588da2cfb5b5e13", "441cd4004be981728d86f0d8f6300102", "441cd4004be98161b30ed063abd5dfff",
    "441cd4004be981ecbb22f0db8e20d804", "441cd4004be981a2aa08cee974e1d982",
}
OUTRAS = {"435cd4004be98176b26ce99539d29673", "435cd4004be981f8813fe503c72b106c", "435cd4004be981539718fb4ea85b949e"}
PROIBIDAS = {"430cd4004be9817d9a27f3d9574dca18"}  # Monstros e morte: fala de Strahd
SECOES_FORA = ("Fonte", "Palavras-chave", "Sugestão para o Mestre", "Seu livro", "Como usar", "Outras mudanças")
TERMOS = re.compile(r"strahd|bar[oó]via|ravenloft|van richten|vampir|vistani|aventura|campanha|só mestre|"
                    r"casa da morte|death house|correcoes/|seu pdf", re.I)
TROCAS = {  # trechos que citam a campanha no meio de uma regra útil
    "; apareceu antes em Curse of Strahd": "",
    "Van Richten's Guide to Ravenloft (VRGR)": "VRGR",
    ", <i>imobilizar pessoa</i> e do Enfeitiçar de vampiros,": " e <i>imobilizar pessoa</i>,",
    "Seu PDF diz": "Impressão antiga", "no seu PDF": "na impressão antiga",
    "nos arquivos ": "", "As páginas do Cap. 9 seguem o PDF. Nestes pontos, use a correção:": "",
}


def ler_paginas(jsonl):
    paginas = {}
    for linha in Path(jsonl).read_text("utf-8").splitlines():
        if "Here is the result of" not in linha:
            continue
        conteudo = (json.loads(linha).get("message") or {}).get("content")
        for bloco in conteudo if isinstance(conteudo, list) else []:
            if not isinstance(bloco, dict) or bloco.get("type") != "tool_result":
                continue
            partes = bloco["content"]
            for texto in [partes] if isinstance(partes, str) else [p.get("text", "") for p in partes]:
                try:
                    p = json.loads(texto)
                    corpo = re.search(r"<content>\n(.*)\n</content>", p["text"], re.S)[1]
                    paginas[re.search(r"/p/([0-9a-f]{32})", p["url"])[1]] = (p["title"], corpo)
                except (ValueError, KeyError, TypeError):
                    continue
    return paginas


def limpar(t):
    for a, b in TROCAS.items():
        t = t.replace(a, b)
    t = re.sub(r"<mention[^>]*>(.*?)</mention>", r"\1", t)
    t = re.sub(r"\[([^\]]+)\]\(https?://[^)]+\)", r"\1", t)
    t = re.sub(r"</?b>", "**", t)
    t = re.sub(r"</?i>", "*", t)
    t = re.sub(r"</?(callout|code|page)[^>]*>", "", t)
    t = re.sub(r"\s*\(pendente\)|[,;]? ?\bpendente\b(?: · )?", "", t)
    return t.replace("\\_", "_")


def celulas(linha):
    return [c.strip() for c in linha.strip().strip("|").split("|")]


def tabela_em_lista(linhas):
    """O Discord não mostra tabelas."""
    topo, saida = celulas(linhas[0]), []
    for linha in linhas[2:]:
        c = celulas(linha)
        resto = c[1:] if len(topo) == 2 else [f"{h}: {v}" for h, v in zip(topo[1:], c[1:]) if v not in ("", "—")]
        nome = c[0].strip("*")
        saida.append(f"- **{nome}:** " + "; ".join(resto))
    return saida


def converter(corpo):
    secoes, atual, tabela = [], ["", []], []
    for linha in limpar(corpo).splitlines() + ["## fim"]:
        if linha.startswith("|"):
            tabela.append(linha)
            continue
        if tabela:
            atual[1] += tabela_em_lista(tabela)
            tabela = []
        if m := re.match(r"##+ (.*)", linha):
            secoes.append(atual)
            atual = [m[1], []]
        elif not linha.startswith("Palavras-chave:"):
            atual[1].append(linha)
    blocos = []
    for titulo, linhas in secoes:
        if titulo.startswith(SECOES_FORA):
            continue
        texto = "\n".join(li for li in linhas if not TERMOS.search(li)).strip()
        if texto:
            blocos.append(f"__{titulo}__\n{texto}" if titulo and titulo != "Resposta rápida" else texto)
    return re.sub(r"\n{3,}", "\n\n", "\n\n".join(blocos))


def palavras_chave(corpo):
    m = re.search(r"Palavras-chave:? *\n*(.+)", limpar(corpo))
    return [p.strip(" .*") for p in m[1].split(",") if p.strip(" .*") and not TERMOS.search(p)] if m else []


def main(jsonl):
    pag = ler_paginas(jsonl)
    cap9 = set(re.findall(r'<page url="[^"]*/p/([0-9a-f]{32})"', pag[CAP9][1])) - PROIBIDAS
    permitidas = cap9 | SUPLEMENTOS | OUTRAS
    if faltam := permitidas - set(pag):
        sys.exit(f"Faltou ler no Notion: {sorted(faltam)}")

    # cada correção oficial entra também na página da regra que ela corrige
    correcoes = {}
    for linha in pag[ERRATA][1].splitlines():
        if m := re.match(r'\| <mention url="[^"]*/p/([0-9a-f]{32})"', linha):
            _, _, antes, depois = celulas(limpar(linha))
            correcoes[m[1]] = f"⚠️ **Correção oficial (errata):** {depois}. A impressão antiga dizia: {antes}."

    entradas = []

    def add(titulo, tipo, texto, corpo, pdf):
        partes = fatiar(texto)
        for i, parte in enumerate(partes, 1):
            entradas.append({"nome": titulo if len(partes) == 1 else f"{titulo} ({i}/{len(partes)})", "tipo": tipo,
                             "texto": parte, "pdf": pdf, "chaves": palavras_chave(corpo) if i == 1 else [],
                             "origem": "notion"})

    for pid in sorted(permitidas, key=lambda p: pag[p][0]):
        titulo, corpo = pag[pid]
        texto = converter(corpo)
        if pid in correcoes:
            texto = correcoes[pid] + "\n\n" + texto
        fonte = re.search(r"## Fonte\n+(.*)", corpo)
        pdf = [] if pid in SUPLEMENTOS or not fonte else re.findall(r"PDF (\d+(?:[–-]\d+)?)", fonte[1])[:3]
        add(titulo, "Suplemento" if pid in SUPLEMENTOS else "Regra", texto, corpo, pdf)

    for bloco in re.split(r"\n(?=## )", pag[ERRATA][1]):
        nome = re.match(r"## (.*)", bloco)
        if nome and "\n| " in bloco:
            add(f"Errata: {nome[1]}", "Errata", converter(bloco), "", [])
            entradas[-1]["chaves"] = ["errata", "correção oficial"]

    apelidos = {}
    for bloco in re.split(r"\n(?=## )", pag[GLOSSARIO][1]):
        if not bloco.startswith(("## Magias", "## Regras e condi", "## Combate", "## Testes")):
            continue  # "Nomes da aventura" nunca entra
        for linha in bloco.splitlines():
            if linha.startswith("| ") and not linha.startswith(("| ---", "| Português")):
                pt, en, outras = celulas(limpar(linha))[:3]
                outras = "" if outras == "—" else re.sub(r"\([^)]*\)", "", outras)
                pts, ens = pt.split(", "), en.split(", ")
                if len(pts) == len(ens) > 1:
                    apelidos.update(zip(ens, pts))
                else:
                    apelidos[en] = ", ".join(x.strip() for x in [pt, *outras.split(",")] if x.strip())

    dados = {"entradas": entradas, "apelidos": apelidos}
    texto = json.dumps(dados, ensure_ascii=False, indent=0)
    if ruins := [li for li in texto.splitlines() if TERMOS.search(li)]:
        sys.exit("Termo da campanha encontrado, nada foi gravado:\n" + "\n".join(r[:200] for r in ruins))
    (Path(__file__).resolve().parent.parent / "dados" / "regras_notion.json").write_text(texto, "utf-8")
    print(len(entradas), "entradas,", len(apelidos), "apelidos,", len(correcoes), "correções ligadas")


if __name__ == "__main__":
    main(sys.argv[1])
