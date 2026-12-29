"""Habilidades com número de usos: Fúria, Forma Selvagem, Cura pelas Mãos.

O número vem do contador da classe na ficha do Ice5e (classResources). O mesmo traço às vezes traz outro número (uses), que fica
parado quando a pessoa gasta no site: ele só vale quando a classe não tem o contador.
"""
import re

from . import turno
from .fichas import inteiro, normalizar
from .traducao import classe

MAIS = 12  # recursos mostrados: acima disso a tela não cabe
EM_PONTOS = {"lay on hands", "ki", "ki points", "sorcery points"}
VOLTA = {"short": "descanso curto", "long": "descanso longo"}


def _tracos(f) -> list[tuple[str, dict]]:
    grupos = f.c.get("traits") if isinstance(f.c.get("traits"), dict) else {}
    return [(g, t) for g, lista in grupos.items() if isinstance(lista, list) for t in lista if isinstance(t, dict) and isinstance(t.get("name"), str) and t["name"].strip()]


def _pagina_do_tipo(b, f, grupo: str, nome: str) -> int | None:
    """A página com este nome em inglês e do tipo certo. "Lucky" é um traço do Pequenino e também um talento."""
    classes = {classe(c.get("name")) for c in (f.c.get("details") or {}).get("classes") or [] if isinstance(c, dict)}
    serve = {"feats": lambda t: t == "Talento", "species": lambda t: t in ("Raça", "Suplemento") or t.startswith("Traço")}.get(
        grupo, lambda t: re.sub(r" \d+$", "", t) in classes)
    i = turno.pagina(b, nome, serve)
    if i is None and grupo == "class":  # "Spellcasting" está como "Paladin Spellcasting"; "Defense", como "Fighting Style: Defense"
        outros = [f"{c.get('name')} {nome}" for c in (f.c.get("details") or {}).get("classes") or [] if isinstance(c, dict)]
        i = next((x for n in outros if (x := turno.pagina(b, n, serve)) is not None), None)
    if i is None and grupo in ("class", "feats") and any(normalizar(t["name"]) == "fighting style" for _, t in _tracos(f)):
        i = turno.pagina(b, f"Fighting Style: {nome}")
    return i


def nome_de(b, f, grupo: str, nome: str) -> tuple[str, int | None]:
    """O nome em português e a página, se houver; senão, o nome que está na ficha."""
    i = _pagina_do_tipo(b, f, grupo, nome)
    if i is not None:
        return turno.curto(b.regras.entradas[i]["nome"]), i
    if grupo in ("class", "subclass"):  # as de subclasse não têm página própria: estão em negrito na página da subclasse
        dentro = re.compile(rf"\*\*([^*(\n]+?) \({re.escape(nome.strip())}\)", re.I)
        classes = {classe(c.get("name")) for c in (f.c.get("details") or {}).get("classes") or [] if isinstance(c, dict)}
        for i, e in enumerate(b.regras.entradas):
            if re.sub(r" \d+$", "", e["tipo"]) in classes and (m := dentro.search(e["texto"])):
                return m[1][:60], i
    dito = next((mostrar for _, _, mostrar in turno.TRACOS.get(normalizar(nome), ()) if mostrar), "")
    return dito or nome.strip()[:60], None


def _numeros(d) -> tuple[int, int] | None:
    total = inteiro(d.get("max")) if isinstance(d, dict) and not isinstance(d.get("max"), bool) else 0
    return (max(0, min(inteiro(d.get("remaining")), total)), total) if 0 < total <= 999 else None


def _da_ficha(b, f) -> list[dict]:
    lista, vistos = [], set()
    contadores = f.c.get("classResources") if isinstance(f.c.get("classResources"), dict) else {}
    da_classe = [("class", r) for k in ("resources", "custom") if isinstance(contadores.get(k), list) for r in contadores[k] if isinstance(r, dict)]
    for grupo, r in da_classe + [(g, t.get("uses") | {"name": t["name"]}) for g, t in _tracos(f) if isinstance(t.get("uses"), dict)]:
        nome, numeros = r.get("name"), _numeros(r)
        if not isinstance(nome, str) or not nome.strip() or not numeros or normalizar(nome) in vistos:
            continue
        vistos.add(normalizar(nome))
        lista.append({"cod": b.telas.codigo(nome), "ingles": normalizar(nome), "nome": nome_de(b, f, grupo, nome)[0], "restam": numeros[0], "total": numeros[1],
                      "volta": r.get("recharge") if r.get("recharge") in VOLTA else "", "pontos": normalizar(nome) in EM_PONTOS})
    return lista


def de(b, f) -> list[dict]:
    """Os que cabem na tela."""
    return todos(b, f)[:MAIS]


def todos(b, f) -> list[dict]:
    """Os da ficha com o que já foi gasto aqui. Ficha exportada de novo volta a mandar."""
    usos = b.combate.usos_de(normalizar(f.nome), f.versao)
    return [r | {"restam": max(0, min(usos.get(r["cod"], r["restam"]), r["total"]))} for r in _da_ficha(b, f)]


def paginas(b, f) -> tuple[list[tuple[str, int]], list[str]]:
    """(o que dá para ler: nome e página, o que só tem o nome)."""
    ler, sem = {}, []
    raca = str((f.c.get("details") or {}).get("species") or "")
    if raca and (i := _pagina_do_tipo(b, f, "species", raca)) is not None:
        ler[i] = turno.curto(b.regras.entradas[i]["nome"])
    for grupo, t in _tracos(f):
        if grupo not in ("class", "subclass", "feats", "species"):
            continue
        nome, i = nome_de(b, f, grupo, t["name"])
        if i is not None:
            ler.setdefault(i, nome)
        elif grupo != "species" or not ler:  # os da raça estão na página dela
            sem.append(nome)
    return [(n, i) for i, n in ler.items()], list(dict.fromkeys(sem))


def que_voltam(b, f, curto: bool) -> tuple[list[dict], dict[int, int]]:
    """(habilidades, {nível: espaços}) que o descanso devolve agora."""
    gastos = [r for r in todos(b, f) if r["restam"] < r["total"] and (r["volta"] == "short" or r["volta"] and not curto)]
    classes = [c.get("name") for c in (f.c.get("details") or {}).get("classes") or [] if isinstance(c, dict)]
    espacos = {n: total for n, (restam, total) in b.painel_web.espacos_de(b, f).items() if restam < total}
    if curto:  # Magia de Pacto volta no descanso curto, e vai até o 5º nível; com duas classes, não dá para saber qual espaço é qual
        espacos = {n: total for n, total in espacos.items() if n <= 5} if classes == ["Warlock"] else {}
    return gastos, espacos
