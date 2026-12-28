import { createContext, Fragment, useContext, useEffect, useRef, useState } from "react";

export const Mesa = createContext(null);
export const useMesa = () => useContext(Mesa);

export const sinal = (n) => (n < 0 ? "−" : "+") + Math.abs(n);
export const guardar = (k, v) => { try { localStorage.setItem(k, v); } catch { /* sem memória, a tela funciona igual */ } };
export const lembrar = (k) => { try { return localStorage.getItem(k) || ""; } catch { return ""; } };

export async function pedir(rota, { filtros = {}, corpo } = {}) {
  let r;
  try {
    r = await fetch(`/api?${new URLSearchParams({ rota, ...filtros })}`, corpo && {
      method: "POST", headers: { "X-Painel": "1", "Content-Type": "application/json" }, body: JSON.stringify(corpo),
    });
  } catch {
    throw new Error("Sem conexão com o servidor. Confira a internet; a página tenta de novo sozinha.");
  }
  const d = await r.json().catch(() => ({ erro: "O servidor respondeu algo que não entendi." }));
  if (!r.ok) throw Object.assign(new Error(d.erro), { codigo: r.status });
  return d;
}

// --- texto do Discord: entra sempre como texto, nunca como HTML ----------------
function trecho(t) {
  const regra = /\*\*(.+?)\*\*|__(.+?)__|`([^`]+)`|\[([^\]]+)\]\(<?(https:\/\/[^)>\s]+)>?\)|\*([^*\s][^*]*)\*/g;
  const saida = [];
  let fim = 0;
  for (const m of t.matchAll(regra)) {
    saida.push(t.slice(fim, m.index));
    if (m[1]) saida.push(<b>{trecho(m[1])}</b>);
    else if (m[2]) saida.push(<strong className="sub">{trecho(m[2])}</strong>);
    else if (m[3]) saida.push(<code>{m[3]}</code>);
    else if (m[4]) saida.push(<a href={m[5]} target="_blank" rel="noopener noreferrer">{m[4]}</a>);
    else saida.push(<em>{m[6]}</em>);
    fim = m.index + m[0].length;
  }
  return [...saida, t.slice(fim)].map((p, i) => <Fragment key={i}>{p}</Fragment>);
}

function linha(l) {
  if (l.startsWith("-# ")) return <p className="miudo">{trecho(l.slice(3))}</p>;
  if (l.startsWith("# ")) return <p className="grande">{trecho(l.slice(2))}</p>;
  if (/^#+ /.test(l)) return <p><b>{trecho(l.replace(/^#+ /, ""))}</b></p>;
  if (l.startsWith("> ")) return <blockquote>{trecho(l.slice(2))}</blockquote>;
  if (/^[-•] /.test(l)) return <p className="item">{trecho(l.slice(2))}</p>;
  return <p>{trecho(l)}</p>;
}
export const Texto = ({ children }) => (children || "").split("\n").filter((l) => l.trim()).map((l, i) => <Fragment key={i}>{linha(l)}</Fragment>);
export const Campos = ({ de }) => de.campos.map(([nome, valor], i) => <div className="campo" key={i}><h4>{nome}</h4><Texto>{valor}</Texto></div>);

// --- peças ----------------------------------------------------------------------
/** Botão que espera a ação terminar antes de aceitar outro clique. */
export function Botao({ acao, disabled, children, ...resto }) {
  const [indo, setIndo] = useState(false);
  const clicar = async () => {
    if (indo) return;
    setIndo(true);
    try { await acao(); } finally { setIndo(false); }
  };
  return <button type="button" disabled={disabled || indo} onClick={clicar} {...resto}>{children}</button>;
}

/** Botão que pede um segundo clique antes de fazer algo que não se desfaz sozinho. */
export function ComCerteza({ pergunta, acao, children }) {
  const [armado, setArmado] = useState(false);
  useEffect(() => {
    if (!armado) return;
    const relogio = setTimeout(() => setArmado(false), 4000);
    return () => clearTimeout(relogio);
  }, [armado]);
  return <Botao className={armado ? "armado" : ""} acao={async () => { setArmado(!armado); if (armado) await acao(); }}>{armado ? pergunta : children}</Botao>;
}

/** Um de vários: opcoes é [[valor, nome, bloqueado]]. */
export const Grupo = ({ rotulo, opcoes, valor, mudar }) => (
  <div className="grupo" role="group" aria-label={rotulo}>
    {opcoes.map(([v, nome, bloqueado]) => <button key={v} type="button" disabled={!!bloqueado} aria-pressed={v === valor} onClick={() => mudar(v)}>{nome}</button>)}
  </div>
);
export const VANTAGENS = [[0, "Normal"], [1, "Vantagem"], [-1, "Desvantagem"]];

/** Campo gravado ao sair dele. Enquanto se digita, o que chega do servidor não troca o texto. */
export function Gravavel({ valor, gravar, numero, area, ...resto }) {
  const [texto, setTexto] = useState(null);
  const sair = async () => {
    if (texto === null) return;
    const novo = !numero ? texto : texto.trim() === "" ? null : Number(texto);
    if (novo !== (valor ?? (numero ? null : ""))) await gravar(novo);
    setTexto(null); // recusado ou não, volta a mostrar o que está gravado
  };
  const props = { value: texto ?? valor ?? "", onChange: (e) => setTexto(e.target.value), onBlur: sair, ...resto };
  return area ? <textarea {...props} /> : <input type={numero ? "number" : "text"} onKeyDown={(e) => { if (e.key === "Enter") e.currentTarget.blur(); }} {...props} />;
}

/** Busca enquanto se digita: espera uma pausa e descarta resposta atrasada. */
export function useBusca(texto, buscar, ms = 180) {
  const { erro } = useMesa();
  const [achados, setAchados] = useState(null);
  const atual = useRef(buscar);
  atual.current = buscar;
  useEffect(() => {
    let vale = true;
    if (!texto.trim()) { setAchados(null); return; }
    const relogio = setTimeout(() => atual.current(texto).then((r) => vale && setAchados(r), (e) => vale && erro(e)), ms);
    return () => { vale = false; clearTimeout(relogio); };
  }, [texto, ms]);
  return [achados, setAchados];
}
