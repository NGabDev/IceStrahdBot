import { useCallback, useEffect, useRef, useState } from "react";
import { useOwlbear } from "./obr.js";
import { acharCodigo, consultar, esperar, haQuanto, tamanho } from "./ritmo.js";

const NADA = { situacao: "abrindo", dados: null, falhas: 0, quando: 0, parou: false }, FOLEGO = 4000;
const oQueConta = (dados) => JSON.stringify({ ...dados, mudou_ha: 0 });

/** A ordem, relida no ritmo de ritmo.js. Parada, volta quando a pessoa abre a janelinha, volta para a aba ou passa o mouse. */
function useOrdem(codigo, aberta) {
  const [e, setE] = useState(NADA), atual = useRef(NADA), relogio = useRef(0), vez = useRef(0), indo = useRef(false), ultima = useRef(0), sinal = useRef(0);
  const parar = () => { clearTimeout(relogio.current); relogio.current = 0; };
  const ler = useCallback(async () => {
    const minha = ++vez.current;
    parar();
    indo.current = true;
    const r = await consultar(codigo);
    if (minha !== vez.current) return; // o código mudou, ou outra leitura já saiu
    indo.current = false;
    ultima.current = Date.now();
    const antes = atual.current;
    atual.current = r.situacao === "falhou" ? { ...antes, situacao: "falhou", falhas: antes.falhas + 1 }
      : { situacao: r.situacao, dados: r.dados ?? null, falhas: 0, quando: ultima.current };
    if (oQueConta(antes.dados) !== oQueConta(atual.current.dados)) sinal.current = ultima.current;
    const daqui = esperar(atual.current, !document.hidden, ultima.current - sinal.current);
    atual.current.parou = daqui === null;
    setE(atual.current);
    if (daqui !== null) relogio.current = setTimeout(ler, daqui);
  }, [codigo]);
  useEffect(() => {
    atual.current = NADA;
    setE(NADA);
    ultima.current = 0;
  }, [codigo]);
  useEffect(() => {
    if (!codigo || !aberta) return;
    const olhar = () => {
      if (document.hidden) return parar();
      sinal.current = Date.now();
      if (indo.current || atual.current.situacao === "codigo") return;
      const falta = FOLEGO - (Date.now() - ultima.current); // passar o mouse várias vezes não vira uma enxurrada de pedidos
      if (falta <= 0) ler();
      else if (!relogio.current && esperar(atual.current, true) !== null) relogio.current = setTimeout(ler, falta);
    };
    olhar();
    const sinais = [[document, "visibilitychange"], [window, "focus"], [window, "pointermove"], [window, "pointerdown"]];
    for (const [onde, qual] of sinais) onde.addEventListener(qual, olhar);
    return () => {
      for (const [onde, qual] of sinais) onde.removeEventListener(qual, olhar);
      parar();
      vez.current++; // o que ainda estiver no caminho não vale mais
      indo.current = false;
    };
  }, [codigo, aberta, ler]);
  return [e, () => { sinal.current = Date.now(); ler(); }];
}

const Quadro = ({ cor, titulo, children, desenho }) => (
  <main className={`quadro ${cor}`}>
    {desenho}
    <h1>{titulo}</h1>
    {children}
  </main>
);

/** Lua minguante entalhada: hoje ninguém briga. */
const Lua = () => (
  <svg className="lua" viewBox="0 0 120 84" aria-hidden="true">
    <path d="M70 5C44 5 25 22 25 43s20 37 45 36c10 0 18-3 25-8-22 2-38-10-38-29S70 9 86 8c-5-2-10-3-16-3Z" />
    <path d="m94 26 3 7 8 1-6 5 2 8-7-4-7 4 2-8-6-5 8-1ZM8 14l2 5 5 0-4 4 2 5-5-3-4 3 1-5-4-4 5 0ZM111 56l2 4 4 0-3 3 1 5-4-3-4 3 1-5-3-3 4 0Z" />
    <path className="talho" d="m31 34 17-3M29 42l19-1M30 51l20 1M34 60l20 3M42 69l19 2M38 24l15-4" />
  </svg>
);

