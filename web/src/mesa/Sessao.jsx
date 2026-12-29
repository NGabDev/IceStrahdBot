import { useCallback, useEffect, useRef, useState } from "react";
import { Abas, Botao, ComCerteza, Gravavel, largarRascunho, lerRascunho, pedir, porRascunho, useMesa, useRascunho } from "./comum.jsx";
import Owlbear from "./Owlbear.jsx";
import { Historico } from "./Registro.jsx";

const diaBonito = (d) => (d ? d.split("-").reverse().join("/") : "sem data");
const hoje = () => { const d = new Date(); return [d.getFullYear(), d.getMonth() + 1, d.getDate()].map((n) => String(n).padStart(2, "0")).join("-"); };

/** Grava sozinho quando você para de digitar, um pedido de cada vez, e nunca joga fora o que não gravou. */
function Notas({ s, mandar }) {
  const guarda = `notas|${s.id}`, [texto, setTexto] = useState(() => lerRascunho(guarda) ?? s.notas), [estado, setEstado] = useState("");
  const atual = useRef(texto), gravado = useRef(s.notas), indo = useRef(false), relogio = useRef(0);
  const gravar = useCallback(async () => {
    clearTimeout(relogio.current);
    if (indo.current) return;
    indo.current = true;
    let falha = "";
    while (!falha && atual.current !== gravado.current) {
      const vai = atual.current;
      setEstado("Gravando…");
      if (await mandar("sessao_guardar", { id: s.id, notas: vai }, (m) => { falha = m || "Sem resposta."; })) { gravado.current = vai; if (lerRascunho(guarda) === vai) largarRascunho(guarda); }
      else falha ||= "Sem resposta.";
    }
    indo.current = false;
    setEstado(falha ? `Não gravou: ${falha} O texto continua aqui.` : gravado.current === s.notas && !gravado.current ? "" : "Gravado");
  }, [s.id, mandar]); // eslint-disable-line
  const ultimo = useRef(gravar);
  ultimo.current = gravar;
  useEffect(() => {
    const segurar = (e) => { if (atual.current !== gravado.current) e.preventDefault(); };
    addEventListener("beforeunload", segurar);
    if (atual.current !== gravado.current) ultimo.current(); // saiu da área antes de gravar: continua daqui
    return () => { removeEventListener("beforeunload", segurar); ultimo.current(); };
  }, []);
  const mudar = (e) => { setTexto(e.target.value); atual.current = e.target.value; porRascunho(guarda, e.target.value); setEstado("Escrevendo…"); clearTimeout(relogio.current); relogio.current = setTimeout(gravar, 1500); };
  return (
    <>
      <label htmlFor="s-notas">Anotações (só você vê)</label>
      <textarea id="s-notas" rows={18} maxLength={50000} placeholder="O que aconteceu, o que ficou em aberto, nomes inventados na hora" value={texto} onChange={mudar} onBlur={gravar} />
      <p role="status" className={estado.startsWith("Não") ? "falhou" : "salvo"}>{estado}</p>
    </>
  );
}

function Itens({ itens, sessoes, sessao, mandar }) {
  const { estado } = useMesa(), [novo, setNovo] = useRascunho("sessao|item", ""), [com, setCom] = useRascunho("sessao|com", ""), [falha, setFalha] = useState("");
  const nomes = estado.fichas.map((f) => f.nome);
  const donos = (atual) => [...new Set([...nomes, "O grupo", ...(atual ? [atual] : [])])].map((n) => <option key={n} value={n}>{n}</option>);
  const guardar = async (e) => {
    e.preventDefault();
    setFalha("");
    if (await mandar("item_guardar", { o_que: novo, com, sessao: sessao?.id ?? 0 }, setFalha)) setNovo("");
  };
  return (
    <>
      <p className="dica">Aqui é só a sua lista. Para o item entrar na ficha, quem joga anota no Ice5e.</p>
      <form className="opcoes" autoComplete="off" onSubmit={guardar}>
        <div><label htmlFor="i-novo">Item entregue</label><input id="i-novo" className="largo" maxLength={200} value={novo} onChange={(e) => setNovo(e.target.value)} /></div>
        <div><label htmlFor="i-com">Com quem ficou</label><select id="i-com" value={com} onChange={(e) => setCom(e.target.value)}><option value="">Ninguém ainda</option>{donos(com)}</select></div>
        <button className="cheio">Anotar item</button>
      </form>
      <p role="alert" className="falhou">{falha}</p>
      <ul className="caderno">{[...itens].reverse().map((i) => (
        <li key={i.id}>
          <span><b>{i.o_que}</b><small>{sessoes.find((s) => s.id === i.sessao)?.nome ?? "sem sessão"}</small></span>
          <select aria-label={`Com quem está: ${i.o_que}`} value={i.com} onChange={(e) => mandar("item_guardar", { id: i.id, com: e.target.value })}><option value="">Ninguém ainda</option>{donos(i.com)}</select>
          <ComCerteza pergunta="Apagar o item?" acao={() => mandar("item_apagar", { id: i.id })}>Apagar</ComCerteza>
        </li>
      ))}</ul>
      {!itens.length && <p className="vazio">Nenhum item anotado.</p>}
    </>
  );
}

