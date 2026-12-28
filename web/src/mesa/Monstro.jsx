import { useCallback, useEffect, useRef, useState } from "react";
import Sofrer from "./Sofrer.jsx";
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
      {f.pv[n] === 0 && <p className="cond">Este está fora de combate, com 0 PV.</p>}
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
  const escolheu = useRef(false);
  const reler = useCallback(async () => {
    try { const r = await pedir("monstro", { filtros: { nome } });
      const dita = Object.fromEntries(r.lista_condicoes.map((c) => [c.chave, c.nome]));
      if (!escolheu.current) { escolheu.current = true; setN(Math.max(0, r.pv.findIndex((p) => p !== 0))); } // abre no primeiro de pé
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
  const usar = async (comando, campos, para = "", falhou) => {
    const r = await fazer(comando, { qual: nome, ...campos }, { para, falhou });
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
  const [semFicha, setSemFicha] = useState(false); // capanga sem ficha: já abre onde se põe PV e CA
  useEffect(() => { if (f && !f.pv_maximo) setSemFicha(true); }, [f]);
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
          {!f.pv_maximo && <p className="dica">Para marcar dano, preencha o <b>PV máximo</b> logo abaixo.</p>}
          <Sofrer key={n} pv={f.pv[n]} max={f.pv_maximo} tipos={f.tipos} lista={f.lista_condicoes} condicoes={f.condicoes[n]} origens={f.origens} defesas={f.defesas}
            ferir={(partes, origem, falhou) => usar("monstro_dano", { quem: n, partes, origem }, "", falhou)}
            mudarPv={(v) => gravar({ pv: f.pv.map((p, k) => (k === n ? v : p)) })}
            marcar={(condicao, nivel) => usar("monstro_condicao", { quem: n, condicao, nivel })} />
          <details open={semFicha || undefined}>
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
