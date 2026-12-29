import { useEffect, useRef } from "react";
import Area from "./Area.jsx";
import { Botao, useMesa, useRascunho, Vida } from "./comum.jsx";
import { participantes } from "./Faixa.jsx";

/** Compara o que saiu com a CA do alvo e aplica o dano com um clique. */
export default function Duelo({ golpes, feito, fechar }) {
  const { estado, fazer, ator, alvo, alvoN, mirar } = useMesa(), { id, lista, feitos } = golpes, todos = participantes(estado);
  const [origem, setOrigem] = useRascunho(`luta|origem|${id}`, lista[0].total === null ? "magia" : "comum");
  const p = todos.find((x) => x.quem === alvo);
  const quadro = useRef(null); // o que saiu tem de estar à vista: no celular, os ataques ficam bem acima
  useEffect(() => { quadro.current.scrollIntoView({ block: matchMedia("(max-width:860px)").matches ? "center" : "nearest" }); }, [id, alvo]);
  const temDefesa = p?.monstro?.defende;
  const lugar = (g, i, quem = alvo) => (g.total === null ? `${i} ${quem} ${quem?.startsWith("j:") ? 0 : alvoN}` : String(i)); // magia de área: cada alvo recebe a sua parte
  const jaFoi = (g, i, quem) => feitos.some((f) => f.onde === lugar(g, i, quem));
  const curar = async (g, i, p) => {
    const [pv, max] = p.vidas[p.monstro ? alvoN : 0], novo = Math.min(max, (pv ?? 0) + g.cura);
    const r = p.monstro ? await fazer("monstro_editar", { qual: p.nome, pv: p.monstro.pv.map((v, k) => (k === alvoN ? novo : v)) }, { quieto: true })
      : await fazer("jogador_editar", { personagem: p.nome, pv: novo }, { para: "", quieto: true });
    if (r) feito(lugar(g, i, p.quem), `PV de ${p.nome}`);
  };
  const aplicar = async (g, i) => {
    const partes = g.danos.filter(([n]) => n > 0).map(([n, tipo]) => ({ quanto: String(n), tipo: estado.danos.includes(tipo) ? tipo : "" }));
    const r = p.monstro ? await fazer("monstro_dano", { qual: p.nome, quem: alvoN, partes, origem }, { para: "" }) : await fazer("jogador_dano", { personagem: p.nome, partes }, { para: "" });
    if (r) feito(lugar(g, i), r.mensagens[0].titulo.replace(/^\S+ (.+) sofre (\d+)$/, "$2 de dano em $1")); // o nome que o Desfazer usa
  };
  const cura = lista.findIndex((g) => g.cura != null), c = lista[cura], deMonstro = todos.some((x) => x.monstro && x.nome === golpes.de);
  const linhaDe = (g) => g.danos.map(([n, t]) => `${n}${t && ` de ${t}`}`).join(" + "), soArea = lista.every((g) => g.salva);
  if (!p && !soArea) return (
    <div className="duelo" role="status" ref={quadro}>
      <h2>{c ? `Cura ${c.cura}: em quem?` : "Em quem?"}</h2>
      <div className="alvos">{todos.filter((x) => (c ? !x.monstro : !x.monstro === deMonstro && !x.caiu)).map((x) => (
        <Botao key={x.quem} disabled={!!c && jaFoi(c, cura, x.quem)} acao={() => (c ? curar(c, cura, x) : mirar(x.quem))}>{x.nome}{x.vidas.length === 1 && <Vida pv={x.vidas[0][0]} max={x.vidas[0][1]} />}{c && jaFoi(c, cura, x.quem) && <small>curado</small>}</Botao>
      ))}</div>
      <p className="dica">{c ? "Um clique já cura. Para curar um monstro, clique nele na faixa de cima." : "Escolha para ver se acertou e aplicar o dano. Os outros estão na faixa de cima."}</p>
      <button type="button" className="leve" onClick={fechar}>Dispensar</button>
    </div>
  );
  return (
    <div className="duelo" role="status" ref={quadro}>
      {todos.find((x) => x.quem === ator)?.nome !== golpes.de && <p className="dica">Rolado por <b>{golpes.de}</b></p>}
      {lista.map((g, i) => {
        if (g.salva) return <Area key={i} g={g} i={i} golpes={golpes} origem={origem} feito={feito} linhaDe={linhaDe} />;
        if (g.total === null) {
          const de = g.danos.map(([, t]) => t && ` de ${t}`).join(""), n = g.danos.reduce((s, [x]) => s + x, 0);
          return (
            <div key={i} className="golpe">
              <strong>{g.cura != null ? `Cura ${g.cura}` : `Dano ${n}`}</strong>
              <span>Em {p.nome}{p.vidas.length > 1 && ` (${alvoN + 1}º)`}</span>
              {jaFoi(g, i) ? <span>{g.cura != null ? "curado" : "dano aplicado"}</span>
                : g.cura != null ? p.vidas.length > 0 && <Botao className="cheio" acao={() => curar(g, i, p)}>Curar {g.cura}</Botao>
                : n > 0 && <Botao className="cheio" acao={() => aplicar(g, i)}>Aplicar {n}{de}</Botao>}
            </div>
          );
        }
        const acertou = g.critico || (!g.falha && p.ca != null && g.total >= p.ca), dano = g.danos.reduce((s, [n]) => s + n, 0);
        return (
          <div key={i} className={`golpe ${p.ca == null && !g.critico && !g.falha ? "" : acertou ? "acertou" : "errou"}`}>
            <strong>{g.critico ? "Crítico!" : g.falha ? "1 natural" : p.ca == null ? "E a CA?" : acertou ? "Acertou" : "Errou"}</strong>
            <span>{g.total} contra CA {p.ca ?? "?"} de {p.nome}{p.vidas.length > 1 && ` (${alvoN + 1}º)`}</span>
            {jaFoi(g, i) ? <span>dano aplicado</span> : dano > 0 && <Botao className={acertou ? "cheio" : ""} acao={() => aplicar(g, i)}>{acertou ? "" : "Mesmo assim, "}{acertou ? "Aplicar" : "aplicar"} {linhaDe(g)}</Botao>}
            {g.efeito && (acertou || p.ca == null) && <p className="efeito"><b>Agora:</b> {g.efeito.replace(/\*\*/g, "")}</p>}
          </div>
        );
      })}
      {(temDefesa || lista.some((g) => g.salva) && todos.some((x) => x.monstro?.defende)) && lista.some((g) => g.danos.length) && <label className="origem">{temDefesa ? "Este alvo tem defesas." : "Há alvos com defesas."} O golpe veio de{" "}
        <select value={origem} onChange={(e) => setOrigem(e.target.value)}>{Object.entries(estado.origens).map(([k, nome]) => <option key={k} value={k}>{nome}</option>)}</select></label>}
      <button type="button" className="leve" onClick={fechar}>Dispensar</button>
    </div>
  );
}
