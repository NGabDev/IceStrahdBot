import { useEffect, useState } from "react";
import { Botao, ComCerteza, Gravavel, pedir, Texto, useMesa, useRascunho } from "./comum.jsx";
import Retrato from "./Retrato.jsx";

const Iniciativa = ({ nome, valor, gravar }) => <Gravavel numero className="iniciativa" min={-30} max={99} aria-label={`Iniciativa de ${nome}`} title="Iniciativa" placeholder="d20" valor={valor} gravar={gravar} />;

/** Montar o combate: quem entra, quais monstros, e rolar. Também serve no meio da luta. */
export default function Preparar({ fechar }) {
  const { estado, fazer } = useMesa(), c = estado.combate;
  const [novos, setNovos] = useRascunho("luta|novos", "");
  const [falha, setFalha] = useState("");
  const [indo, setIndo] = useState("");
  const [grupos, setGrupos] = useState([]);
  useEffect(() => { let vale = true; pedir("monstros").then((r) => vale && setGrupos(r.grupos ?? []), () => {}); return () => { vale = false; }; }, []); // sem eles, dá para escrever
  if (!c.aberto) return (
    <div className="convite">
      <h2>Vai ter briga?</h2>
      <p>Monte o combate, escolha quem entra e role a iniciativa de todos de uma vez. Depois é só passar os turnos.</p>
      <Botao className="cheio grande" acao={() => fazer("combate_montar", {}, { quieto: true })}>Montar combate</Botao>
      <Botao className="leve" title="Rolagem avulsa: não monta um combate" acao={() => fazer("iniciativa", { quem: "todos", vantagem: 0 })}>Só rolar a iniciativa dos jogadores</Botao>
    </div>
  );
  const adicionar = async (e) => {
    e.preventDefault();
    if (indo) return;
    if (!novos.trim()) return setFalha("Escreva quem entra, como 3 lobos ou Capanga +2.");
    setIndo("monstros"); setFalha("");
    if (await fazer("monstro_adicionar", { quais: novos }, { falhou: setFalha })) setNovos("");
    setIndo("");
  };
  const porGrupo = async (nome) => {
    const g = grupos.find((x) => x.nome === nome);
    if (!g || indo) return;
    setIndo("monstros"); setFalha("");
    await fazer("monstro_adicionar", { quais: g.quais }, { falhou: setFalha });
    setIndo("");
  };
  const trocar = async (chave, entra) => {
    setIndo(chave);
    await fazer("combate_jogadores", { quais: c.jogadores.filter((j) => (j.chave === chave ? entra : j.dentro)).map((j) => j.chave) }, { quieto: true });
    setIndo("");
  };
  const dentro = c.jogadores.filter((j) => j.dentro), falta = [...dentro, ...c.monstros].some((p) => p.total === null);
  return (
    <div className="preparar">
      <div className="titulo"><h2>{c.rolado ? "Mudar o combate" : "Quem entra na briga"}</h2>{fechar && <button type="button" className="leve" onClick={fechar}>Fechar</button>}</div>
      <fieldset className="elenco">
        <legend>Jogadores: {dentro.length} de {c.jogadores.length}</legend>
        {c.jogadores.map((j) => {
          const entra = indo === j.chave ? !j.dentro : j.dentro;
          return <div key={j.chave} className={entra ? "sim" : ""}>
            <label><input type="checkbox" checked={entra} disabled={!!indo} onChange={(e) => trocar(j.chave, e.target.checked)} /><Retrato de={estado.fichas.find((f) => f.chave === j.chave) ?? {}} /><span>{j.nome}</span></label>
            {j.dentro && <Iniciativa nome={j.nome} valor={j.total} gravar={(n, falhou) => fazer("jogador_editar", { personagem: j.nome, iniciativa: n }, { quieto: true, para: "", falhou })} />}
          </div>;
        })}
        {dentro.length > 0 && <p className="dica">Alguém rolou o dado de verdade? Escreva o total. Quem ficar em branco, a Mesa rola.</p>}
      </fieldset>
      {grupos.length > 0 && <div className="grupos-prontos"><label htmlFor="grupo-pronto">Pôr um grupo pronto</label>
        <select id="grupo-pronto" value="" disabled={!!indo} onChange={(e) => porGrupo(e.target.value)}><option value="">Escolha o grupo</option>{grupos.map((g) => <option key={g.nome} value={g.nome}>{g.nome}</option>)}</select></div>}
      <form autoComplete="off" onSubmit={adicionar}>
        <label htmlFor="monstros">Adicionar monstros</label>
        <div className="junto">
          <input id="monstros" maxLength={1000} placeholder="3 lobos, Capanga +2" value={novos} aria-describedby="m-falha" onChange={(e) => { setNovos(e.target.value); setFalha(""); }} />
          <button disabled={!!indo}>Adicionar</button>
        </div>
        <p id="m-falha" role="alert" className="falhou">{falha}</p>
        <p className="dica">Para esconder o que ele é, escreva <b>Vulto = vampiro</b>. A mesa vê só “Vulto”.</p>
      </form>
      {c.monstros.length > 0 && (
        <ul className="bando">{c.monstros.map((m) => (
          <li key={m.nome}><Retrato de={{ monstro: m, nome: m.nome }} /><span><b>{m.nome}</b> {m.pv_maximo ? `${m.de} · CA ${m.ca} · ${m.pv_maximo} PV` : "sem ficha"}</span>
            <Iniciativa nome={m.nome} valor={m.total} gravar={(n, falhou) => fazer("monstro_editar", { qual: m.nome, total: n }, { quieto: true, para: "", falhou })} />
            <ComCerteza className="firme" pergunta="Tirar?" rotulo={`Tirar ${m.nome} do combate`} acao={() => fazer("monstro_remover", { qual: m.nome })}>Tirar</ComCerteza></li>
        ))}</ul>
      )}
      {c.perigo && (
        <details className="perigo"><summary>Combate <b>{c.perigo.nivel}</b>{c.perigo.dito && `: ${c.perigo.dito}`}</summary>
          <div className="md"><Texto>{c.perigo.conta.join("\n")}</Texto></div></details>
      )}
      <div className="botoes">
        <Botao className={`grande ${falta ? "cheio" : ""}`} disabled={!dentro.length && !c.monstros.length} acao={async () => { if (await fazer("combate_rolar") && c.rolado) fechar?.(); }}>
          {!c.rolado ? "Rolar iniciativa" : falta ? "Rolar quem falta" : "Mostrar a ordem"}
        </Botao>
      </div>
    </div>
  );
}
