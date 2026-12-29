import { useEffect, useState } from "react";
import { Botao, Dado, pedir, semEmoji, Texto, useMesa } from "./comum.jsx";
import { participantes } from "./Faixa.jsx";

/** "8 de corte → **4** (metade: resistente a…)" vira "8 de corte, metade por resistência". O texto inteiro fica no livro. */
const MOTIVOS = [["imune", "imune"], ["metade: petrificado", "metade por estar petrificado"], ["metade", "metade por resistência"], ["dobro", "dobro por vulnerabilidade"], ["confira", "há defesa a conferir no livro"]];
const porQue = (l) => {
  if (l.startsWith("⚠️ Sem tipo de dano")) return "sem tipo, a defesa não contou";
  const m = /^(\d+ de .+?) → \*\*\d+\*\* \((.+)\)$/.exec(l);
  return m && [m[1], ...m[2].split("; ").map((p) => MOTIVOS.find(([c]) => p.startsWith(c))?.[1]).filter(Boolean)].join(", ");
};

/** O número que importa do último resultado, grande, como no dado em cima da mesa. */
function Placar({ c, abrir }) {
  if (!c) return <button type="button" className="placar" onClick={abrir}><span>Nada rolado ainda</span><small>Abrir o livro de regras <kbd>/</kbd></small></button>;
  const m = c.r?.mensagens[0], texto = c.erro ?? m?.texto ?? "", ataques = texto.split(/^(?=\*\*Ataque: )/m).slice(1);
  const total = ataques.length > 1 ? null : /^(?:# |\*\*(?:Ataque|Dano|Cura|PV temporários): |\*\*)(-?\d+)/m.exec(texto)?.[1];
  const linhas = texto.split("\n").filter((l) => l.trim() && !l.startsWith("# "));
  const conta = ataques.length > 1 // vários de uma vez: nenhum número sozinho resume
    ? ataques.map((a) => `${/-?\d+/.exec(a)[0]}${a.includes("CRÍTICO") ? " crítico" : ""} (${/\*\*Dano: (.+?)\*\*/.exec(a)?.[1] ?? "sem dano"})`).join(" · ")
    : [...linhas.map(porQue).filter(Boolean), (linhas.find((l) => /^(\*\*Dano|PV): /.test(l)) ?? linhas[0])?.replace(/^-# /, "").slice(0, 110)].join(" · ");
  return (
    <button type="button" className={`placar ${c.erro ? "ruim" : ""}`} aria-live="polite" onClick={abrir} title="Ver tudo">
      {total && <b key={c.id}>{total}</b>}
      <span className="md">{m?.titulo && <strong>{semEmoji(m.titulo)}</strong>}<Texto>{conta}</Texto></span>
    </button>
  );
}

/** A beirada da mesa: dados, último resultado e o próximo turno. */
export default function Barra({ comTurno, ultimo, abrirLivro, passar }) {
  const { estado, canal, fazer } = useMesa(), c = estado.combate;
  const [dados, setDados] = useState(""), [velho, setVelho] = useState(null);
  useEffect(() => { pedir("historico", { filtros: { quantos: 1 } }).then(([e]) => e && setVelho({ id: 0, r: { mensagens: [e] } }), () => {}); }, []); // página recarregada: a última rolagem continua à vista
  const ordem = participantes(estado).filter((p) => p.total !== null), onde = ordem.findIndex((p) => p.quem === c.vez);
  const depois = [...ordem.slice(onde + 1), ...ordem.slice(0, Math.max(0, onde))].find((p) => !p.caiu);
  useEffect(() => {
    const atalho = (e) => {
      if (e.ctrlKey || e.altKey || e.metaKey || document.querySelector("dialog[open]") || e.target.matches("input,select,textarea")) return;
      if (e.key === "n") return document.getElementById("proximo")?.click();
      if (e.key === "r") { e.preventDefault(); document.getElementById("dados").focus(); }
      if (e.key === "/") { e.preventDefault(); abrirLivro(true); }
    };
    addEventListener("keydown", atalho);
    return () => removeEventListener("keydown", atalho);
  }, [abrirLivro]);
  return (
    <footer className="barra">
      <form className="dados" autoComplete="off" onSubmit={(e) => { e.preventDefault(); if (dados.trim()) fazer("rolar", { dados }); }}>
        <div className="rapidos">{[4, 6, 8, 10, 12, 20, 100].map((n) => <Botao key={n} aria-label={`Rolar d${n}`} title={`Rolar d${n}`} acao={() => fazer("rolar", { dados: `1d${n}` })}><Dado lados={n} /></Botao>)}</div>
        <div className="junto"><input id="dados" aria-label="Rolar dados" maxLength={200} placeholder="2d6+3" value={dados} onChange={(e) => setDados(e.target.value)} /><button>Rolar <kbd>r</kbd></button></div>
      </form>
      <Placar c={ultimo ?? velho} abrir={() => abrirLivro()} />
      {comTurno && c.rolado && ordem.length > 0 && (
        <div className="turno">
          <div className="botoes">
            {c.desfazer && <Botao title={`Desfazer: ${c.desfazer}`} acao={() => fazer("combate_desfazer")}>Desfazer <small>{c.desfazer}</small></Botao>}
            {c.vez && <Botao acao={() => passar(-1)} disabled={c.rodada === 1 && !ordem.slice(0, onde).some((p) => !p.caiu)}>Voltar turno</Botao>}
          </div>
          <Botao className="cheio proximo" id="proximo" title={canal ? "A mesa vê no Discord de quem é a vez" : "Só você vê. Para avisar a mesa, escolha um canal no topo"} acao={() => passar(1)}>
            <span>{c.vez ? "Próximo turno" : "Começar o combate"} <kbd>n</kbd></span>
            <small>{c.vez ? depois && depois.nome : c.empates.length ? `Empate: ${c.empates.map((e) => e.join(" e ")).join("; ")}` : ordem[0].nome}</small>
          </Botao>
        </div>
      )}
    </footer>
  );
}
