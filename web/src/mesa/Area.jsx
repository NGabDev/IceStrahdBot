import { Botao, useMesa, useRascunho, Vida } from "./comum.jsx";
import { participantes } from "./Faixa.jsx";

const ATRIBUTOS = { Força: "strength", Destreza: "dexterity", Constituição: "constitution", Inteligência: "intelligence", Sabedoria: "wisdom", Carisma: "charisma" };
const lugar = (quem, n) => `${n} ${quem}`;

/** Bola de fogo, sopro, olhar: quem foi atingido, quem passou no teste, e um Aplicar só para todos. */
export default function Area({ g, i, golpes, origem, feito, linhaDe }) {
  const { estado, fazer, alvo, alvoN } = useMesa(), { id, de, magia } = golpes;
  const [saiu, setSaiu] = useRascunho(`luta|area|${id}|${i}`, {}); // lugar: {passou, total, nota}
  const [marca, setMarca] = useRascunho(`luta|marca|${id}|${i}`, g.condicao ?? "");
  const [rodadas, setRodadas] = useRascunho(`luta|area-rodadas|${id}|${i}`, "");
  const todos = participantes(estado), deMonstro = todos.some((x) => x.monstro && x.nome === de);
  const vivos = (p) => p.vidas.map(([pv], n) => ({ n, pv })).filter(({ pv }) => pv !== 0 || !p.monstro);
  const lados = [todos.filter((p) => !!p.monstro !== deMonstro), todos.filter((p) => !!p.monstro === deMonstro)].map((l) => l.filter((p) => !p.monstro || !p.vidas.length || vivos(p).length));
  const linhas = todos.flatMap((p) => vivos(p).map(({ n }) => ({ p, n, r: saiu[lugar(p.quem, n)] })));
  const atingidos = linhas.filter(({ r }) => typeof r?.passou === "boolean");
  const cheio = g.danos.reduce((s, [x]) => s + x, 0), meio = g.metade ? g.danos.reduce((s, [x]) => s + Math.floor(x / 2), 0) : 0;
  const onde = String(i), foi = golpes.feitos.find((f) => f.onde === onde);
  const por = (quem, n, passou) => setSaiu((s) => { const k = lugar(quem, n), { [k]: antes, ...resto } = s; return antes?.passou === passou ? resto : { ...s, [k]: { ...antes, passou } }; });
  const rolar = async (p, quais) => {
    const r = await fazer("monstros_testar", { alvos: quais.map((n) => ({ quem: p.quem, n })), atributo: ATRIBUTOS[g.salva], magia, ...(g.cd ? { cd: g.cd } : {}) }, { para: "" });
    if (r) setSaiu((s) => ({ ...s, ...Object.fromEntries(r.testes.map((t) => [lugar(t.quem, t.n), { passou: t.passou, total: t.total, nota: t.nota }])) }));
  };
  const aplicar = async () => {
    const partes = g.danos.filter(([n]) => n > 0).map(([quanto, tipo]) => ({ quanto, tipo: estado.danos.includes(tipo) ? tipo : "" }));
    const quantos = `${atingidos.length} alvo${atingidos.length > 1 ? "s" : ""}`;
    const r = await fazer("dano_area", { alvos: atingidos.map(({ p, n, r: { passou } }) => ({ quem: p.quem, n, passou })), partes, origem, metade: !!g.metade, ...(marca ? { condicao: marca, rodadas: Math.min(99, Math.max(0, Math.trunc(Number(rodadas)) || 0)) } : {}) }, { para: "" });
    if (r) feito(onde, `${partes.length ? "dano" : estado.condicoes.find((c) => c.chave === marca).nome} em ${quantos}`); // o nome que o Desfazer usa
  };
  const umAlvo = (p, n, sozinho) => { // função, e não componente: assim o botão que espera não é trocado no meio
    const r = saiu[lugar(p.quem, n)], [pv, max] = p.vidas[n];
    return (
      <li key={sozinho ? p.quem : n} className={`${sozinho ? "" : "um"} ${alvo === p.quem && (sozinho || alvoN === n) ? "mirado" : ""}`}>
        <span className="nome">{sozinho ? p.nome : `${n + 1}º`}{r?.total != null && <small> tirou <b>{r.total}</b></small>}</span>
        <Vida pv={pv} max={max} />
        {p.monstro && sozinho && <Botao className="rola" aria-label={`Rolar o teste de ${p.nome}`} acao={() => rolar(p, [n])}>Rolar</Botao>}
        <span className="grupo" role="group" aria-label={`${p.nome}${sozinho ? "" : ` (${n + 1}º)`}`}>
          {[[false, "Falhou"], [true, "Passou"]].map(([v, nome]) => <button key={nome} type="button" aria-pressed={r?.passou === v} onClick={() => por(p.quem, n, v)}>{nome}</button>)}
        </span>
        {r?.nota && <small className="nota">{r.nota}</small>}
      </li>
    );
  };
  const listar = (lista) => (
    <ul className="area-alvos">{lista.map((p) => {
      const quais = vivos(p);
      if (!p.vidas.length) return <li key={p.quem}><span className="nome">{p.nome}</span><small className="nota">Sem PV: abra a ficha dele e preencha antes.</small></li>;
      if (p.vidas.length === 1) return umAlvo(p, 0, true);
      return <li key={p.quem} className="varios"><div><span className="nome">{p.nome}</span><Botao className="rola" aria-label={`Rolar os testes de ${p.nome}`} acao={() => rolar(p, quais.map(({ n }) => n))}>{quais.length > 1 ? `Rolar os ${quais.length}` : "Rolar"}</Botao></div>
        <ul>{quais.map(({ n }) => umAlvo(p, n, false))}</ul></li>;
    })}</ul>
  );
  const serve = cheio > 0 || marca, noOutro = lados[1].some((p) => vivos(p).some(({ n }) => saiu[lugar(p.quem, n)]));
  return (
    <div className="golpe atinge">
      <strong>{g.salva}{g.cd ? ` CD ${g.cd}` : ""}</strong>
      {cheio > 0 && <span>Falhou: <b>{linhaDe(g)}</b><br />Passou: <b>{meio || "nada"}</b></span>}
      {g.efeito && <p className="efeito"><b>{g.efeito.startsWith("Se falhar") ? "" : "Se falhar: "}</b>{g.efeito.replace(/\*/g, "")}</p>}
      {foi ? <p className="efeito">Feito: {foi.rotulo}. Se errou, use Desfazer.</p> : (
        <>
          <p className="efeito">Marque quem foi atingido. {deMonstro ? "Os jogadores rolam e dizem o total." : "Dos monstros, a Mesa rola."}</p>
          {listar(lados[0])}
          {lados[1].length > 0 && <details open={noOutro || undefined}><summary>Pegou alguém do próprio lado?</summary>{listar(lados[1])}</details>}
          <div className="fecha">
            <label>Quem falhar fica <select id={`marca-${i}`} value={marca} onChange={(e) => setMarca(e.target.value)}><option value="">sem condição</option>{estado.condicoes.map((c) => <option key={c.chave} value={c.chave}>{c.nome}</option>)}</select></label>
            {marca && <label>por <input type="number" className="iniciativa" min={1} max={99} placeholder="sem fim" title="1 minuto são 10 rodadas" aria-label="Por quantas rodadas" value={rodadas} onChange={(e) => setRodadas(e.target.value)} /> rodadas</label>}
            <Botao className="cheio" disabled={!atingidos.length || !serve} acao={aplicar}>{!atingidos.length ? "Aplicar" : `Aplicar em ${atingidos.length}`}</Botao>
          </div>
        </>
      )}
    </div>
  );
}
