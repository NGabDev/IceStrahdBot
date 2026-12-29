import { useState } from "react";
import { Botao, Gravavel, prazoDito, turnoDe, useMesa, useRascunho } from "./comum.jsx";

/** Dano, cura e condições de um só: monstro ou personagem. id diz de quem é o que está digitado. ferir, mudarPv e marcar devolvem null se não deu certo. */
export default function Sofrer({ id, pv, max, tipos, lista, condicoes, ferir, mudarPv, marcar, origens, defesas = {}, prazos = {} }) {
  const [quanto, setQuanto] = useRascunho(`luta|quanto|${id}`, "");
  const [ultimo, setUltimo] = useRascunho(`luta|ultimo|${turnoDe(useMesa().estado.combate)}`, { tipo: "", origem: "comum" }); // o último golpe do turno: o segundo lobo na Bola de Fogo já vem com fogo
  const [escolhido, setTipo] = useRascunho(`luta|tipo|${id}`, null), tipo = escolhido ?? ultimo.tipo;
  const [veio, setOrigem] = useRascunho(`luta|veio|${id}`, null), origem = veio ?? ultimo.origem;
  const [segundo, setSegundo] = useRascunho(`luta|segundo|${id}`, null); // { quanto, tipo } quando o golpe tem dois tipos
  const [nova, setNova] = useRascunho(`luta|condicao|${id}`, "");
  const [rodadas, setRodadas] = useRascunho(`luta|rodadas|${id}`, "");
  const [falha, setFalha] = useState("");
  const emLuta = useMesa().estado.combate.aberto, parado = !max, temDefesa = Object.keys(defesas).length > 0;
  const golpear = async () => {
    const partes = [{ quanto, tipo }, segundo].filter((p) => p?.quanto.trim()).map((p) => ({ ...p, quanto: p.quanto.trim() }));
    if (!partes.length) return setFalha("Escreva quanto de dano: um número, como 8, ou dados, como 2d6+3.");
    setFalha("");
    if (await ferir(partes, origem, setFalha)) { setUltimo({ tipo, origem }); setTipo(null); setOrigem(null); setQuanto(""); if (segundo) setSegundo({ ...segundo, quanto: "" }); }
  };
  const curar = async () => {
    const q = Math.trunc(Number(quanto));
    if (!(q > 0)) return setFalha("Para curar, escreva só o número de PV.");
    setFalha("");
    if (await mudarPv(Math.min(max, pv + q), setFalha)) setQuanto("");
  };
  const porCondicao = async () => { if (nova && await marcar(nova, 1, Math.min(99, Math.max(0, Math.trunc(Number(rodadas)) || 0)))) { setNova(""); setRodadas(""); } };
  const Tipos = (props) => <select {...props}><option value="">sem tipo</option>{tipos.map((t) => <option key={t}>{t}</option>)}</select>;
  const enter = (acao) => (e) => { if (e.key === "Enter") { e.preventDefault(); acao(); } };
  return (
    <>
      <div className="opcoes">
        <div><label htmlFor="d-quanto">Dano ou cura</label><input id="d-quanto" maxLength={60} placeholder="8 ou 2d6+3" value={quanto} disabled={parado} aria-describedby="d-falha" onChange={(e) => { setQuanto(e.target.value); setFalha(""); }} onKeyDown={enter(golpear)} /></div>
        <div><label htmlFor="d-tipo">Tipo de dano</label>{Tipos({ id: "d-tipo", disabled: parado, value: tipo, onChange: (e) => setTipo(e.target.value) })}</div>
        {temDefesa && <div><label htmlFor="d-origem">De onde veio</label><select id="d-origem" disabled={parado} value={origem} onChange={(e) => setOrigem(e.target.value)}>{Object.entries(origens).map(([k, nome]) => <option key={k} value={k}>{nome}</option>)}</select></div>}
        <Botao className="cheio" disabled={parado} acao={golpear}>Dar dano</Botao>
        <Botao disabled={parado} acao={curar}>Curar</Botao>
        <button type="button" className="leve" disabled={parado} title="Um golpe com dois tipos de dano" onClick={() => setSegundo(segundo ? null : { quanto: "", tipo: "" })}>{segundo ? "− Um tipo só" : "+ Outro tipo"}</button>
      </div>
      <p id="d-falha" role="alert" className="falhou">{falha}</p>
      {segundo && (
        <div className="opcoes">
          <div><label htmlFor="d-quanto2">Mais dano</label><input id="d-quanto2" maxLength={60} placeholder="1d6" value={segundo.quanto} onChange={(e) => setSegundo({ ...segundo, quanto: e.target.value })} onKeyDown={enter(golpear)} /></div>
          <div><label htmlFor="d-tipo2">Tipo do segundo</label>{Tipos({ id: "d-tipo2", value: segundo.tipo, onChange: (e) => setSegundo({ ...segundo, tipo: e.target.value }) })}</div>
        </div>
      )}
      <div className="md defesas">{Object.entries(defesas).map(([t, v]) => <p key={t}><b>{t}: </b>{v}</p>)}</div>
      <div className="opcoes">
        <div><label htmlFor="d-pv">PV agora</label><Gravavel numero min={0} id="d-pv" valor={pv} gravar={mudarPv} disabled={parado} /></div>
        <div><label htmlFor="d-cond">Condição</label>
          <select id="d-cond" value={nova} onChange={(e) => setNova(e.target.value)} onKeyDown={enter(porCondicao)}>
            <option value="">Escolher…</option>
            {lista.filter((c) => !(c.chave in condicoes)).map((c) => <option key={c.chave} value={c.chave}>{c.nome}{c.imune && " (imune)"}</option>)}
          </select></div>
        {nova && emLuta && <div><label htmlFor="d-rodadas">Rodadas</label><input id="d-rodadas" type="number" className="iniciativa" min={1} max={99} placeholder="sem fim" title="1 minuto são 10 rodadas" value={rodadas} onChange={(e) => setRodadas(e.target.value)} onKeyDown={enter(porCondicao)} /></div>}
        <Botao disabled={!nova} acao={porCondicao}>Pôr condição</Botao>
      </div>
      <div className="marcas">
        {Object.entries(condicoes).map(([k, nivel]) => {
          const c = lista.find((x) => x.chave === k), cansaco = k === "exhaustion";
          return (
            <p key={k}>
              <b>{c.nome}{cansaco && ` ${nivel}`}{prazoDito(prazos?.[k])}</b> {c.efeito}{" "}
              {cansaco && nivel < 6 && <Botao acao={() => marcar(k, nivel + 1)}>Subir nível</Botao>}
              {cansaco && nivel > 1 && <Botao acao={() => marcar(k, nivel - 1)}>Baixar nível</Botao>}
              <Botao acao={() => marcar(k, 0)}>Tirar</Botao>
            </p>
          );
        })}
      </div>
    </>
  );
}
