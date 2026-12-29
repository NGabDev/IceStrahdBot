import { createContext, Fragment, useCallback, useContext, useEffect, useRef, useState } from "react";

export const Mesa = createContext(null);
export const useMesa = () => useContext(Mesa);

export const semAcento = (t) => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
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

// --- rascunhos --------------------------------------------------------------------
/** O que está pela metade (texto digitado, aba, ataque do turno) espera aqui quando sai da tela, e volta junto com ela. Recarregar a página esvazia. */
const rascunhos = new Map();
export const turnoDe = (c) => `${c.rodada}|${c.vez}`;
export const lerRascunho = (chave) => rascunhos.get(chave);
export const porRascunho = (chave, valor) => rascunhos.set(chave, valor);
export const largarRascunho = (chave) => rascunhos.delete(chave);
/** O combate acabou: a próxima luta não herda nada. */
export const esquecerLuta = () => { for (const k of [...rascunhos.keys()]) if (k.startsWith("luta|")) rascunhos.delete(k); };
export const renomearRascunhos = (de, para) => { for (const [k, v] of [...rascunhos]) { const novo = k.split("|").map((p) => (p === de ? para : p)).join("|"); if (novo !== k) { rascunhos.delete(k); rascunhos.set(novo, v); } } };
/** Como o useState, mas guardado pela chave. Chave com o turno dentro começa de novo a cada turno. */
export function useRascunho(chave, inicial) {
  const [, redesenhar] = useState(0);
  const agora = () => (rascunhos.has(chave) ? rascunhos.get(chave) : inicial);
  return [agora(), (v) => { rascunhos.set(chave, typeof v === "function" ? v(agora()) : v); redesenhar((n) => n + 1); }];
}

// --- texto do Discord: entra sempre como texto, nunca como HTML ----------------
/** Os emojis são do Discord. Na tela, quem desenha é a xilogravura. */
export const semEmoji = (t) => (t || "").replace(/[\p{Extended_Pictographic}\uFE0F]+ ?/gu, "");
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
  if (l.startsWith("**Ataque: ")) return <p className="acerto">{trecho(l)}</p>;
  if (l.startsWith("# ")) return <p className="grande">{trecho(l.slice(2))}</p>;
  if (/^#+ /.test(l)) return <p><b>{trecho(l.replace(/^#+ /, ""))}</b></p>;
  if (l.startsWith("> ")) return <blockquote>{trecho(l.slice(2))}</blockquote>;
  if (/^[-•] /.test(l)) return <p className="item">{trecho(l.slice(2))}</p>;
  return <p>{trecho(l)}</p>;
}
export const Texto = ({ children }) => semEmoji(children).split("\n").filter((l) => l.trim()).map((l, i) => <Fragment key={i}>{linha(l)}</Fragment>);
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
export function ComCerteza({ pergunta, acao, children, className = "", rotulo, ...resto }) {
  const [armado, setArmado] = useState(false), quando = useRef(0);
  useEffect(() => {
    if (!armado) return;
    const relogio = setTimeout(() => setArmado(false), 8000);
    return () => clearTimeout(relogio);
  }, [armado]);
  return <Botao {...resto} className={`${className} ${armado ? "armado" : ""}`} aria-label={armado ? undefined : rotulo} acao={async () => {
    if (armado && Date.now() - quando.current < 500) return; // clique duplo não é resposta
    quando.current = Date.now();
    setArmado(!armado);
    if (armado) await acao();
  }}>{armado ? pergunta : children}</Botao>;
}

/** " (9 rodadas)". Sem prazo, nada. */
export const prazoDito = (p) => (p == null ? "" : p ? ` (${p} rodada${p > 1 ? "s" : ""})` : " (acabou?)");

/** Condições da ficha e as postas neste combate, sem repetir. A concentração vem antes: é a que pede uma ação. */
export const marcasDe = (f, luta, estado) => [...new Set([...(luta?.concentra ? [luta.concentra.cds.length ? `CD ${luta.concentra.cds[0]}: concentração` : `concentra: ${luta.concentra.magia}`] : []),
  ...(luta?.temp ? [`+${luta.temp} PV temporários`] : []), ...(f?.condicoes ?? []), ...Object.entries(luta?.condicoes || {}).map(([k, n]) => estado.condicoes.find((c) => c.chave === k).nome + (k === "exhaustion" ? ` ${n}` : "") + prazoDito(luta.prazos?.[k]))])];

