import { useMesa } from "./comum.jsx";

/** Ao lado do seletor de vantagem: o que as condições de quem ataca e do alvo mudam neste golpe. */
export default function Pesa({ ataca }) {
  const { estado: { combate: c }, alvo, alvoN } = useMesa();
  const quem = alvo && (alvo[0] === "j" ? c.jogadores.find((j) => `j:${j.chave}` === alvo)?.pesa : c.monstros.find((m) => `m:${m.nome}` === alvo)?.pesa[alvoN]);
  if (!ataca && !quem?.apanha) return null;
  return <div className="pesa" role="status">{ataca && <p><b>Quem ataca</b> {ataca}.</p>}{quem?.apanha && <p><b>Alvo</b> {quem.apanha}.</p>}</div>;
}
