import { useEffect, useRef, useState } from "react";
import Pesa from "./Pesa.jsx";
import { Abas, Botao, ComCerteza, Gravavel, Grupo, sinal, Texto, useMesa, useMonstro, VANTAGENS } from "./comum.jsx";

function Ataques({ f, usar }) {
  const { canal, estado } = useMesa();
  const [modo, setModo] = useState(0);
  const [qual, setQual] = useState(0); // qual dos ataques do turno vem agora; igual a f.ataques, já fez todos
  const [n, setN] = useState(() => Math.max(0, f.pv.findIndex((p) => p !== 0)));
  if (!f.golpes.length) return <p className="dica">Não achei ataque no texto. Na aba <b>Ficha</b>, escreva assim: <b>Clava:</b> +4 para acertar. Acerto: 1d6+2 de concussão.</p>;
  const golpe = (g, i, opcao, nome) => (
    <Botao key={`${i}-${opcao}`} acao={async () => { if (await usar("monstro_atacar", { golpe: i, quem: n, vantagem: modo, opcao }, canal)) { setModo(0); setQual((q) => Math.min(q + 1, f.ataques)); } }}>
      <b>{nome}</b><span>{sinal(g.acerto)}{(opcao ? g.outros[opcao - 1].danos : g.danos).map(([d, t]) => ` · ${d} ${t}`).join("")}</span>
    </Botao>
  );
  return (
    <>
      {f.multiplos && <p className="multiplos"><b>Ataques Múltiplos:</b> {f.multiplos.replace(/\*/g, "")}</p>}
      <div className="opcoes">
        {f.pv.length > 1 && <div><label>Quem ataca</label><Grupo rotulo="Quem ataca" opcoes={f.pv.map((p, k) => [k, `${k + 1}º`, p === 0])} valor={n} mudar={(k) => { setN(k); setQual(0); }} /></div>}
        {f.ataques > 1 && <div><label>Ataque do turno</label><Grupo rotulo="Ataque do turno" opcoes={Array.from({ length: f.ataques }, (_, k) => [k, `${k + 1}º${k < qual ? " feito" : ""}`])} valor={qual} mudar={setQual} /></div>}
        <div><label>Próxima rolagem</label><Grupo rotulo="Vantagem na próxima rolagem" opcoes={VANTAGENS} valor={modo} mudar={setModo} /></div>
      </div>
      <Pesa ataca={estado.combate.monstros.find((m) => m.nome === f.nome)?.pesa[n]?.ataca} />
      <div className="golpes">{f.golpes.flatMap((g, i) => [golpe(g, i, 0, g.nome), ...g.outros.map((o, k) => golpe(g, i, k + 1, `${g.nome} (${o.quando || "outro dano"})`))])}</div>
    </>
  );
}

function Folha({ f, gravar }) {
  const [rascunho, setRascunho] = useState(null);
  if (rascunho !== null) return (
    <>
      <label htmlFor="m-texto">Texto da ficha</label>
      <p className="dica">Use **negrito** e comece a linha com - para fazer lista.</p>
      <textarea id="m-texto" rows={18} maxLength={20000} autoFocus value={rascunho} onChange={(e) => setRascunho(e.target.value)} />
      <div className="botoes">
        <Botao className="cheio" acao={async () => { if (await gravar({ texto: rascunho })) setRascunho(null); }}>Gravar texto</Botao>
        <button type="button" onClick={() => setRascunho(null)}>Cancelar</button>
      </div>
    </>
  );
  return (
    <>
      <div className="md folha"><Texto>{f.texto}</Texto></div>
      <div className="botoes">
        <button type="button" onClick={() => setRascunho(f.texto)}>{f.texto ? "Editar o texto" : "Escrever a ficha"}</button>
        {f.texto_mudado && <ComCerteza pergunta="Perder o que você escreveu?" acao={() => gravar({ texto: null })}>Voltar ao original</ComCerteza>}
      </div>
    </>
  );
}

/** O monstro como quem age. Dano e condições ficam do outro lado do palco, em Alvo. */
export default function Monstro({ nome, aba, setAba }) {
  const { canal, estado: { combate: c } } = useMesa();
  const { f, usar, gravar, salvo } = useMonstro(nome), abriu = useRef(false);
  useEffect(() => { if (f && !abriu.current) { abriu.current = true; if (!f.pv_maximo) setAba("Mudar"); } }, [f, setAba]); // sem ficha: já abre onde se põe PV e CA
  if (!f) return <p className="dica" role="status">Abrindo a ficha…</p>;
  const campo = (chave, titulo, props) => (
    <div><label htmlFor={`m-${chave}`}>{titulo}</label><Gravavel id={`m-${chave}`} valor={f[chave]} gravar={(v, falhou) => gravar({ [chave]: v }, falhou)} {...props} /></div>
  );
  return (
    <>
      <Abas nomes={["Ataques", "Ficha", "Mudar"]} atual={aba} mudar={setAba} />
      {aba === "Ataques" && <><Ataques key={`${c.rodada}-${c.vez}`} f={f} usar={usar} /><label htmlFor="m-notas">Anotações (só você vê)</label><Gravavel area id="m-notas" rows={3} maxLength={2000} valor={f.notas} gravar={(notas, falhou) => gravar({ notas }, falhou)} /></>}
      {aba === "Ficha" && <Folha f={f} gravar={gravar} />}
      {aba === "Mudar" && (
        <>
          <div className="opcoes">
            {campo("nome", "Nome que a mesa vê", { maxLength: 60, className: "largo" })}
            {campo("ca", "CA", { numero: true })}
            {campo("pv_maximo", "PV máximo", { numero: true })}
            {campo("bonus", "Bônus de iniciativa", { numero: true })}
            {campo("total", "Iniciativa rolada", { numero: true, placeholder: "ainda não" })}
            <Botao acao={() => usar("monstro_iniciativa", {}, canal)}>Rolar iniciativa</Botao>
          </div>
          <p className="dica">Cada campo é gravado quando você sai dele. Vale só neste combate: o monstro original não muda.</p>
        </>
      )}
      <p role="status" className="salvo">{salvo && "Gravado"}</p>
    </>
  );
}
