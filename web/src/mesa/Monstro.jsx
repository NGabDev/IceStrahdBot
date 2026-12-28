import { useCallback, useEffect, useState } from "react";
import { Botao, ComCerteza, Escudo, Gravavel, Grupo, pedir, sinal, Texto, useMesa, VANTAGENS, Vida } from "./comum.jsx";

function Ataques({ f, n, usar, canal }) {
  const [modo, setModo] = useState(0);
  if (!f.golpes.length) return <p className="dica">Não achei ataque no texto. Escreva assim, na ficha: <b>Clava:</b> +4 para acertar. Acerto: 1d6+2 de concussão.</p>;
  const golpe = (g, i, opcao, nome) => (
    <Botao key={`${i}-${opcao}`} acao={async () => { if (await usar("monstro_atacar", { golpe: i, quem: n, vantagem: modo, opcao }, canal)) setModo(0); }}>
      <span>{nome}</span><i>{sinal(g.acerto)}{(opcao ? g.outros[opcao - 1].danos : g.danos).map(([d, t]) => ` · ${d} ${t}`).join("")}</i>
    </Botao>
  );
  return (
    <>
      <Grupo rotulo="Vantagem no próximo ataque" opcoes={VANTAGENS} valor={modo} mudar={setModo} />
      <div className="botoes armas">
        {f.golpes.flatMap((g, i) => [golpe(g, i, 0, g.nome), ...g.outros.map((o, k) => golpe(g, i, k + 1, `${g.nome} (${o.quando || "outro dano"})`))])}
      </div>
      {f.pv[n] === 0 && <p className="cond">Este está com 0 PV.</p>}
    </>
  );
}

