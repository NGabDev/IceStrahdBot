import { useEffect, useState } from "react";
import { Botao, ComCerteza, sinal, useMesa } from "./comum.jsx";

const resumo = (m) => [
  m.nome.toLowerCase().includes(m.de.toLowerCase()) ? "" : m.de, `inic. ${sinal(m.bonus)}`, m.ca !== null && `CA ${m.ca}`,
  m.pv_maximo && `PV ${m.pv.join(", ")} de ${m.pv_maximo}`,
  ...m.marcas.map((c, n) => c && (m.marcas.length > 1 ? `${n + 1}º ${c}` : c)),
].filter(Boolean).join(" · ");

function Montado({ c }) {
  const { fazer, abrirMonstro } = useMesa();
  const [lista, setLista] = useState(!c.rolado);
  const [indo, setIndo] = useState("");
  useEffect(() => setLista(!c.rolado), [c.rolado]);
  const dentro = c.jogadores.filter((j) => j.dentro);
  const todos = [...dentro.map((j) => ({ nome: j.nome, total: j.total })), ...c.monstros.map((m) => ({ nome: m.nome, total: m.total, monstro: m }))];
  if (c.rolado) todos.sort((a, b) => (b.total ?? -99) - (a.total ?? -99));
  const falta = todos.some((t) => t.total === null);
  const visiveis = todos.filter((t) => c.rolado || t.monstro); // antes de rolar, os jogadores já estão na lista de marcar
  const Lista = c.rolado ? "ol" : "ul";
  const trocar = async (chave, entra) => {
    setIndo(chave);
    await fazer("combate_jogadores", { quais: c.jogadores.filter((j) => (j.chave === chave ? entra : j.dentro)).map((j) => j.chave) });
    setIndo("");
  };
  return (
    <>
      {todos.length ? (
        <Lista>
          {visiveis.map((t) => (
            <li key={(t.monstro ? "m:" : "j:") + t.nome}>
              {t.total !== null && <b>{t.total}</b>}
              <span>
                {t.monstro ? <button type="button" className="abre" onClick={() => abrirMonstro(t.nome)}>{t.nome}</button> : t.nome}
                {t.monstro && <small>{resumo(t.monstro)}</small>}
                {t.total === null && c.rolado && <small>falta rolar</small>}
              </span>
              {t.monstro && <Botao className="leve" aria-label={`Tirar ${t.nome}`} acao={() => fazer("monstro_remover", { qual: t.nome })}>Tirar</Botao>}
            </li>
          ))}
        </Lista>
      ) : <p className="dica">Marque quem entra ou adicione monstros.</p>}
      <div className="botoes">
        <Botao className={falta || !c.rolado ? "principal" : ""} disabled={!todos.length} acao={() => fazer("combate_rolar")}>
          {!c.rolado ? "Rolar iniciativa" : falta ? "Rolar quem falta" : "Mostrar a ordem"}
        </Botao>
        <ComCerteza pergunta="Encerrar mesmo?" acao={() => fazer("combate_encerrar")}>Encerrar</ComCerteza>
      </div>
      <details open={lista} onToggle={(e) => setLista(e.currentTarget.open)}>
        <summary>Jogadores no combate: {dentro.length} de {c.jogadores.length}</summary>
        <ul>
          {c.jogadores.map((j) => (
            <li key={j.chave}><label><input type="checkbox" checked={indo === j.chave ? !j.dentro : j.dentro} disabled={!!indo} onChange={(e) => trocar(j.chave, e.target.checked)} />{j.nome}</label></li>
          ))}
        </ul>
      </details>
    </>
  );
}

export default function Combate() {
  const { estado: { combate }, fazer } = useMesa();
  const [novos, setNovos] = useState("");
  const [indo, setIndo] = useState(false);
  const adicionar = async (e) => {
    e.preventDefault();
    if (!novos.trim() || indo) return;
    setIndo(true);
    if (await fazer("monstro_adicionar", { quais: novos })) setNovos("");
    setIndo(false);
  };
  return (
    <section className="combate" aria-labelledby="t-combate">
      <h2 id="t-combate">Combate</h2>
      <div className="corpo">
        {combate.aberto ? <Montado c={combate} /> : (
          <>
            <p className="dica">Nenhum combate montado.</p>
            <div className="botoes">
              <Botao className="principal" acao={() => fazer("combate_montar")}>Montar combate</Botao>
              <Botao acao={() => fazer("iniciativa", { quem: "todos", vantagem: 0 })}>Só rolar a de todos</Botao>
            </div>
          </>
        )}
      </div>
      <form autoComplete="off" onSubmit={adicionar}>
        <label htmlFor="monstros">Adicionar monstros</label>
        <div className="junto">
          <input id="monstros" maxLength={1000} placeholder="3 lobos, Capanga +2" value={novos} onChange={(e) => setNovos(e.target.value)} />
          <button disabled={indo}>Adicionar</button>
        </div>
        <p className="dica">Para esconder o que ele é: <b>Vulto = vampiro</b>. A mesa vê só “Vulto”.</p>
      </form>
    </section>
  );
}