/** Só o Mestre vê. O código é conferido antes de ser guardado: um errado não desliga a sala de ninguém. */
function Ligar({ trocado, ligar }) {
  const [texto, setTexto] = useState(""), [falha, setFalha] = useState(""), [indo, setIndo] = useState(false);
  const enviar = async () => {
    if (indo) return;
    const codigo = acharCodigo(texto);
    if (!codigo) return setFalha("Isso não parece o código. Copie de novo, inteiro.");
    setIndo(true);
    setFalha("");
    const { situacao } = await consultar(codigo);
    if (situacao === "codigo") setFalha("Este código não vale mais. Pegue o atual com /mestre owlbear.");
    else if (situacao === "falhou") setFalha("Não consegui conferir. Tente de novo.");
    else await ligar(codigo).catch(() => setFalha("O Owlbear não guardou. Tente de novo."));
    setIndo(false);
  };
  return (
    <Quadro cor="papel" titulo={trocado ? "Cole o código novo" : "Ligar a sala"}>
      {!falha && <p>{trocado ? "O código desta sala foi trocado ou venceu. Copie o atual no" : "Copie o código no"} Discord, com <b>/mestre owlbear</b>, ou na Mesa, em <b>Sessão</b>.</p>}
      <label htmlFor="codigo">Código da sala</label>
      <input id="codigo" autoComplete="off" spellCheck="false" value={texto} onChange={(e) => setTexto(e.target.value)} onKeyDown={(e) => e.key === "Enter" && enviar()} />
      <button type="button" onClick={enviar} disabled={indo}>{indo ? "Conferindo…" : "Ligar"}</button>
      <p role="alert" className="falha">{falha}</p>
    </Quadro>
  );
}

function Luta({ dados, aviso }) {
  const { ordem, vez, depois, rodada } = dados, lista = useRef(null), agora = ordem[vez];
  useEffect(() => { // quem joga fica à vista, com o anterior logo acima
    const linha = lista.current.children[vez ?? 0];
    lista.current.scrollTo({ top: linha.offsetTop - lista.current.offsetTop - linha.offsetHeight });
  }, [vez, ordem.length]);
  return (
    <main className="luta">
      <section className="vez" aria-live="polite">
        <p>{agora ? "Agora é a vez de" : "A ordem saiu"}{rodada > 0 && <span className="rodada">Rodada <b>{rodada}</b></span>}</p>
        <h1 className={agora ? tamanho(agora) : "g3"}>{agora ?? "O Mestre já vai começar"}</h1>
      </section>
      {depois !== null && <p className="depois">Depois: <b>{ordem[depois]}</b></p>}
      <ol ref={lista} tabIndex={0} aria-label="Ordem do combate">{ordem.map((nome, i) => <li key={i} aria-current={i === vez ? "true" : undefined}><i>{i + 1}</i><span>{nome}</span></li>)}</ol>
      {aviso}
    </main>
  );
}

/** Refaz a conta do "há quanto tempo" enquanto ela estiver na tela. */
function Faz({ quando }) {
  const [, setAgora] = useState(0);
  useEffect(() => { const r = setInterval(() => setAgora(Date.now()), 5000); return () => clearInterval(r); }, []);
  return haQuanto(Math.max(0, Math.round((Date.now() - quando) / 1000)));
}

export default function App() {
  const { estado, mestre, codigo, aberta, ligar } = useOwlbear();
  const [{ situacao, dados, quando, parou }, ler] = useOrdem(estado === "pronto" ? codigo : "", aberta);
  if (estado === "fora") return <Quadro cor="papel" titulo="Abra pelo Owlbear"><p>Esta página é uma janelinha do Owlbear Rodeo. Entre na sala do jogo e toque no botão <b>Ordem do combate</b>.</p></Quadro>;
  if (estado === "mudo") return <Quadro cor="papel" titulo="O Owlbear não respondeu"><p>Feche esta janelinha e abra de novo. Se não adiantar, recarregue a página da sala.</p></Quadro>;
  if (estado === "esperando") return <Quadro cor="escuro" titulo="Abrindo…" />;
  if (!codigo || situacao === "codigo") {
    return mestre ? <Ligar key={codigo} trocado={!!codigo} ligar={ligar} />
      : <Quadro cor="papel" titulo="O Mestre precisa ligar a sala"><p>Você não precisa fazer nada. Assim que ele ligar, a ordem do combate aparece aqui sozinha.</p></Quadro>;
  }
  const tentar = <button type="button" onClick={ler}>Atualizar</button>;
  if (!dados) {
    return situacao === "abrindo" ? <Quadro cor="escuro" titulo="Abrindo…"><p>Depois de um tempo parado, demora alguns segundos.</p></Quadro>
      : <Quadro cor="aviso" titulo="Sem conexão"><p role="status">Continuo tentando sozinho. O combate não se perde: ele segue no Discord.</p>{tentar}</Quadro>;
  }
  const semConexao = situacao === "falhou";
  if (!dados.aberto) {
    return <Quadro cor="calma" titulo="Nenhum combate agora" desenho={<Lua />}>
      <p role="status">{semConexao ? <>Sem conexão. Última atualização <Faz quando={quando} />.</> : "Quando o Mestre rolar a iniciativa, a ordem aparece aqui."}</p>{tentar}
    </Quadro>;
  }
  return <Luta dados={dados} aviso={semConexao ? <div className="tira aviso"><p role="status"><b>Sem conexão.</b> Última atualização <Faz quando={quando} />.</p>{tentar}</div>
    : parou ? <div className="tira"><p role="status"><b>Pausado.</b> Nada mudou há muito tempo.</p>{tentar}</div> : null} />;
}
