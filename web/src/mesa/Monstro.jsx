import { useEffect, useRef } from "react";
import { participantes } from "./Faixa.jsx";
import Explicado from "./Descricao.jsx";
import Pesa from "./Pesa.jsx";
import { Abas, AtaqueDoTurno, Botao, ComCerteza, Gravavel, Grupo, sinal, Texto, turnoDe, useMesa, useMonstro, useRascunho, VANTAGENS } from "./comum.jsx";

const SIGLAS = { strength: "FOR", dexterity: "DES", constitution: "CON", intelligence: "INT", wisdom: "SAB", charisma: "CAR" };

const TODOS = "todos";
const Marcas = ({ rotulo, opcoes, marcadas, mudar }) => (
  <div className="grupo solto" role="group" aria-label={rotulo}>{opcoes.map(([k, nome]) => <button key={k} type="button" aria-pressed={marcadas.includes(k)} onClick={() => mudar(marcadas.includes(k) ? marcadas.filter((x) => x !== k) : [...marcadas, k])}>{nome}</button>)}</div>
);

/** Turno rápido: quem do grupo ataca, em quem, e como sai o dano. Os botões de ataque são os de sempre. */
function Rapido({ f, r, setR, alvos }) {
  const { estado } = useMesa(), por = (k) => (v) => setR({ ...r, [k]: v }), monstros = alvos.filter((a) => a.monstro), par = (a) => [a.k, a.nome];
  return (
    <div className="rapido">
      <div className="opcoes">
        <div><label>Atacam (toque para tirar um)</label><Marcas rotulo="Atacam" opcoes={f.pv.flatMap((p, k) => (p === 0 ? [] : [[k, `${k + 1}º`]]))} marcadas={r.quais} mudar={por("quais")} /></div>
        <div><label>Dano</label><Grupo rotulo="Dano" opcoes={[[false, "Rolar"], [true, "Médio"]]} valor={r.medio} mudar={por("medio")} /></div>
      </div>
      <div><label>Em quem? Com mais de um marcado, a Mesa sorteia</label><Marcas rotulo="Em quem" opcoes={alvos.filter((a) => !a.monstro).map(par)} marcadas={r.alvos} mudar={por("alvos")} /></div>
      {monstros.length > 0 && <details open={monstros.some((a) => r.alvos.includes(a.k)) || undefined}><summary>Atacar outro monstro?</summary><Marcas rotulo="Outros monstros" opcoes={monstros.map(par)} marcadas={r.alvos} mudar={por("alvos")} /></details>}
      {monstros.some((a) => a.defende && r.alvos.includes(a.k)) && <div><label htmlFor="r-origem">O golpe veio de</label><select id="r-origem" value={r.origem} onChange={(e) => por("origem")(e.target.value)}>{Object.entries(estado.origens).map(([k, nome]) => <option key={k} value={k}>{nome}</option>)}</select></div>}
      <p className="dica">{r.alvos.length ? "O ataque já tira os PV. Um Desfazer volta todos." : "Marque ao menos um alvo para atacar."}</p>
    </div>
  );
}

/** O que saiu, para ler em voz alta. Os dados ficam guardados embaixo. */
function Saiu({ texto }) {
  const linhas = texto.split("\n"), dados = linhas.filter((l) => l.startsWith("-# ")), quadro = useRef(null);
  useEffect(() => { quadro.current.scrollIntoView({ block: "nearest" }); }, [texto]);
  return <div className="md saiu" role="status" ref={quadro}><Texto>{linhas.filter((l) => !l.startsWith("-# ")).join("\n")}</Texto><details><summary>Ver os dados</summary><Texto>{dados.join("\n")}</Texto></details></div>;
}