export const Escudo = ({ ca }) => (
  <span className="escudo" title="Classe de Armadura"><svg viewBox="0 0 40 46" aria-hidden="true"><path d="M20 2 37 7v15c0 11-7 18-17 22C10 40 3 33 3 22V7Z" /></svg><span className="some">CA </span><b>{ca ?? "?"}</b></span>
);
/** Barra de vida. O número vem sempre escrito: a cor sozinha não diz nada. */
export const Vida = ({ pv, max, numero, curta, so }) => (
  <span className={`pv ${pv === 0 ? "zero" : pv * 2 <= max ? "ferido" : ""}`}>
    {numero > 0 && <i>{numero}º</i>}
    <span className="barra"><span style={{ width: `${max ? Math.min(100, (100 * pv) / max) : 0}%` }} /></span>
    <span className={curta ? "some" : "nums"}>{pv}{!so && `/${max}`}</span>
  </span>
);
const FORMAS = { 4: "20,4 37,35 3,35", 6: "6,6 34,6 34,34 6,34", 8: "20,2 36,20 20,38 4,20", 10: "20,3 37,17 31,31 20,37 9,31 3,17", 12: "20,3 36,14 30,34 10,34 4,14", 20: "20,2 36,11 36,29 20,38 4,29 4,11", 100: "20,2 32,7 38,20 32,33 20,38 8,33 2,20 8,7" };
export const Dado = ({ lados }) => <svg className="dado" viewBox="0 0 40 40" aria-hidden="true"><polygon points={FORMAS[lados]} /><text x="20" y={lados === 4 ? 30 : 26}>{lados}</text></svg>;

export const Abas = ({ nomes, atual, mudar, rotulo = "Partes da ficha" }) => (
  <nav className="abas" aria-label={rotulo}>{nomes.map((n) => <button key={n} type="button" aria-current={n === atual} onClick={() => mudar(n)}>{n}</button>)}</nav>
);

/** Um de vários: opcoes é [[valor, nome, bloqueado]]. */
export const Grupo = ({ rotulo, opcoes, valor, mudar }) => (
  <div className="grupo" role="group" aria-label={rotulo}>
    {opcoes.map(([v, nome, bloqueado]) => <button key={v} type="button" disabled={!!bloqueado} aria-pressed={v === valor} onClick={() => mudar(v)}>{nome}</button>)}
  </div>
);
/** Qual dos ataques do turno vem agora. Com qual === total, já fez todos. */
export const AtaqueDoTurno = ({ total, qual, mudar, mais }) => (
  <div>
    <label>Ataque do turno</label>
    <div className="grupo">
      <Grupo rotulo="Ataque do turno" opcoes={Array.from({ length: total }, (_, k) => [k, `${k + 1}º${k < qual ? " feito" : ""}`])} valor={qual} mudar={mudar} />
      {mais && total < 9 && <button type="button" aria-label="Mais um ataque neste turno" title="Mais um ataque neste turno: segunda arma leve, magia, surto" onClick={mais}>+1</button>}
    </div>
  </div>
);
export const VANTAGENS = [[0, "Normal"], [1, "Vantagem"], [-1, "Desvantagem"]];

/** Campo gravado ao sair dele. Enquanto se digita, o que chega do servidor não troca o texto. */
export function Gravavel({ valor, gravar, numero, area, ...resto }) {
  const [texto, setTexto] = useState(null), [falha, setFalha] = useState("");
  const sair = async () => {
    if (texto === null) return;
    const novo = !numero ? texto : texto.trim() === "" ? null : Number(texto);
    if (novo !== (valor ?? (numero ? null : ""))) {
      let recusado = "";
      await gravar(novo, (m) => { recusado = m; });
      setFalha(recusado);
      if (recusado) return; // fica o que foi digitado, para corrigir
    } else setFalha("");
    setTexto(null);
  };
  const props = { value: texto ?? valor ?? "", onChange: (e) => setTexto(e.target.value), onBlur: sair, ...resto };
  const campo = area ? <textarea {...props} /> : <input type={numero ? "number" : "text"} onKeyDown={(e) => { if (e.key === "Enter") e.currentTarget.blur(); }} {...props} />;
  return <>{campo}{falha && <small role="alert" className="falhou">{falha}</small>}</>;
}

/** A ficha de um monstro do combate, relida a cada mudança do estado, e as duas formas de mexer nela. */
export function useMonstro(nome) {
  const { estado, fazer, erro, renomear } = useMesa();
  const [f, setF] = useState(null);
  const [salvo, setSalvo] = useState(false);
  const reler = useCallback(async () => {
    try {
      setF(await pedir("monstro", { filtros: { nome } }));
    } catch (e) { erro(e); }
  }, [nome, erro]);
  useEffect(() => { reler(); }, [reler, estado]);
  useEffect(() => {
    if (!salvo) return;
    const relogio = setTimeout(() => setSalvo(false), 2500);
    return () => clearTimeout(relogio);
  }, [salvo]);
  const usar = async (comando, campos, para = "", falhou) => {
    const r = await fazer(comando, { qual: nome, ...campos }, { para, falhou });
    if (r) await reler();
    return r;
  };
  const gravar = async (mudancas, falhou) => {
    const r = await fazer("monstro_editar", { qual: nome, ...mudancas }, { quieto: true, para: "", falhou, depois: () => { if (mudancas.nome) renomear(nome, mudancas.nome.trim()); } });
    if (r && !mudancas.nome) { await reler(); setSalvo(true); }
    return r;
  };
  return { f, usar, gravar, salvo };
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