function Lembretes({ lembretes, mandar }) {
  const [novo, setNovo] = useRascunho("sessao|lembrete", ""), [falha, setFalha] = useState("");
  const guardar = async (e) => { e.preventDefault(); setFalha(""); if (await mandar("lembrete_guardar", { o_que: novo }, setFalha)) setNovo(""); };
  return (
    <>
      <h2>Lembretes</h2>
      <form autoComplete="off" onSubmit={guardar}><label htmlFor="l-novo">Não esquecer de</label><div className="filtros"><input id="l-novo" maxLength={200} value={novo} onChange={(e) => setNovo(e.target.value)} /><button>Guardar</button></div></form>
      <p role="alert" className="falhou">{falha}</p>
      <ul className="caderno">{[...lembretes].sort((a, b) => a.feito - b.feito || b.id - a.id).map((l) => (
        <li key={l.id} className={l.feito ? "feito" : ""}>
          <label><input type="checkbox" checked={!!l.feito} onChange={() => mandar("lembrete_guardar", { id: l.id, feito: l.feito ? 0 : 1 })} /> <span>{l.o_que}</span></label>
          {l.feito ? <ComCerteza pergunta="Apagar o lembrete?" acao={() => mandar("lembrete_apagar", { id: l.id })}>Apagar</ComCerteza> : null}
        </li>
      ))}</ul>
    </>
  );
}

/** O caderno do Mestre: anotações, itens entregues, lembretes e tudo o que já foi rolado. */
export default function Sessao() {
  const { fazer, erro } = useMesa(), [dados, setDados] = useState(null), [qual, setQual] = useRascunho("sessao|qual", 0), [aba, setAba] = useRascunho("sessao|aba", "Anotações");
  const reler = useCallback(() => pedir("sessoes").then(setDados, erro), [erro]);
  useEffect(() => { reler(); }, [reler]);
  const mandar = useCallback(async (comando, campos, falhou) => {
    const r = await fazer(comando, campos, { quieto: true, falhou });
    if (r) await reler();
    return r;
  }, [fazer, reler]);
  if (!dados) return <main className="area"><p role="status">Abrindo o caderno…</p></main>;
  const lista = [...dados.sessoes].sort((a, b) => b.dia.localeCompare(a.dia) || b.id - a.id), s = lista.find((x) => x.id === qual) ?? lista[0];
  const criar = async () => { if (await mandar("sessao_guardar", { nome: `Sessão ${dados.sessoes.length + 1}`, dia: hoje() })) { setQual(0); setAba("Anotações"); } };
  return (
    <main className="area fichas">
      <section className="lista" aria-label="Sessões e lembretes">
        <div className="titulo"><h2>Sessões</h2><Botao className="cheio" acao={criar}>Nova sessão</Botao></div>
        <ul>{lista.map((x) => (
          <li key={x.id}><button type="button" aria-current={x === s || undefined} onClick={() => { setQual(x.id); setAba("Anotações"); }}><span><b>{x.nome}</b><small>{diaBonito(x.dia)}</small></span></button></li>
        ))}</ul>
        <Lembretes lembretes={dados.lembretes} mandar={mandar} />
      </section>
      <section className="detalhe" aria-label={aba}>
        <Abas nomes={["Anotações", "Itens", "Histórico", "Owlbear"]} atual={aba} mudar={setAba} />
        {aba === "Anotações" && (s ? <div key={s.id}>
          <div className="opcoes">
            <div><label htmlFor="s-nome">Nome</label><Gravavel id="s-nome" className="largo" maxLength={80} valor={s.nome} gravar={(nome, falhou) => mandar("sessao_guardar", { id: s.id, nome }, falhou)} /></div>
            <div><label htmlFor="s-dia">Dia</label><input id="s-dia" type="date" value={s.dia} onChange={(e) => e.target.value && mandar("sessao_guardar", { id: s.id, dia: e.target.value })} /></div>
          </div>
          <Notas s={s} mandar={mandar} />
          <ComCerteza pergunta={`Apagar ${s.nome} e as anotações?`} acao={() => mandar("sessao_apagar", { id: s.id })}>Apagar sessão</ComCerteza>
        </div> : <p className="vazio">Nenhuma sessão ainda. Use <b>Nova sessão</b> para começar a anotar.</p>)}
        {aba === "Itens" && <Itens {...{ itens: dados.itens, sessoes: dados.sessoes, sessao: s, mandar }} />}
        {aba === "Histórico" && <Historico />}
        {aba === "Owlbear" && <Owlbear />}
      </section>
    </main>
  );
}