/** Dano, cura e condições de um só. Num grupo, é o que está escolhido no alto da ficha. */
function Sofrer({ f, n, usar, gravar }) {
  const { erro } = useMesa();
  const [quanto, setQuanto] = useState("");
  const [tipo, setTipo] = useState("");
  const [origem, setOrigem] = useState(Object.keys(f.origens)[0]);
  const [segundo, setSegundo] = useState(null); // { quanto, tipo } quando o golpe tem dois tipos
  const parado = !f.pv_maximo, condicoes = f.condicoes[n], temDefesa = Object.keys(f.defesas).length > 0;
  const mudarPv = (v) => gravar({ pv: f.pv.map((p, k) => (k === n ? v : p)) });
  const ferir = async () => {
    const partes = [{ quanto, tipo }, segundo].filter((p) => p?.quanto.trim()).map((p) => ({ ...p, quanto: p.quanto.trim() }));
    if (!partes.length) return erro(new Error("Escreva quanto de dano: um número, como 8, ou dados, como 2d6+3."));
    if (await usar("monstro_dano", { quem: n, partes, origem })) { setQuanto(""); if (segundo) setSegundo({ ...segundo, quanto: "" }); }
  };
  const curar = async () => {
    const q = Math.trunc(Number(quanto));
    if (!(q > 0)) return erro(new Error("Para curar, escreva só o número de PV."));
    if (await mudarPv(Math.min(f.pv_maximo, f.pv[n] + q))) setQuanto("");
  };
  const marcar = (condicao, nivel) => usar("monstro_condicao", { quem: n, condicao, nivel });
  const Tipos = (props) => <select {...props}><option value="">sem tipo</option>{f.tipos.map((t) => <option key={t}>{t}</option>)}</select>;
  const enter = (e) => { if (e.key === "Enter") ferir(); };
  return (
    <>
      {parado && <p className="dica">Para marcar dano, preencha o <b>PV máximo</b> em “Mudar nome, CA, PV e iniciativa”.</p>}
      <div className="opcoes">
        <div><label htmlFor="d-quanto">Dano ou cura</label><input id="d-quanto" maxLength={60} placeholder="8 ou 2d6+3" value={quanto} disabled={parado} onChange={(e) => setQuanto(e.target.value)} onKeyDown={enter} /></div>
        <div><label htmlFor="d-tipo">Tipo de dano</label>{Tipos({ id: "d-tipo", disabled: parado, value: tipo, onChange: (e) => setTipo(e.target.value) })}</div>
        {temDefesa && <div><label htmlFor="d-origem">De onde veio</label><select id="d-origem" disabled={parado} value={origem} onChange={(e) => setOrigem(e.target.value)}>{Object.entries(f.origens).map(([k, nome]) => <option key={k} value={k}>{nome}</option>)}</select></div>}
        <Botao className="principal" disabled={parado} acao={ferir}>Dar dano</Botao>
        <Botao disabled={parado} acao={curar}>Curar</Botao>
        <button type="button" className="leve" disabled={parado} title="Um golpe com dois tipos de dano" onClick={() => setSegundo(segundo ? null : { quanto: "", tipo: "" })}>{segundo ? "− Um tipo só" : "+ Outro tipo"}</button>
      </div>
      {segundo && (
        <div className="opcoes">
          <div><label htmlFor="d-quanto2">Mais dano</label><input id="d-quanto2" maxLength={60} placeholder="1d6" value={segundo.quanto} onChange={(e) => setSegundo({ ...segundo, quanto: e.target.value })} onKeyDown={enter} /></div>
          <div><label htmlFor="d-tipo2">Tipo do segundo</label>{Tipos({ id: "d-tipo2", value: segundo.tipo, onChange: (e) => setSegundo({ ...segundo, tipo: e.target.value }) })}</div>
        </div>
      )}
      <div className="md defesas">{Object.entries(f.defesas).map(([t, v]) => <p key={t}><b>{t}: </b>{v}</p>)}</div>
      <div className="opcoes">
        <div><label htmlFor="d-pv">PV agora</label><Gravavel numero min={0} id="d-pv" key={n} valor={f.pv[n]} gravar={mudarPv} disabled={parado} /></div>
        <div><label htmlFor="d-cond">Pôr condição</label>
          <select id="d-cond" value="" onChange={(e) => e.target.value && marcar(e.target.value, 1)}>
            <option value="">Escolher…</option>
            {f.lista_condicoes.filter((c) => !(c.chave in condicoes)).map((c) => <option key={c.chave} value={c.chave}>{c.nome}{c.imune && " (imune)"}</option>)}
          </select></div>
      </div>
      <div className="marcas">
        {Object.entries(condicoes).map(([k, nivel]) => {
          const c = f.lista_condicoes.find((x) => x.chave === k), cansaco = k === "exhaustion";
          return (
            <p key={k}>
              <b>{c.nome}{cansaco && ` ${nivel}`}</b> {c.efeito}{" "}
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

function Folha({ f, gravar }) {
  const [rascunho, setRascunho] = useState(null);
  if (rascunho !== null) return (
    <>
      <label htmlFor="m-texto">Texto da ficha</label>
      <p className="dica">Use **negrito** e comece a linha com - para fazer lista.</p>
      <textarea id="m-texto" rows={22} maxLength={20000} autoFocus value={rascunho} onChange={(e) => setRascunho(e.target.value)} />
      <div className="botoes">
        <Botao className="principal" acao={async () => { if (await gravar({ texto: rascunho })) setRascunho(null); }}>Gravar texto</Botao>
        <button type="button" onClick={() => setRascunho(null)}>Cancelar</button>
      </div>
    </>
  );
  return (
    <>
      <div className="botoes">
        <button type="button" onClick={() => setRascunho(f.texto)}>{f.texto ? "Editar o texto" : "Escrever a ficha"}</button>
        {f.texto_mudado && <ComCerteza pergunta="Perder o que você escreveu?" acao={() => gravar({ texto: null })}>Voltar ao original</ComCerteza>}
      </div>
      <div className="md folha"><Texto>{f.texto}</Texto></div>
    </>
  );
}

export default function Monstro({ nome, voltar }) {
  const { estado, canal, fazer, erro, abrirMonstro } = useMesa();
  const [f, setF] = useState(null);
  const [salvo, setSalvo] = useState(false);
  const [n, setN] = useState(0);
  const reler = useCallback(async () => {
    try { const r = await pedir("monstro", { filtros: { nome } });
      const dita = Object.fromEntries(r.lista_condicoes.map((c) => [c.chave, c.nome]));
      setF({ ...r, marcas: r.condicoes.map((c) => Object.keys(c).map((k) => dita[k]).join(", ")) });
     } catch (e) { erro(e); }
  }, [nome, erro]);
  useEffect(() => { reler(); }, [reler, estado]);
  useEffect(() => {
    if (!salvo) return;
    const relogio = setTimeout(() => setSalvo(false), 2500);
    return () => clearTimeout(relogio);
  }, [salvo]);
  // rolagens e contas aparecem nos resultados, à direita
  const usar = async (comando, campos, para = "") => {
    const r = await fazer(comando, { qual: nome, ...campos }, { para });
    if (r) await reler();
    return r;
  };
  const gravar = async (mudancas) => {
    const r = await fazer("monstro_editar", { qual: nome, ...mudancas }, { quieto: true, para: "", depois: () => { if (mudancas.nome) abrirMonstro(mudancas.nome.trim()); } });
    if (r && !mudancas.nome) { await reler(); setSalvo(true); }
    return r;
  };
  const campo = (chave, titulo, props) => (
    <div><label htmlFor={`m-${chave}`}>{titulo}</label><Gravavel id={`m-${chave}`} valor={f[chave]} gravar={(v) => gravar({ [chave]: v })} {...props} /></div>
  );
  return (
    <>
      <div className="topo">
        {f && <Escudo ca={f.ca} />}
        <div><strong>{nome}</strong><p>{f?.de} <span role="status" className="foi">{salvo && "Gravado"}</span></p></div>
        <button type="button" onClick={voltar}>Voltar aos personagens</button>
      </div>
      {!f ? <p className="dica" role="status">Abrindo a ficha…</p> : (
        <>
          <div className="alvos" role="group" aria-label={f.pv.length > 1 ? "Qual do grupo ataca ou sofre" : "Vida"}>
            {f.pv.map((p, k) => f.pv.length > 1
              ? <button key={k} type="button" aria-pressed={k === n} onClick={() => setN(k)}><Vida pv={p ?? 0} max={f.pv_maximo ?? 0} numero={k + 1} />{f.marcas[k] && <small className="cond">{f.marcas[k]}</small>}</button>
              : f.pv_maximo && <Vida key={k} pv={p} max={f.pv_maximo} />)}
          </div>
          {f.pv.length > 1 && <p className="dica">Escolha um do grupo: o ataque, o dano e a condição valem para o <b>{n + 1}º</b>.</p>}
          <h3>Ataques</h3>
          <Ataques f={f} n={n} usar={usar} canal={canal} />
          <h3>Dano e condições</h3>
          <Sofrer f={f} n={n} usar={usar} gravar={gravar} />
          <details>
            <summary>Mudar nome, CA, PV e iniciativa</summary>
            <div className="opcoes">
              {campo("nome", "Nome que a mesa vê", { maxLength: 60, className: "largo" })}
              {campo("ca", "CA", { numero: true })}
              {campo("pv_maximo", "PV máximo", { numero: true })}
              {campo("bonus", "Bônus de iniciativa", { numero: true })}
              {campo("total", "Iniciativa rolada", { numero: true, placeholder: "ainda não" })}
              <Botao acao={() => usar("monstro_iniciativa", {}, canal)}>Rolar iniciativa</Botao>
            </div>
          </details>
          <h3><label htmlFor="m-notas">Anotações (só você vê)</label></h3>
          <Gravavel area id="m-notas" rows={3} maxLength={2000} valor={f.notas} gravar={(notas) => gravar({ notas })} />
          <h3>Ficha</h3>
          <Folha f={f} gravar={gravar} />
          <p className="dica">Cada campo é gravado quando você sai dele. As mudanças valem só neste combate: o monstro original não muda.</p>
        </>
      )}
    </>
  );
}
