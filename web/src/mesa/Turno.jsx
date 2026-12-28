import { Botao, useMesa } from "./comum.jsx";
import { participantes } from "./Combate.jsx";

/** A barra de cima durante o combate: rodada, quem joga agora, quem vem depois. */
export default function Turno({ passar }) {
  const { estado, canal, abrir } = useMesa();
  const c = estado.combate, ordem = participantes(c, estado.fichas).filter((p) => p.total !== null);
  if (!c.rolado || !ordem.length) return null;
  const onde = ordem.findIndex((p) => p.quem === c.vez), agora = ordem[onde];
  const depois = [...ordem.slice(onde + 1), ...ordem.slice(0, Math.max(0, onde))].find((p) => !p.caiu);
  if (!agora) return (
    <div className="turno" role="region" aria-label="Turno">
      <p>A ordem está pronta. Se houver empate, acerte com ▲ na lista.</p>
      <Botao className="principal" id="proximo" acao={() => passar(1)}>Começar o combate <kbd>n</kbd></Botao>
    </div>
  );
  const [pv, max] = agora.vidas.length === 1 ? agora.vidas[0] : [];
  return (
    <div className="turno" role="region" aria-label="Turno">
      <span className="rodada">Rodada <b>{c.rodada}</b></span>
      <div className="agora" aria-live="polite">
        <span>Vez de</span>
        <button type="button" className="abre" onClick={() => abrir(agora.quem)}>{agora.nome}</button>
        {max > 0 && <span>{pv}/{max} PV</span>}
        {agora.marcas.map((m) => <span className="cond" key={m}>{m}</span>)}
        {!agora.monstro && pv === 0 && <span className="cond">teste contra a morte</span>}
      </div>
      {depois && <span className="depois">Depois: {depois.nome}</span>}
      <span className="botoes">
        <Botao acao={() => passar(-1)} disabled={c.rodada === 1 && !ordem.slice(0, onde).some((p) => !p.caiu)}>Voltar</Botao>
        <Botao className="principal" id="proximo" title={canal ? "A mesa vê no Discord de quem é a vez" : "Só você vê. Para avisar a mesa, escolha um canal no topo"} acao={() => passar(1)}>Próximo turno <kbd>n</kbd></Botao>
      </span>
    </div>
  );
}
