import { Botao, ComCerteza, useMesa } from "./comum.jsx";

const useResponder = (nome) => {
  const { fazer } = useMesa();
  return (como, campos) => () => fazer("concentracao", { personagem: nome, como, ...campos }, { para: como === "rolar" ? undefined : "" });
};

/** A etiqueta com a magia: ocupa pouco, para os ataques não descerem. Clicar termina a concentração. */
export function EtiquetaDeConcentracao({ nome, concentra }) {
  const responder = useResponder(nome);
  if (!concentra || concentra.cds.length) return null;
  return <ComCerteza className="cond termina" pergunta="Acabou?" title="Terminar a concentração" rotulo={`Concentra em ${concentra.magia}. Terminar`} acao={responder("perdeu")}>concentra: {concentra.magia} ✕</ComCerteza>;
}

/** Depois de um dano, o teste que falta para manter a magia. */
export default function Concentra({ nome, concentra }) {
  const responder = useResponder(nome);
  if (!concentra?.cds.length) return null;
  const { magia, cds } = concentra;
  return (
    <div className="concentra" role="group" aria-label={`Concentração de ${nome}`}>
      <p>Concentra em <b>{magia}</b><br />Constituição <strong>CD {cds[0]}</strong>{cds.length > 1 && <small> e mais {cds.length - 1} depois</small>}</p>
      <div className="botoes">
        <Botao className="cheio" acao={responder("rolar")}>Rolar</Botao>
        <Botao title="Quem joga rolou e passou" acao={responder("manteve")}>Passou</Botao>
        <Botao title="Quem joga rolou e falhou: a magia acaba" acao={responder("perdeu")}>Falhou</Botao>
        <Botao className="leve" acao={responder("rolar", { vantagem: 1 })}>Rolar com vantagem</Botao>
      </div>
    </div>
  );
}
