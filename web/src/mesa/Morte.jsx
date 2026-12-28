import { Botao, useMesa } from "./comum.jsx";

/** Teste contra a morte. A rolagem marca sozinha; clicar numa marca acerta na mão. */
export default function Morte({ nome, morte }) {
  const { fazer } = useMesa();
  const linha = (qual, titulo) => (
    <div className="linha-morte" role="group" aria-label={titulo}>
      <span>{titulo}</span>
      {[1, 2, 3].map((n) => (
        <Botao key={n} className="risco" aria-pressed={morte[qual] >= n} aria-label={`${titulo}: ${n}`}
          acao={() => fazer("jogador_editar", { personagem: nome, morte: morte.map((m, i) => (i !== qual ? m : m === n ? n - 1 : n)) }, { quieto: true, para: "" })}>{morte[qual] >= n ? "✕" : ""}</Botao>
      ))}
    </div>
  );
  return (
    <div className="morte">
      <div>{linha(0, "Sucessos")}{linha(1, "Falhas")}</div>
      {morte[1] === 3 ? <strong>Morreu</strong> : morte[0] === 3 ? <strong>Estável</strong>
        : <Botao className="cheio" acao={() => fazer("morte", { personagem: nome, vantagem: 0, extra: "" })}>Teste contra a morte</Botao>}
    </div>
  );
}
