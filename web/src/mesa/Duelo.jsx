import { useState } from "react";
import { Botao, useMesa } from "./comum.jsx";
import { participantes } from "./Faixa.jsx";

/** Compara o que saiu com a CA do alvo e aplica o dano com um clique. */
export default function Duelo({ golpes, fechar }) {
  const { estado, fazer, alvo, alvoN } = useMesa();
  const [origem, setOrigem] = useState("comum");
  const [feitos, setFeitos] = useState([]);
  const p = participantes(estado).find((x) => x.quem === alvo);
  if (!p) return <p className="duelo dica">Clique em alguém na faixa de cima para ver se acertou e aplicar o dano.</p>;
  const temDefesa = p.monstro?.defende;
  const aplicar = async (g, i) => {
    const partes = g.danos.filter(([n]) => n > 0).map(([n, tipo]) => ({ quanto: String(n), tipo: estado.danos.includes(tipo) ? tipo : "" }));
    const r = p.monstro ? await fazer("monstro_dano", { qual: p.nome, quem: alvoN, partes, origem }, { para: "" }) : await fazer("jogador_dano", { personagem: p.nome, partes }, { para: "" });
    if (r) { if (golpes.length === 1 && !g.efeito) fechar(); else setFeitos((f) => [...f, i]); }
  };
  return (
    <div className="duelo" role="status">
      {golpes.map((g, i) => {
        const acertou = g.critico || (!g.falha && p.ca != null && g.total >= p.ca), dano = g.danos.reduce((s, [n]) => s + n, 0);
        return (
          <div key={i} className={`golpe ${p.ca == null && !g.critico && !g.falha ? "" : acertou ? "acertou" : "errou"}`}>
            <strong>{g.critico ? "Crítico!" : g.falha ? "1 natural" : p.ca == null ? "E a CA?" : acertou ? "Acertou" : "Errou"}</strong>
            <span>{g.total} contra CA {p.ca ?? "?"} de {p.nome}{p.vidas.length > 1 && ` (${alvoN + 1}º)`}</span>
            {feitos.includes(i) ? <span>dano aplicado</span> : dano > 0 && <Botao className={acertou ? "cheio" : ""} acao={() => aplicar(g, i)}>{acertou ? "" : "Mesmo assim, "}{acertou ? "Aplicar" : "aplicar"} {g.danos.map(([n, t]) => `${n}${t && ` de ${t}`}`).join(" + ")}</Botao>}
            {g.efeito && (acertou || p.ca == null) && <p className="efeito"><b>Agora:</b> {g.efeito.replace(/\*\*/g, "")}</p>}
          </div>
        );
      })}
      {temDefesa && <label className="origem">Este alvo tem defesas. O golpe veio de{" "}
        <select value={origem} onChange={(e) => setOrigem(e.target.value)}>{Object.entries(estado.origens).map(([k, nome]) => <option key={k} value={k}>{nome}</option>)}</select></label>}
      <button type="button" className="leve" onClick={fechar}>Dispensar</button>
    </div>
  );
}
