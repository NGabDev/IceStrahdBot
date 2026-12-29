import { Botao, useMesa } from "./comum.jsx";

/** Condições cujo tempo acabou. Nada sai sozinho: o Mestre tira ou mantém. */
export default function Vencidas() {
  const { estado: { combate: { vencidas } }, fazer } = useMesa();
  if (!vencidas.length) return null;
  const mudar = (v, nivel) => () => v.quem[0] === "m" ? fazer("monstro_condicao", { qual: v.quem.slice(2), quem: v.n, condicao: v.condicao, nivel }, { quieto: true, para: "" })
    : fazer("jogador_condicao", { personagem: v.nome, condicao: v.condicao, nivel }, { quieto: true, para: "" });
  return (
    <div className="vencidas" role="status">
      <b>Acabou o tempo</b>
      <ul>{vencidas.map((v) => (
        <li key={`${v.quem} ${v.n} ${v.condicao}`}><span>{v.nome}: <b>{v.dita}</b></span>
          <Botao className="cheio" aria-label={`Tirar ${v.dita} de ${v.nome}`} acao={mudar(v, 0)}>Tirar</Botao>
          <Botao aria-label={`Manter ${v.dita} em ${v.nome}`} acao={mudar(v, 1)}>Manter</Botao></li>
      ))}</ul>
    </div>
  );
}
