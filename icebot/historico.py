"""Histórico da mesa: uma linha JSON por rolagem, análise, consulta ou troca de ficha. Fica só neste PC."""
import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

TIPOS = {"rolagem": "🎲 Rolagens", "analise": "🔎 Análises", "ficha": "📜 Fichas", "consulta": "📖 Consultas",
         "mestre": "🧛 Mestre"}
CAMPOS = {"quando", "tipo", "usuario", "nome", "ficha", "titulo", "texto"}
log = logging.getLogger("icestrahdbot")
BRASILIA = timezone(timedelta(hours=-3))  # o servidor da nuvem marca UTC


class Historico:
    def __init__(self, arq: Path):
        self.arq = Path(arq)

    def registrar(self, tipo: str, titulo: str, texto: str = "", *, usuario=None, nome: str = "", ficha: str = "",
                  secreto: bool = False, origem: str = "bot", quando: str = "") -> None:
        linha = {"quando": quando or datetime.now().isoformat(timespec="seconds"), "tipo": tipo, "usuario": usuario,
                 "nome": nome, "ficha": ficha, "titulo": titulo, "texto": texto[:4000], "secreto": secreto,
                 "origem": origem}
        try:
            self.arq.parent.mkdir(parents=True, exist_ok=True)
            with self.arq.open("a+b") as f:
                if f.tell():  # se a última gravação foi cortada, não emenda nela
                    f.seek(-1, 2)
                    if f.read(1) != b"\n":
                        f.write(b"\n")
                f.write((json.dumps(linha, ensure_ascii=False) + "\n").encode("utf-8"))
        except OSError:  # disco cheio ou arquivo aberto não pode estragar a rolagem
            log.exception("Não consegui gravar o histórico")

    def ler(self, quantos: int = 15, *, usuario=None, ficha: str = "", tipo: str = "") -> list[dict]:
        """Do mais novo para o mais velho. Linha estragada é ignorada."""
        if not self.arq.exists():
            return []
        achados = []
        for bruta in self.arq.read_text("utf-8", errors="replace").splitlines():
            try:
                e = json.loads(bruta)
                if not CAMPOS <= e.keys():
                    continue
                if ((usuario is None or str(e["usuario"]) == str(usuario)) and (not ficha or e["ficha"] == ficha)
                        and (not tipo or e["tipo"] == tipo)):
                    achados.append(e)
            except (ValueError, AttributeError):
                continue
        return sorted(reversed(achados), key=lambda e: str(e["quando"]), reverse=True)[:quantos]
