import { useEffect, useRef } from "react";
import Pesa from "./Pesa.jsx";
import { Abas, AtaqueDoTurno, Botao, ComCerteza, Gravavel, Grupo, sinal, Texto, turnoDe, useMesa, useMonstro, useRascunho, VANTAGENS } from "./comum.jsx";

const SIGLAS = { strength: "FOR", dexterity: "DES", constitution: "CON", intelligence: "INT", wisdom: "SAB", charisma: "CAR" };

function Ataques({ f, usar }) {
  const { canal, estado } = useMesa(), noTurno = (o_que) => `luta|${o_que}|${turnoDe(estado.combate)}|m:${f.nome}`;
  const [modo, setModo] = useRascunho(noTurno("vantagem"), 0);
  const [qual, setQual] = useRascunho(noTurno("qual"), 0); // qual dos ataques do turno vem agora; igual a f.ataques, já fez todos
  const [n, setN] = useRascunho(noTurno("quem"), Math.max(0, f.pv.findIndex((p) => p !== 0)));
  if (!f.golpes.length && !f.acoes.length) return <p className="dica">Não achei ataque no texto. Na aba <b>Ficha</b>, escreva assim: <b>Clava:</b> +4 para acertar. Acerto: 1d6+2 de concussão.</p>;
  const golpe = (g, i, opcao, nome) => (
    <Botao key={`${i}-${opcao}`} acao={async () => { if (await usar("monstro_atacar", { golpe: i, quem: n, vantagem: modo, opcao }, canal)) { setModo(0); setQual((q) => Math.min(q + 1, f.ataques)); } }}>
      <b>{nome}</b><span>{sinal(g.acerto)}{(opcao ? g.outros[opcao - 1].danos : g.danos).map(([d, t]) => ` · ${d} ${t}`).join("")}</span>
    </Botao>
  );
  return (
    <>
      <div className="opcoes">
        {f.pv.length > 1 && <div><label>Quem ataca</label><Grupo rotulo="Quem ataca" opcoes={f.pv.map((p, k) => [k, `${k + 1}º`, p === 0])} valor={n} mudar={(k) => { setN(k); setQual(0); }} /></div>}
        {f.ataques > 1 && <AtaqueDoTurno total={f.ataques} qual={qual} mudar={setQual} />}
        <div><label>Próxima rolagem</label><Grupo rotulo="Vantagem na próxima rolagem" opcoes={VANTAGENS} valor={modo} mudar={setModo} /></div>
      </div>
      <Pesa ataca={estado.combate.monstros.find((m) => m.nome === f.nome)?.pesa[n]?.ataca} />
      <div className="golpes">{f.golpes.flatMap((g, i) => [golpe(g, i, 0, g.nome), ...g.outros.map((o, k) => golpe(g, i, k + 1, `${g.nome} (${o.quando || "outro dano"})`))])}</div>
      {f.acoes.length > 0 && <><h3>Pedem teste de quem foi atingido</h3><div className="golpes acoes">{f.acoes.map((a, i) => (
        <Botao key={i} acao={() => usar("monstro_acao", { acao: i, quem: n }, canal)}>
          <b>{a.nome}</b><span>{SIGLAS[a.atributo]} CD {a.cd}{a.danos.map(([d, t]) => ` · ${d} ${t}`).join("")}{a.quando && ` · ${a.quando}`}</span>
        </Botao>))}</div></>}
      {f.multiplos && <p className="multiplos"><b>Ataques Múltiplos:</b> {f.multiplos.replace(/\*/g, "")}</p>}
    </>
  );
}

function Folha({ f, gravar }) {
  const [rascunho, setRascunho] = useRascunho(`luta|folha|m:${f.nome}`, null);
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
  const { canal } = useMesa();
  const { f, usar, gravar, salvo } = useMonstro(nome), abriu = useRef(false);
  useEffect(() => { if (f && !abriu.current) { abriu.current = true; if (!f.pv_maximo) setAba("Mudar"); } }, [f, setAba]); // sem ficha: já abre onde se põe PV e CA
  if (!f) return <p className="dica" role="status">Abrindo a ficha…</p>;
  const campo = (chave, titulo, props) => (
    <div><label htmlFor={`m-${chave}`}>{titulo}</label><Gravavel id={`m-${chave}`} valor={f[chave]} gravar={(v, falhou) => gravar({ [chave]: v }, falhou)} {...props} /></div>
  );
  return (
    <>
      <Abas nomes={["Ataques", "Ficha", "Mudar"]} atual={aba} mudar={setAba} />
      {aba === "Ataques" && <><Ataques f={f} usar={usar} /><label htmlFor="m-notas">Anotações (só você vê)</label><Gravavel area id="m-notas" rows={3} maxLength={2000} valor={f.notas} gravar={(notas, falhou) => gravar({ notas }, falhou)} /></>}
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
