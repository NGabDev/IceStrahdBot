import { useEffect, useRef } from "react";
import { Botao, ComCerteza, marcasDe, useMesa, Vida } from "./comum.jsx";
import Retrato from "./Retrato.jsx";

/** Todos do combate, já na ordem de jogar. Quem ainda não rolou fica no fim. */
export function participantes(estado) {
  const { combate: c, fichas } = estado;
  const lista = [
    ...c.jogadores.filter((j) => j.dentro).map((j) => {
      const f = fichas.find((x) => x.chave === j.chave);
      return { quem: `j:${j.chave}`, nome: j.nome, total: j.total, ca: f?.ca, resumo: f?.resumo, vidas: [j.pv], morte: j.morte, marcas: marcasDe(f, j, estado) };
    }),
    ...c.monstros.map((m) => ({
      quem: `m:${m.nome}`, nome: m.nome, total: m.total, ca: m.ca, monstro: m, vidas: m.pv_maximo ? m.pv.map((p) => [p, m.pv_maximo]) : [],
      marcas: m.marcas.map((x, n) => x && (m.marcas.length > 1 ? `${n + 1}º ${x}` : x)).filter(Boolean),
      caiu: !!m.pv_maximo && m.pv.every((p) => p === 0),
    })),
  ];
  const lugar = (p) => { const i = c.ordem.indexOf(p.quem); return i < 0 ? 999 : i; };
  return c.rolado ? lista.sort((a, b) => lugar(a) - lugar(b)) : lista;
}

const suave = () => (matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth");
const JUNTOS = 4; // até aqui, cada um do grupo aparece de pé e pode ser mirado; acima, um desenho só

/** Um passo da estrada: quem joga em que ordem. */
function Marco({ p, anterior }) {
  const { estado: { combate: c }, fazer, mirar } = useMesa(), vez = c.vez === p.quem, ref = useRef(null);
  const empate = !c.vez && anterior && p.total !== null && anterior.total === p.total;
  useEffect(() => { if (vez) ref.current.parentElement.scrollTo({ left: ref.current.offsetLeft - ref.current.parentElement.clientWidth / 2 + ref.current.clientWidth / 2, behavior: suave() }); }, [vez]);
  return (
    <li ref={ref} className={`${p.monstro ? "inimigo" : "heroi"} ${vez ? "agora" : ""} ${p.caiu ? "caiu" : ""}`} aria-current={vez || undefined}>
      <button type="button" className="marco" title={p.nome} onClick={() => mirar(p.quem)}><b title="Iniciativa">{p.total ?? "?"}</b><span>{p.nome}</span></button>
      {empate && <Botao className="empate" title={`Empate em ${p.total}: ${p.nome} joga antes`} aria-label={`${p.nome} joga antes de ${anterior.nome}`} acao={() => fazer("combate_empate", { quem: p.quem }, { quieto: true })}>‹ joga antes</Botao>}
    </li>
  );
}

function Carta({ p }) {
  const { estado: { combate: c }, ator, alvo, alvoN, mirar } = useMesa(), ref = useRef(null);
  const cabem = p.vidas.map(([pv]) => pv).join(" ").length <= 11; // no grupo grande, só as barrinhas
  const vez = c.vez === p.quem, mirado = alvo === p.quem, juntos = p.vidas.length > 1 && p.vidas.length <= JUNTOS ? p.vidas.length : 1;
  useEffect(() => { if (vez) ref.current.scrollIntoView({ block: "nearest", inline: "center", behavior: suave() }); }, [vez]);
  const clicar = (e) => { const n = e.target.closest?.("[data-n]")?.dataset.n; mirar(p.quem, n === undefined ? undefined : Number(n)); };
  return (
    <li ref={ref} className={`carta ${p.monstro ? "inimigo" : "heroi"} ${vez ? "vez" : ""} ${p.caiu ? "caiu" : ""} ${mirado ? "mirado" : ""} ${juntos > 1 ? `juntos j${juntos}` : ""}`}>
      <button type="button" className="abre" aria-pressed={mirado || ator === p.quem} title={p.marcas.join(", ") || undefined} onClick={clicar}>
        <span className="quadro">{juntos === 1 ? <Retrato de={p} /> : p.vidas.map(([pv], n) => <span key={n} data-n={n} title={`${n + 1}º: ${pv} PV`} className={`um ${pv === 0 ? "no-chao" : ""} ${mirado && n === alvoN ? "este" : ""}`}><Retrato de={p} /></span>)}</span>
        <span className="nome">{p.nome}</span>
        {p.vidas.length === 1 && <Vida pv={p.vidas[0][0]} max={p.vidas[0][1]} />}
        {p.vidas.length > 1 && <span className="grupinho" title="Vida de cada um">{p.vidas.map(([pv, max], n) => <Vida key={n} pv={pv} max={max} curta={!cabem} so={cabem} />)}</span>}
        {!p.vidas.length && <small>pôr PV e CA</small>}
        {p.caiu ? <small className="cond">fora de combate</small> : p.marcas.length > 0 && <small className="cond">{p.marcas.length > 2 ? `${p.marcas.length} condições` : p.marcas.join(", ")}</small>}
        {p.total === null && c.rolado && <small className="cond">falta rolar</small>}
      </button>
    </li>
  );
}

/** Fora do combate, a mesa inteira. No combate, a estrada com a ordem e, embaixo, quem joga de um lado e os monstros do outro. */
export default function Faixa() {
  const { estado, ator, fazer, mirar, preparar, preparando } = useMesa();
  const c = estado.combate;
  const pvDe = (f) => c.jogadores.find((j) => j.chave === f.chave)?.pv ?? f.pv; // o que ficou da última luta
  if (!c.aberto) return (
    <nav className="faixa" aria-label="Personagens">
      <ul className="gente">
        {estado.fichas.map((f) => (
          <li key={f.chave} className={`carta heroi ${ator === `j:${f.chave}` ? "vez" : ""}`}>
            <button type="button" className="abre" aria-pressed={ator === `j:${f.chave}`} onClick={() => mirar(`j:${f.chave}`)}>
              <span className="quadro"><Retrato de={f} /></span><span className="nome">{f.nome}</span><Vida pv={pvDe(f)[0]} max={pvDe(f)[1]} />
            </button>
          </li>
        ))}
      </ul>
    </nav>
  );
  const todos = participantes(estado);
  return (
    <nav className="faixa" aria-label="Combate">
      <div className="caminho">
        {c.vez && <p className="rodada">Rodada <b>{c.rodada}</b></p>}
        {c.rolado ? <ol className="estrada" aria-label="Ordem do combate">{todos.map((p, i) => <Marco key={p.quem} p={p} anterior={todos[i - 1]} />)}</ol> : <p className="estrada vazia">A ordem aparece aqui depois da iniciativa.</p>}
        <div className="pilha"><button type="button" className="mais" title="Monstros e jogadores" aria-label="Monstros e jogadores" aria-pressed={preparando} onClick={preparar}><b aria-hidden="true">+</b> <span>Monstros e jogadores</span></button>
          <ComCerteza className="fim" pergunta="Acabou mesmo?" rotulo="Encerrar combate" acao={() => fazer("combate_encerrar")}>Encerrar</ComCerteza></div>
      </div>
      <ul className="gente" aria-label="Quem está na luta">{[...todos.filter((p) => !p.monstro), ...todos.filter((p) => p.monstro)].map((p) => <Carta key={p.quem} p={p} />)}</ul>
    </nav>
  );
}
