import { Botao, useMesa, useRascunho } from "./comum.jsx";
import { participantes } from "./Faixa.jsx";

/** Compara o que saiu com a CA do alvo e aplica o dano com um clique. */
export default function Duelo({ golpes, feito, fechar }) {
  const { estado, fazer, ator, alvo, alvoN } = useMesa(), { id, lista, feitos } = golpes, todos = participantes(estado);
  const [origem, setOrigem] = useRascunho(`luta|origem|${id}`, lista[0].total === null ? "magia" : "comum");
  const p = todos.find((x) => x.quem === alvo);
  if (!p) return <p className="duelo dica">Clique em alguém na faixa de cima para ver se acertou e aplicar o dano.</p>;
  const temDefesa = p.monstro?.defende;
  const lugar = (g, i) => (g.total === null ? `${i} ${alvo} ${alvoN}` : String(i)); // magia de área: cada alvo recebe a sua parte
  const jaFoi = (g, i) => feitos.some((f) => f.onde === lugar(g, i));
  const curar = async (g, i) => {
    const [pv, max] = p.vidas[p.monstro ? alvoN : 0], novo = Math.min(max, (pv ?? 0) + g.cura);
    const r = p.monstro ? await fazer("monstro_editar", { qual: p.nome, pv: p.monstro.pv.map((v, k) => (k === alvoN ? novo : v)) }, { quieto: true })
      : await fazer("jogador_editar", { personagem: p.nome, pv: novo }, { para: "", quieto: true });
    if (r) feito(lugar(g, i), `PV de ${p.nome}`);
  };
  const aplicar = async (g, i, metade) => {
    const partes = g.danos.map(([n, tipo]) => [metade ? Math.floor(n / 2) : n, tipo]).filter(([n]) => n > 0).map(([n, tipo]) => ({ quanto: String(n), tipo: estado.danos.includes(tipo) ? tipo : "" }));
    const r = p.monstro ? await fazer("monstro_dano", { qual: p.nome, quem: alvoN, partes, origem }, { para: "" }) : await fazer("jogador_dano", { personagem: p.nome, partes }, { para: "" });
    if (r) feito(lugar(g, i), r.mensagens[0].titulo.replace(/^\S+ (.+) sofre (\d+)$/, "$2 de dano em $1")); // o nome que o Desfazer usa
  };
  return (
    <div className="duelo" role="status">
      {todos.find((x) => x.quem === ator)?.nome !== golpes.de && <p className="dica">Rolado por <b>{golpes.de}</b></p>}
      {lista.map((g, i) => {
        if (g.total === null) {
          const de = g.danos.map(([, t]) => t && ` de ${t}`).join(""), n = g.danos.reduce((s, [x]) => s + x, 0);
          return (
            <div key={i} className="golpe">
              <strong>{g.cura != null ? `Cura ${g.cura}` : g.salva ? `${g.salva}${g.cd ? ` CD ${g.cd}` : ""}` : `Dano ${n}`}</strong>
              <span>{g.salva ? "Quem testa é " : "Em "}{p.nome}{p.vidas.length > 1 && ` (${alvoN + 1}º)`}</span>
              {jaFoi(g, i) ? <span>{g.cura != null ? "curado" : "dano aplicado"}</span>
                : g.cura != null ? p.vidas.length > 0 && <Botao className="cheio" acao={() => curar(g, i)}>Curar {g.cura}</Botao>
                : n > 0 && <><Botao className="cheio" acao={() => aplicar(g, i)}>{g.salva ? "Falhou: aplicar" : "Aplicar"} {n}{de}</Botao>
                  {g.metade && n > 1 && <Botao acao={() => aplicar(g, i, true)}>Passou: aplicar {Math.floor(n / 2)}</Botao>}</>}
            </div>
          );
        }
        const acertou = g.critico || (!g.falha && p.ca != null && g.total >= p.ca), dano = g.danos.reduce((s, [n]) => s + n, 0);
        return (
          <div key={i} className={`golpe ${p.ca == null && !g.critico && !g.falha ? "" : acertou ? "acertou" : "errou"}`}>
            <strong>{g.critico ? "Crítico!" : g.falha ? "1 natural" : p.ca == null ? "E a CA?" : acertou ? "Acertou" : "Errou"}</strong>
            <span>{g.total} contra CA {p.ca ?? "?"} de {p.nome}{p.vidas.length > 1 && ` (${alvoN + 1}º)`}</span>
            {jaFoi(g, i) ? <span>dano aplicado</span> : dano > 0 && <Botao className={acertou ? "cheio" : ""} acao={() => aplicar(g, i)}>{acertou ? "" : "Mesmo assim, "}{acertou ? "Aplicar" : "aplicar"} {g.danos.map(([n, t]) => `${n}${t && ` de ${t}`}`).join(" + ")}</Botao>}
            {g.efeito && (acertou || p.ca == null) && <p className="efeito"><b>Agora:</b> {g.efeito.replace(/\*\*/g, "")}</p>}
          </div>
        );
      })}
      {temDefesa && lista.some((g) => g.danos.length) && <label className="origem">Este alvo tem defesas. O golpe veio de{" "}
        <select value={origem} onChange={(e) => setOrigem(e.target.value)}>{Object.entries(estado.origens).map(([k, nome]) => <option key={k} value={k}>{nome}</option>)}</select></label>}
      <button type="button" className="leve" onClick={fechar}>Dispensar</button>
    </div>
  );
}
