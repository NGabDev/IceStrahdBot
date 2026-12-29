"""Copia os dados da mesa do PC para o banco online e confere. Uso: python ferramentas/copiar_mesa.py [--guardar pasta]

Nada é apagado no PC, e o que já está no banco nunca é trocado. Com --guardar, baixa uma cópia do que está no banco.
"""
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
ENDERECO = "https://ice-strahd-bot.vercel.app/api?copia"


def juntar(raiz: Path, guild: str) -> dict:
    caminhos = [*sorted((raiz / "fichas").glob("*.json")), *sorted((raiz / "fichas/versoes").glob("*/*.json")),
                *(p for n in ("vinculos", "links", "combate", "monstros_da_mesa", "sessoes", "sala") if (p := raiz / f"dados/{n}.json").exists())]
    arquivos = {p.relative_to(raiz).as_posix(): p.read_text("utf-8") for p in caminhos}
    historico, arq = [], raiz / "dados/historico.jsonl"
    for linha in arq.read_text("utf-8", errors="replace").splitlines() if arq.exists() else ():
        try:
            historico.append(json.loads(linha))
        except ValueError:
            continue
    return {"arquivos": arquivos | {"config.json": json.dumps({"guild_id": guild})}, "historico": historico}


def main() -> None:
    from dotenv import dotenv_values
    from icebot.nuvem import chave_da_copia
    env = dotenv_values(RAIZ / ".env", encoding="utf-8-sig")
    daqui = juntar(RAIZ, env["GUILD_ID"].strip())
    guardar = Path(sys.argv[2]) if sys.argv[1:2] == ["--guardar"] else None
    corpo = json.dumps({"arquivos": {}, "historico": []} if guardar else daqui, ensure_ascii=False).encode()
    pedido = urllib.request.Request(ENDERECO, corpo, {"Content-Type": "application/json", **chave_da_copia(env["DISCORD_TOKEN"].strip(), corpo)})
    try:
        with urllib.request.urlopen(pedido, timeout=60) as r:
            la = json.loads(r.read())
    except urllib.error.HTTPError as erro:
        sys.exit(f"Não copiou ({erro.code}): {json.loads(erro.read() or b'{}').get('erro', 'sem explicação')}")
    if guardar:
        for caminho, texto in la["arquivos"].items():
            (guardar / caminho).parent.mkdir(parents=True, exist_ok=True)
            (guardar / caminho).write_text(texto, "utf-8")
        (guardar / "historico.jsonl").write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in la["historico"]), "utf-8")
        print(f"Guardei {len(la['arquivos'])} arquivos e {len(la['historico'])} linhas de histórico em {guardar}")
        return
    iguais = sum(la["arquivos"].get(c) == t for c, t in daqui["arquivos"].items())
    print(f"Novos no banco: {la['novos']}. Iguais aos do PC: {iguais} de {len(daqui['arquivos'])}. "
          f"Histórico: {len(la['historico'])} linhas no banco, {len(daqui['historico'])} no PC, "
          f"{'iguais' if la['historico'] == daqui['historico'] else 'diferentes'}.")


if __name__ == "__main__":
    main()
