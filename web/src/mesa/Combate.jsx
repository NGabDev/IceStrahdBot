import { useEffect, useState } from "react";
import { Botao, ComCerteza, Escudo, marcasDe, Vida, useMesa } from "./comum.jsx";

/** Todos do combate, já na ordem de jogar. Quem ainda não rolou fica no fim. */
export function participantes(estado) {
  const { combate: c, fichas } = estado;
  const lista = [
    ...c.jogadores.filter((j) => j.dentro).map((j) => {
      const f = fichas.find((x) => x.chave === j.chave);
      return { quem: `j:${j.chave}`, nome: j.nome, total: j.total, ca: f?.ca, vidas: [j.pv], marcas: marcasDe(f, j, estado) };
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

function Participante({ p, anterior, c }) {
  const { fazer, abrir, aberto } = useMesa();
  const vez = c.vez === p.quem, empate = anterior && p.total !== null && anterior.total === p.total;
  return (
    <li className={`quem ${vez ? "vez" : ""} ${p.caiu ? "caiu" : ""} ${p.monstro ? "inimigo" : ""}`} aria-current={vez || undefined}>
      <span className="total"><b title="Iniciativa">{p.total ?? "–"}</b>
        {empate && <Botao className="icone" title={`Empate em ${p.total}: ${p.nome} joga antes`} aria-label={`${p.nome} joga antes de ${anterior.nome}`} acao={() => fazer("combate_empate", { quem: p.quem }, { quieto: true })}>▲</Botao>}
      </span>
      <button type="button" className="abre" aria-pressed={aberto === p.quem} onClick={() => abrir(p.quem)}>
        <span className="nome">{p.nome}</span>
        {p.monstro && p.monstro.pv_maximo && !p.nome.toLowerCase().includes(p.monstro.de.toLowerCase()) && <small>{p.monstro.de}</small>}
        {p.vidas.map(([pv, max], n) => <Vida key={n} pv={pv} max={max} numero={p.vidas.length > 1 ? n + 1 : 0} />)}
        {p.marcas.map((m) => <small className="cond" key={m}>{m}</small>)}
        {p.caiu && <small className="cond">fora de combate: perde a vez</small>}
        {p.monstro && !p.monstro.pv_maximo && <small>sem ficha: clique para pôr PV e CA</small>}
        {p.total === null && c.rolado && <small>falta rolar</small>}
      </button>
      {p.ca != null && <Escudo ca={p.ca} />}
      <span className="acoes">
        {c.vez && !vez && p.total !== null && <Botao className="icone" title={`Dar a vez a ${p.nome}`} aria-label={`Dar a vez a ${p.nome}`} acao={async () => { if (await fazer("combate_vez", { para: p.quem }, { quieto: true })) abrir(p.quem); }}>▶</Botao>}
        {p.monstro && <ComCerteza className="icone" title={`Tirar ${p.nome} do combate`} rotulo={`Tirar ${p.nome} do combate`} pergunta="Tirar?" acao={() => fazer("monstro_remover", { qual: p.nome })}>✕</ComCerteza>}
      </span>
    </li>
  );
}

function Montado({ c }) {
  const { estado, fazer } = useMesa();
  const [lista, setLista] = useState(!c.rolado);
  const [indo, setIndo] = useState("");
  useEffect(() => setLista(!c.rolado), [c.rolado]);
  const todos = participantes(estado), falta = todos.some((t) => t.total === null);
  const visiveis = todos.filter((t) => c.rolado || t.monstro); // antes de rolar, os jogadores já estão na lista de marcar
  const Lista = c.rolado ? "ol" : "ul";
  const trocar = async (chave, entra) => {
    setIndo(chave);
    await fazer("combate_jogadores", { quais: c.jogadores.filter((j) => (j.chave === chave ? entra : j.dentro)).map((j) => j.chave) });
    setIndo("");
  };
  const jogadores = (
    <details className="jogadores" open={lista} onToggle={(e) => setLista(e.currentTarget.open)}>
      <summary>Jogadores no combate: {c.jogadores.filter((j) => j.dentro).length} de {c.jogadores.length}</summary>
      {c.jogadores.map((j) => (
        <label key={j.chave} className="marca"><input type="checkbox" checked={indo === j.chave ? !j.dentro : j.dentro} disabled={!!indo} onChange={(e) => trocar(j.chave, e.target.checked)} />{j.nome}</label>
      ))}
    </details>
  );
  return (
    <>
      {!c.rolado && jogadores}
      {visiveis.length > 0 && <Lista className="ordem">{visiveis.map((p, i) => <Participante key={p.quem} p={p} anterior={visiveis[i - 1]} c={c} />)}</Lista>}
      {!todos.length && <p className="dica">Marque quem entra ou adicione monstros.</p>}
      <div className="botoes">
        <Botao className={falta || !c.rolado ? "principal" : ""} disabled={!todos.length} acao={() => fazer("combate_rolar")}>
          {!c.rolado ? "Rolar iniciativa" : falta ? "Rolar quem falta" : "Mostrar a ordem"}
        </Botao>
        <ComCerteza className="firme" pergunta="Encerrar?" acao={() => fazer("combate_encerrar")}>Encerrar</ComCerteza>
        {c.desfazer && <Botao title={`Desfazer: ${c.desfazer}`} acao={() => fazer("combate_desfazer")}>Desfazer</Botao>}
      </div>
      {c.desfazer && <p className="dica">Última mudança: {c.desfazer}.</p>}
      {c.rolado && jogadores}
    </>
  );
}

export default function Combate() {
  const { estado: { combate }, fazer } = useMesa();
  const [novos, setNovos] = useState("");
  const [falha, setFalha] = useState("");
  const [indo, setIndo] = useState(false);
  const adicionar = async (e) => {
    e.preventDefault();
    if (!novos.trim() || indo) return;
    setIndo(true);
    setFalha("");
    if (await fazer("monstro_adicionar", { quais: novos }, { falhou: setFalha })) setNovos("");
    setIndo(false);
  };
  return (
    <section className="combate" aria-labelledby="t-combate">
      <h2 id="t-combate">Combate</h2>
      {combate.aberto ? <Montado c={combate} /> : (
        <div className="vazio">
          <ol className="passos">
            <li>Monte o combate e escolha quem entra.</li>
            <li>Adicione os monstros e role a iniciativa.</li>
            <li>Passe os turnos: a ficha de quem joga abre sozinha.</li>
          </ol>
          <div className="botoes">
            <Botao className="principal" acao={() => fazer("combate_montar")}>Montar combate</Botao>
            <Botao title="Rolagem avulsa: não monta um combate" acao={() => fazer("iniciativa", { quem: "todos", vantagem: 0 })}>Só rolar a iniciativa dos jogadores</Botao>
          </div>
        </div>
      )}
      <form autoComplete="off" onSubmit={adicionar}>
        <label htmlFor="monstros">Adicionar monstros</label>
        <div className="junto">
          <input id="monstros" maxLength={1000} placeholder="3 lobos, Capanga +2" value={novos} aria-describedby="m-falha" onChange={(e) => { setNovos(e.target.value); setFalha(""); }} />
          <button disabled={indo}>Adicionar</button>
        </div>
        <p id="m-falha" role="alert" className="cond">{falha}</p>
        <p className="dica">Para esconder o que ele é, escreva <b>Vulto = vampiro</b>. A mesa vê só “Vulto”.</p>
      </form>
    </section>
  );
}
