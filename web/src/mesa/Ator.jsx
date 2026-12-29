import { Escudo, marcasDe, turnoDe, useMesa, useRascunho, Vida } from "./comum.jsx";
import { participantes } from "./Faixa.jsx";
import Concentra, { EtiquetaDeConcentracao } from "./Concentra.jsx";
import Morte from "./Morte.jsx";
import Monstro from "./Monstro.jsx";
import Personagem, { Enviar } from "./Personagem.jsx";
import Retrato from "./Retrato.jsx";
import Vencidas from "./Vencidas.jsx";

/** O lado esquerdo do palco: quem age. */
export default function Ator() {
  const { estado, ator, alvo, fazer } = useMesa(), c = estado.combate;
  const [aba, setAba] = useRascunho(`luta|aba|${turnoDe(c)}|${ator}`, "Ataques");
  const p = participantes(estado).find((x) => c.aberto && x.quem === ator), f = estado.fichas.find((x) => `j:${x.chave}` === ator);
  if (!p && !f) return <div className="convite"><h2>Nenhuma ficha guardada</h2><Enviar /></div>;
  const agora = f && c.jogadores.find((j) => j.chave === f.chave);
  const de = p ?? { ...f, vidas: [agora?.pv ?? f.pv], marcas: marcasDe(f, agora, estado) }, vez = c.vez === ator, m = p?.monstro, concentra = f && c.jogadores.find((j) => j.chave === f.chave)?.concentra;
  const cura = Number(/(\d+) PV/.exec(m?.lembrete)?.[1]), ferido = cura > 0 && m.pv.some((x) => x > 0 && x < m.pv_maximo);
  const resumo = f ? `${f.resumo} · ${f.jogador ? `joga: ${f.jogador}` : "sem jogador"}` : m.pv_maximo ? m.de : "sem ficha";
  const regenerar = () => fazer("monstro_editar", { qual: m.nome, pv: m.pv.map((x) => (x > 0 ? Math.min(m.pv_maximo, x + cura) : 0)) }, { quieto: true });
  return (
    <>
      <div className="fundo" aria-hidden="true"><Retrato de={de} /></div>
      <div className="topo">
        <Retrato de={de} className="talha" />
        <div className="quem">
          <small aria-live="polite">{vez ? "É a vez de" : c.vez ? "Agindo fora da vez" : m ? "Monstro" : "Ficha de"}</small>
          <h2>{de.nome}</h2>
          <p title={resumo}>{resumo}</p>
          {de.vidas.length === 1 && <Vida pv={de.vidas[0][0]} max={de.vidas[0][1]} />}
          {de.marcas.filter((x) => !/concentra/.test(x)).map((x) => <span className="cond" key={x}>{x}</span>)}
          {f && <EtiquetaDeConcentracao nome={f.nome} concentra={concentra} />}
          {vez && ferido && <button type="button" title={m.lembrete} onClick={regenerar}>Regeneração: curar {cura}</button>}
        </div>
        <Escudo ca={de.ca} />
      </div>
      <Vencidas />
      {alvo && <button type="button" className="so-celular" onClick={() => document.querySelector(".lado-alvo").scrollIntoView()}>Alvo: {participantes(estado).find((x) => x.quem === alvo).nome}</button>}
      {p && f && p.vidas[0][0] === 0 && <Morte nome={p.nome} morte={p.morte} />}
      {f && <Concentra nome={f.nome} concentra={concentra} />}
      {m ? <Monstro nome={m.nome} aba={aba} setAba={setAba} /> : <Personagem f={f} aba={aba} setAba={setAba} />}
    </>
  );
}
