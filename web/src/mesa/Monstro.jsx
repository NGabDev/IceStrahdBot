import { useCallback, useEffect, useState } from "react";
import { Botao, ComCerteza, Gravavel, Grupo, pedir, sinal, Texto, useMesa, VANTAGENS } from "./comum.jsx";

function Ataques({ f, usar, canal }) {
  const [quem, setQuem] = useState(0);
  const [modo, setModo] = useState(0);
  const vivo = f.pv.findIndex((p) => p !== 0);
  const age = f.pv[quem] === 0 && vivo >= 0 ? vivo : Math.min(quem, f.pv.length - 1); // o que atacava caiu: passa para o próximo
  if (!f.golpes.length) return <p className="dica">Não achei ataque no texto. Escreva assim, na ficha: <b>Clava:</b> +4 para acertar. Acerto: 1d6+2 de concussão.</p>;
  const golpe = (g, i, opcao, nome) => (
    <Botao key={`${i}-${opcao}`} acao={async () => { if (await usar("monstro_atacar", { golpe: i, quem: age, vantagem: modo, opcao }, canal)) setModo(0); }}>
      <span>{nome}</span><i>{sinal(g.acerto)}{(opcao ? g.outros[opcao - 1].danos : g.danos).map(([d, t]) => ` · ${d} ${t}`).join("")}</i>
    </Botao>
  );
  return (
    <>
      <div className="opcoes">
        {f.pv.length > 1 && <div><label>Quem ataca</label><Grupo rotulo="Quem ataca" opcoes={f.pv.map((p, n) => [n, `${n + 1}º`, p === 0])} valor={age} mudar={setQuem} /></div>}
        <div><label>Próximo ataque</label><Grupo rotulo="Vantagem" opcoes={VANTAGENS} valor={modo} mudar={setModo} /></div>
      </div>
      <div className="botoes golpes">
        {f.golpes.flatMap((g, i) => [golpe(g, i, 0, g.nome), ...g.outros.map((o, k) => golpe(g, i, k + 1, `${g.nome} (${o.quando || "outro dano"})`))])}
      </div>
    </>
  );
}

/** Um do grupo: vida, dano com tipo e condições. */
function Individuo({ f, n, usar, gravar }) {
  const { erro } = useMesa();
  const [quanto, setQuanto] = useState("");
  const [tipo, setTipo] = useState("");
  const [origem, setOrigem] = useState(Object.keys(f.origens)[0]);
  const [segundo, setSegundo] = useState(null); // { quanto, tipo } quando o golpe tem dois tipos
  const parado = !f.pv_maximo, qual = `${n + 1}º`, condicoes = f.condicoes[n];
  const mudarPv = (v) => gravar({ pv: f.pv.map((p, k) => (k === n ? v : p)) });
  const ferir = async () => {
    const partes = [{ quanto, tipo }, segundo].filter((p) => p?.quanto.trim()).map((p) => ({ ...p, quanto: p.quanto.trim() }));
    if (partes.length && await usar("monstro_dano", { quem: n, partes, origem })) { setQuanto(""); if (segundo) setSegundo({ ...segundo, quanto: "" }); }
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
    <div className={`alvo ${f.pv[n] === 0 ? "caiu" : ""}`}>
      <div className="vida">
        {f.pv.length > 1 && <b>{qual}</b>}
        <Gravavel numero min={0} aria-label={`PV atual do ${qual}`} valor={f.pv[n]} gravar={mudarPv} disabled={parado} />
        <span>{parado ? "preencha o PV máximo" : `de ${f.pv_maximo}`}</span>
        <input maxLength={60} placeholder="8 ou 2d6+3" aria-label={`Dano ou cura no ${qual}`} value={quanto} disabled={parado} onChange={(e) => setQuanto(e.target.value)} onKeyDown={enter} />
        {Tipos({ "aria-label": "Tipo de dano", value: tipo, onChange: (e) => setTipo(e.target.value) })}
        <select aria-label="De onde veio o dano" value={origem} onChange={(e) => setOrigem(e.target.value)}>{Object.entries(f.origens).map(([k, nome]) => <option key={k} value={k}>{nome}</option>)}</select>
        <Botao disabled={parado} acao={ferir}>Dano</Botao>
        <Botao disabled={parado} acao={curar}>Cura</Botao>
        <button type="button" className="leve" title="Um golpe com dois tipos de dano" onClick={() => setSegundo(segundo ? null : { quanto: "", tipo: "" })}>{segundo ? "− um tipo só" : "+ outro tipo"}</button>
        <select aria-label={`Pôr condição no ${qual}`} value="" onChange={(e) => e.target.value && marcar(e.target.value, 1)}>
          <option value="">+ Condição</option>
          {f.lista_condicoes.filter((c) => !(c.chave in condicoes)).map((c) => <option key={c.chave} value={c.chave}>{c.nome}{c.imune && " (imune)"}</option>)}
        </select>
      </div>
      {segundo && (
        <div className="vida">
          <input maxLength={60} placeholder="mais 1d6" aria-label="Segundo dano" value={segundo.quanto} onChange={(e) => setSegundo({ ...segundo, quanto: e.target.value })} onKeyDown={enter} />
          {Tipos({ "aria-label": "Tipo do segundo dano", value: segundo.tipo, onChange: (e) => setSegundo({ ...segundo, tipo: e.target.value }) })}
        </div>
      )}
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
    </div>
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
  const reler = useCallback(async () => {
    try { setF(await pedir("monstro", { filtros: { nome } })); } catch (e) { erro(e); }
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
      <div className="topo"><strong>{nome}</strong>{f && <span>{f.de}</span>}<span role="status" className="foi">{salvo && "Gravado"}</span></div>
      <nav className="abas"><button type="button" onClick={voltar}>← Voltar aos personagens</button></nav>
      {!f ? <p className="dica" role="status">Abrindo a ficha…</p> : (
        <>
          <div className="opcoes">
            {campo("nome", "Nome que a mesa vê", { maxLength: 60, className: "largo" })}
            {campo("ca", "CA", { numero: true })}
            {campo("pv_maximo", "PV máximo", { numero: true })}
            {campo("bonus", "Bônus de iniciativa", { numero: true })}
            {campo("total", "Iniciativa rolada", { numero: true, placeholder: "ainda não" })}
            <Botao acao={() => usar("monstro_iniciativa", {}, canal)}>Rolar iniciativa</Botao>
          </div>
          <h3>Ataques</h3>
          <Ataques f={f} usar={usar} canal={canal} />
          <h3>Vida, dano e condições</h3>
          <div className="md">{Object.entries(f.defesas).map(([t, v]) => <p key={t}><b>{t}: </b>{v}</p>)}</div>
          {f.pv.map((_, n) => <Individuo key={n} f={f} n={n} usar={usar} gravar={gravar} />)}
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
