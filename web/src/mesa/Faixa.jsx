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

function Carta({ p, anterior }) {
  const { estado: { combate: c }, fazer, ator, alvo, mirar } = useMesa();
  const cabem = p.vidas.map(([pv]) => pv).join(" ").length <= 11; // no grupo grande, só as barrinhas
  const vez = c.vez === p.quem, empate = !c.vez && anterior && p.total !== null && anterior.total === p.total, ref = useRef(null);
  useEffect(() => { if (vez) ref.current.scrollIntoView({ block: "nearest", inline: "center", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); }, [vez]);
  return (
    <li ref={ref} className={`carta ${p.monstro ? "inimigo" : "heroi"} ${vez ? "vez" : ""} ${p.caiu ? "caiu" : ""} ${alvo === p.quem ? "mirado" : ""}`} aria-current={vez || undefined}>
      <button type="button" className="abre" aria-pressed={alvo === p.quem || ator === p.quem} title={p.marcas.join(", ") || undefined} onClick={() => mirar(p.quem)}>
        <span className="quadro"><Retrato de={p} />{c.rolado && <b className="ini" title="Iniciativa">{p.total ?? "?"}</b>}{alvo === p.quem && <span className="selo">alvo</span>}</span>
        <span className="nome">{p.nome}</span>
        {p.vidas.length === 1 && <Vida pv={p.vidas[0][0]} max={p.vidas[0][1]} />}
        {p.vidas.length > 1 && <span className="grupinho" title="Vida de cada um">{p.vidas.map(([pv, max], n) => <Vida key={n} pv={pv} max={max} curta={!cabem} so={cabem} />)}</span>}
        {!p.vidas.length && <small>pôr PV e CA</small>}
        {p.caiu ? <small className="cond">fora de combate</small> : p.marcas.length > 0 && <small className="cond">{p.marcas.length > 2 ? `${p.marcas.length} condições` : p.marcas.join(", ")}</small>}
        {p.total === null && c.rolado && <small className="cond">falta rolar</small>}
      </button>
      {empate && <Botao className="empate" title={`Empate em ${p.total}: ${p.nome} joga antes`} aria-label={`${p.nome} joga antes de ${anterior.nome}`} acao={() => fazer("combate_empate", { quem: p.quem }, { quieto: true })}>‹ joga antes</Botao>}
    </li>
  );
}

/** Fora do combate, a mesa inteira. No combate, a ordem de jogar. */
export default function Faixa() {
  const { estado, ator, fazer, mirar, preparar, preparando } = useMesa();
  const c = estado.combate;
  const pvDe = (f) => c.jogadores.find((j) => j.chave === f.chave)?.pv ?? f.pv; // o que ficou da última luta
  if (!c.aberto) return (
    <nav className="faixa" aria-label="Personagens">
      <ul>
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
  const todos = participantes(estado), Lista = c.rolado ? "ol" : "ul";
  return (
    <nav className="faixa" aria-label="Ordem do combate">
      {c.vez && <p className="rodada"><span>Rodada</span><b>{c.rodada}</b></p>}
      <Lista>{todos.map((p, i) => <Carta key={p.quem} p={p} anterior={c.rolado ? todos[i - 1] : null} />)}</Lista>
      <div className="pilha"><button type="button" className="mais" title="Monstros e jogadores" aria-label="Monstros e jogadores" aria-pressed={preparando} onClick={preparar}><b aria-hidden="true">+</b><span>Monstros e jogadores</span></button>
        <ComCerteza className="fim" pergunta="Acabou mesmo?" rotulo="Encerrar combate" acao={() => fazer("combate_encerrar")}>Encerrar</ComCerteza></div>
    </nav>
  );
}