function Ataques({ f, usar }) {
  const { canal, estado } = useMesa(), noTurno = (o_que) => `luta|${o_que}|${turnoDe(estado.combate)}|m:${f.nome}`;
  const [modo, setModo] = useRascunho(noTurno("vantagem"), 0);
  const [qual, setQual] = useRascunho(noTurno("qual"), 0); // qual dos ataques do turno vem agora; igual a f.ataques, já fez todos
  const [n, setN] = useRascunho(noTurno("quem"), Math.max(0, f.pv.findIndex((p) => p !== 0)));
  const [rapido, setR] = useRascunho(noTurno("rapido"), { quais: f.pv.flatMap((p, k) => (p === 0 ? [] : [k])), alvos: [], medio: false, origem: "comum" });
  const [saiu, setSaiu] = useRascunho(noTurno("saiu"), "");
  const alvos = participantes(estado).filter((p) => p.nome !== f.nome || !p.monstro).flatMap((p) => p.vidas.flatMap(([pv], k) => (pv === 0 ? [] : [{ k: `${p.quem}|${k}`, quem: p.quem, n: k, nome: p.vidas.length > 1 ? `${p.nome} (${k + 1}º)` : p.nome, monstro: !!p.monstro, defende: p.monstro?.defende }])));
  const r = { ...rapido, quais: rapido.quais.filter((k) => f.pv[k] !== 0), alvos: rapido.alvos.filter((k) => alvos.some((a) => a.k === k)) }; // quem caiu sai da marca
  const todos = n === TODOS && f.pv.length > 1, feito = () => { setModo(0); setQual((q) => Math.min(q + 1, f.ataques)); };
  const botoes = useRef(null), pronto = todos && r.alvos.length > 0;
  useEffect(() => { if (pronto) botoes.current?.scrollIntoView({ block: "nearest" }); }, [pronto]); // marcou alguém: o ataque tem de estar à vista
  const atacarTodos = async (golpe, opcao) => {
    const foi = await usar("monstros_atacar", { golpe, opcao, vantagem: modo, medio: r.medio, origem: r.origem, quais: r.quais, alvos: alvos.filter((a) => r.alvos.includes(a.k)).map(({ quem, n: k }) => ({ quem, n: k })) }, canal);
    if (foi) { setSaiu(foi.mensagens[0].texto); feito(); }
  };
  if (!f.golpes.length && !f.acoes.length) return <p className="dica">Não achei ataque no texto. Na aba <b>Ficha</b>, escreva assim: <b>Clava:</b> +4 para acertar. Acerto: 1d6+2 de concussão.</p>;
  const golpe = (g, i, opcao, nome) => (
    <Explicado key={`${i}-${opcao}`} titulo={g.nome} texto={g.texto} disabled={todos && !(r.alvos.length && r.quais.length)} acao={async () => { if (todos) await atacarTodos(i, opcao); else if (await usar("monstro_atacar", { golpe: i, quem: n, vantagem: modo, opcao }, canal)) feito(); }}>
      <b>{nome}</b><span className="conta"><span>{sinal(g.acerto)}</span><span>{(opcao ? g.outros[opcao - 1].danos : g.danos).map(([d, t]) => `${d} ${t}`).join(" · ")}</span></span>
    </Explicado>
  );
  return (
    <>
      <div className="opcoes">
        {f.pv.length > 1 && <div><label>Quem ataca</label><Grupo rotulo="Quem ataca" opcoes={[...f.pv.map((p, k) => [k, `${k + 1}º`, p === 0]), [TODOS, "Todos"]]} valor={n} mudar={(k) => { setN(k); setQual(0); }} /></div>}
        {f.ataques > 1 && <AtaqueDoTurno total={f.ataques} qual={qual} mudar={setQual} />}
        <div><label>Próxima rolagem</label><Grupo rotulo="Vantagem na próxima rolagem" opcoes={VANTAGENS} valor={modo} mudar={setModo} /></div>
      </div>
      {todos ? <Rapido f={f} r={r} setR={setR} alvos={alvos} /> : <Pesa ataca={estado.combate.monstros.find((m) => m.nome === f.nome)?.pesa[n]?.ataca} />}
      <div className="golpes" ref={botoes}>{f.golpes.flatMap((g, i) => [golpe(g, i, 0, g.nome), ...g.outros.map((o, k) => golpe(g, i, k + 1, `${g.nome} (${o.quando || "outro dano"})`))])}</div>
      {todos && saiu && <Saiu texto={saiu} />}
      {!todos && f.acoes.length > 0 && <><h3>Pedem teste de quem foi atingido</h3><div className="golpes acoes">{f.acoes.map((a, i) => (
        <Explicado key={i} titulo={a.nome} texto={a.texto} acao={() => usar("monstro_acao", { acao: i, quem: n }, canal)}>
          <b>{a.nome}</b><span>{SIGLAS[a.atributo]} CD {a.cd}{a.danos.map(([d, t]) => ` · ${d} ${t}`).join("")}{a.quando && ` · ${a.quando}`}</span>
        </Explicado>))}</div></>}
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
