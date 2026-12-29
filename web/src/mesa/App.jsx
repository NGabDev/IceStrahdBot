import { useCallback, useEffect, useRef, useState } from "react";
import { esquecerLuta, guardar, largarRascunho, lembrar, Mesa, pedir, porRascunho, renomearRascunhos, turnoDe } from "./comum.jsx";
import Alvo from "./Alvo.jsx";
import Ator from "./Ator.jsx";
import Barra from "./Barra.jsx";
import Fichas from "./Fichas.jsx";
import Geral from "./Geral.jsx";
import Faixa, { participantes } from "./Faixa.jsx";
import Monstros from "./Monstros.jsx";
import Sessao from "./Sessao.jsx";
import Paisagem from "./Paisagem.jsx";
import Preparar from "./Preparar.jsx";
import Registro from "./Registro.jsx";

const DESCANSO = 300_000; // sem ninguém mexer, para de consultar: o banco grátis precisa dormir
const RELER = 10_000; // o que os jogadores fazem no Discord aparece aqui sozinho

/** Troca a chave do link pela sessão deste navegador e tira a chave do endereço. */
async function entrarPeloLink() {
  const chave = new URLSearchParams(location.hash.slice(1)).get("chave");
  if (!chave) return;
  history.replaceState(null, "", location.pathname);
  const r = await fetch("/api?entrar", { method: "POST", headers: { "X-Painel": "1", "Content-Type": "application/json" }, body: JSON.stringify({ chave }) });
  if (!r.ok) throw Object.assign(new Error((await r.json()).erro), { codigo: r.status });
}
const AREAS = [["geral", "Visão geral"], ["combate", "Combate"], ["fichas", "Fichas"], ["monstros", "Monstros"], ["sessao", "Sessão"]];
const doEndereco = () => { const a = location.hash.slice(1); return AREAS.some(([k]) => k === a) ? a : ""; };
const CONSULTAS = new Set(["regra", "monstro"]); // têm a aba delas no livro
const LONGOS = new Set(["regra", "monstro", "atualizar", "atualizar_todas", "link", "link_escrita", "mandar_ice", "enviar"]); // resposta comprida: abre o livro sozinha
let entrada; // uma vez só, mesmo que o React monte a tela de novo

export default function App() {
  const [estado, setEstado] = useState(null);
  const [fora, setFora] = useState("");
  const [situacao, setSituacao] = useState("Conectando…");
  const [canal, setCanal] = useState(() => lembrar("canal"));
  const [escolhido, setEscolhido] = useState(() => lembrar("personagem") && `j:${lembrar("personagem")}`); // quem age
  const [alvo, setAlvo] = useState(null);
  const [alvoN, setAlvoN] = useState(0); // qual do grupo
  const [golpes, setGolpes] = useState(null); // {id, lista, de, turno, feitos}: o que saiu no último ataque, à espera de aplicar
  const [mudando, setMudando] = useState(false);
  const [ficha, setFicha] = useState(""), [abaDaFicha, setAbaDaFicha] = useState("Conferência"); // a área Fichas não mexe em quem está agindo na luta
  const [livro, setLivro] = useState(false);
  const [escolhida, setArea] = useState(doEndereco); // vazio: ninguém escolheu, abre onde faz sentido
  const [abaDoLivro, setAbaDoLivro] = useState("Consulta");
  const [antes, setAntes] = useState(false);
  const [resultados, setResultados] = useState([]);
  const [noite, setNoite] = useState(() => lembrar("luz") === "baixa");
  const ajuda = useRef(null), jaAbriu = useRef(false);
  const publicoRef = useRef(""); // o canal só vale se o bot ainda puder escrever nele
  const bruto = useRef(""), vez = useRef(0), numero = useRef(0);

  const por = useCallback((cartao) => {
    const id = ++numero.current;
    setResultados((r) => [{ ...cartao, id }, ...r.filter((c) => !c.erro)].slice(0, 40));
    if (!cartao.consulta) setAntes(false);
  }, []);
  const erro = useCallback((e, consulta = false) => {
    if (e.codigo === 401) return setFora(e.message);
    por({ erro: e.message, consulta });
  }, [por]);

  const atualizar = useCallback(async () => {
    const minha = ++vez.current;
    try {
      const r = await pedir("estado"), novo = JSON.stringify(r);
      if (minha !== vez.current) return;
      setSituacao("");
      if (novo === bruto.current) return;
      bruto.current = novo;
      setEstado(r);
    } catch (e) {
      if (minha !== vez.current) return;
      if (e.codigo === 401) setFora(e.message);
      setSituacao(e.message);
    }
  }, []);

  /** Faz um comando do Discord. Devolve null se deu erro, que já fica na tela. */
  const fazer = useCallback(async (comando, campos = {}, { para = publicoRef.current, quieto = false, depois, falhou } = {}) => {
    const consulta = CONSULTAS.has(comando);
    try {
      const r = await pedir("comando", { corpo: { comando, campos, canal: para } });
      if (!quieto && r.mensagens.length) por({ r, comando, campos, consulta });
      if (quieto) setResultados((l) => (l[0]?.erro ? l.slice(1) : l)); // deu certo: o erro de antes não fica na tela
      if (r.golpes.length) setGolpes({ id: ++numero.current, lista: r.golpes, de: campos.personagem ?? campos.qual, magia: comando === "magia", turno: turnoDe(JSON.parse(bruto.current).combate), feitos: [] });
      if (r.golpes.some((g) => g.cura != null)) setAlvo((a) => (a?.startsWith(campos.personagem ? "m:" : "j:") ? null : a)); // o inimigo do último ataque não recebe a cura
      const desfeito = comando === "combate_desfazer" && /^Desfeito: (.+)\.$/.exec(r.mensagens[0].texto)?.[1];
      if (desfeito) setGolpes((g) => { const i = g ? g.feitos.findLastIndex((f) => f.rotulo === desfeito) : -1; return i < 0 ? g : { ...g, feitos: g.feitos.toSpliced(i, 1) }; }); // volta a oferecer o Aplicar
      const grupo = desfeito && /^ataque de (.+)$/.exec(desfeito)?.[1];
      if (grupo) largarRascunho(`luta|saiu|${turnoDe(JSON.parse(bruto.current).combate)}|m:${grupo}`); // o resultado do turno rápido não vale mais
      if (LONGOS.has(comando)) { setLivro(true); setAbaDoLivro(consulta ? "Consulta" : "Rolagens"); }
      depois?.(); // antes de reler o estado
      if (r.aviso) erro(new Error(r.aviso));
      return r;
    } catch (e) {
      if (falhou && e.codigo !== 401) falhou(e.message.replace(/[*`]/g, "")); else erro(e, consulta); // o erro fica ao lado do campo, quando há um
      return null;
    }
    finally { await atualizar(); }
  }, [por, erro, atualizar]);

  useEffect(() => {
    let mexeu = Date.now();
    entrada ??= entrarPeloLink();
    entrada.catch(() => {}).then(atualizar); // link vencido: quem já tem sessão entra igual, e os outros leem o que fazer
    const ver = () => { if (!(document.hidden || Date.now() - mexeu > DESCANSO)) atualizar(); };
    const mexer = () => { const parada = Date.now() - mexeu > DESCANSO; mexeu = Date.now(); if (parada) atualizar(); };
    const relogio = setInterval(ver, RELER), sinais = ["pointermove", "pointerdown", "keydown", "focus"];
    addEventListener("visibilitychange", ver);
    for (const s of sinais) addEventListener(s, mexer);
    return () => { clearInterval(relogio); removeEventListener("visibilitychange", ver); for (const s of sinais) removeEventListener(s, mexer); };
  }, [atualizar]);

  const agirCom = useCallback((quem, aba = "") => {
    if (aba) porRascunho(`luta|aba|${turnoDe(JSON.parse(bruto.current).combate)}|${quem}`, aba);
    setEscolhido(quem);
    setAlvo((a) => (a === quem ? null : a)); // o dano pendente fica: só some ao aplicar, dispensar ou mudar o turno
    if (quem.startsWith("j:")) guardar("personagem", quem.slice(2));
  }, []);
  /** Clique na faixa: fora do combate abre a ficha; no combate vira o alvo. */
  const mirar = (quem, n) => {
    const c = estado.combate;
    setMudando(false);
    if (!c.aberto) return agirCom(quem);
    const outro = n !== undefined && n !== alvoN; // clicou em outro do mesmo grupo: troca, e não solta
    if (n !== undefined) setAlvoN(n);
    else if (quem !== alvo) setAlvoN(Math.max(0, c.monstros.find((m) => `m:${m.nome}` === quem)?.pv.findIndex((p) => p !== 0) ?? 0)); // do grupo, o primeiro de pé
    setAlvo(quem === alvo && !outro ? null : quem);
  };
  const vezAoAbrir = estado?.combate.vez;
  useEffect(() => { if (vezAoAbrir && !jaAbriu.current) agirCom(vezAoAbrir); if (estado) jaAbriu.current = true; }, [estado, vezAoAbrir, agirCom]); // página recarregada no meio da luta
  const aberto = estado?.combate.aberto;
  useEffect(() => { if (aberto === false) { esquecerLuta(); setGolpes(null); setAlvo(null); setMudando(false); } }, [aberto]);
  /** Muda a vez e já põe no palco quem joga. */
  const passar = useCallback(async (passo) => {
    if (!await fazer("combate_vez", { passo }, { quieto: true })) return;
    agirCom(JSON.parse(bruto.current).combate.vez);
    setMudando(false);
  }, [fazer, agirCom]);
  const renomear = useCallback((de, para) => {
    const troca = (q) => (q === `m:${de}` ? `m:${para}` : q);
    setEscolhido(troca);
    setAlvo(troca);
    renomearRascunhos(`m:${de}`, `m:${para}`);
    setGolpes((g) => g && { ...g, de: g.de === de ? para : g.de, turno: g.turno.split("|").map(troca).join("|") });
  }, []);
  const irPara = useCallback((a) => { if (doEndereco() !== a) location.hash = a; setArea(a); }, []); // o botão Voltar do navegador troca de área
  useEffect(() => {
    const mudou = () => setArea(doEndereco());
    addEventListener("hashchange", mudou);
    return () => removeEventListener("hashchange", mudou);
  }, []);
  const abrirFicha = (chave, aba) => { setFicha(chave); setAbaDaFicha(aba); irPara("fichas"); };
  const abrirLivro = useCallback((buscar) => { setLivro(true); setAbaDoLivro(buscar ? "Consulta" : "Rolagens"); if (buscar) requestAnimationFrame(() => document.getElementById("busca")?.focus()); }, []);
  useEffect(() => {
    const sair = (e) => { if (e.key === "Escape" && !document.querySelector("dialog[open]")) setLivro(false); };
    addEventListener("keydown", sair);
    return () => removeEventListener("keydown", sair);
  }, []);

  if (fora) return (
    <div className="porta">
      <h1>Mesa do Mestre</h1>
      <p role="alert">{fora}</p>
      <p>No Discord, use <code>/mestre painel</code>. O bot manda um link que só você vê, e ele abre esta página já dentro.</p>
    </div>
  );
  if (!estado) return <div className="porta"><h1>Mesa do Mestre</h1><p role="status">{situacao}</p></div>;

  const publico = estado.canais.some((c) => c.id === canal);
  publicoRef.current = publico ? canal : "";
  const area = escolhida || (estado.combate.aberto ? "combate" : "geral");
  const c = estado.combate, todos = c.aberto ? participantes(estado) : [];
  const existe = (q) => todos.some((p) => p.quem === q) || estado.fichas.some((f) => `j:${f.chave}` === q);
  const ator = [escolhido, c.vez, estado.fichas[0] && `j:${estado.fichas[0].chave}`].find((q) => q && existe(q)) ?? "";
  const mirado = todos.some((p) => p.quem === alvo) ? alvo : null;
  const preparando = !c.rolado || mudando, lado = (q) => (!q ? "neutro" : q.startsWith("m:") ? "inimigo" : "heroi");
  // um ataque só, já aplicado, sai da frente; se for desfeito, volta
  const pendente = golpes?.turno === turnoDe(c) && !(golpes.feitos.length && golpes.lista.length === 1 && golpes.lista[0].total !== null && !golpes.lista[0].efeito) ? golpes : null;
  const sair = async () => {
    await fetch("/api?sair", { method: "POST", headers: { "X-Painel": "1" }, body: "{}" }).catch(() => {});
    setFora("Você saiu.");
  };

  const gaveta = <Registro resultados={resultados} limpar={(consulta) => setResultados((r) => r.filter((c) => !!c.consulta !== consulta))} aba={abaDoLivro} setAba={setAbaDoLivro} antes={antes} setAntes={setAntes} fechar={() => setLivro(false)} />;

  return (
    <Mesa value={{ estado, canal: publico ? canal : "", fazer, erro, ator, alvo: mirado, alvoN, setAlvoN, mirar, agirCom, renomear, preparando, preparar: () => setMudando(!mudando) }}>
      <div className={`tela ${area === "combate" ? "em-luta" : "em-area"} ${noite ? "noite" : ""}`}>
      <Paisagem />
      <header>
        <h1>Mesa do Mestre</h1>
        <nav className="menu" aria-label="Áreas do painel">{AREAS.map(([k, nome]) => <button key={k} type="button" aria-current={area === k ? "page" : undefined} onClick={() => irPara(k)}>{nome}</button>)}</nav>
        <p role="status" className={`situacao ${estado.ligado && !situacao ? "ligado" : ""}`} title={estado.ligado ? "Ligado ao Discord" : "O Discord não respondeu"}>{situacao || (estado.ligado ? <span className="some">Ligado ao Discord</span> : <span className="sem-discord">Sem Discord</span>)}</p>
        <label htmlFor="canal" className="some">Rolagens vão para</label>
        <select id="canal" className={publico ? "publico" : ""} value={publico ? canal : ""} onChange={(e) => { setCanal(e.target.value); guardar("canal", e.target.value); }}>
          <option value="">Rolagens: só aqui</option>
          {estado.canais.map((k) => <option key={k.id} value={k.id}>Rolagens: #{k.nome}</option>)}
        </select>
        <button type="button" title="Consultar regra, magia, condição ou monstro (tecla /)" onClick={() => abrirLivro(true)}>Regras</button>
        <button type="button" aria-pressed={noite} onClick={() => { guardar("luz", noite ? "" : "baixa"); setNoite(!noite); }}>Luz baixa</button>
        <button type="button" onClick={() => ajuda.current.showModal()}>Ajuda</button>
        <button type="button" onClick={sair}>Sair</button>
      </header>
      {area === "combate" && <Faixa />}
      {area !== "combate" ? <div className={`meio ${livro ? "com-livro" : ""}`}>{area === "geral" ? <Geral {...{ irPara, abrirFicha }} /> : area === "monstros" ? <Monstros /> : area === "sessao" ? <Sessao /> : <Fichas aberta={ficha} abrir={setFicha} aba={abaDaFicha} setAba={setAbaDaFicha} />}{livro && gaveta}</div> : <main className={livro ? "com-livro" : ""}>
        <section className={`palco lado-ator ${lado(ator)}`} aria-label="Quem age"><Ator key={ator} /></section>
        <section className={`palco lado-alvo ${preparando ? "neutro" : lado(mirado)}`} aria-label={preparando ? "Preparar o combate" : "Alvo"}>
          {preparando ? <Preparar fechar={c.rolado ? () => setMudando(false) : null} /> : <Alvo golpes={pendente} feito={(onde, rotulo) => setGolpes((g) => (g?.id === golpes.id ? { ...g, feitos: [...g.feitos, { onde, rotulo }] } : g))} dispensar={() => setGolpes(null)} />}
        </section>
        {livro && gaveta}
      </main>}
      <Barra comTurno={area === "combate"} ultimo={resultados.find((c) => !c.consulta)} abrirLivro={abrirLivro} passar={passar} />
      </div>
      <dialog ref={ajuda} aria-labelledby="t-ajuda">
        <h2 id="t-ajuda">Como usar</h2>
        <h3>Um combate do começo ao fim</h3>
        <ol>
          <li><b>Montar combate</b>: marque quem entra, adicione os monstros e role a iniciativa.</li>
          <li><b>Começar o combate</b>. À esquerda fica quem joga, já com os ataques.</li>
          <li>Clique na cena em quem vai apanhar: é o <b>alvo</b>. Num grupo de até quatro, clique em um deles.</li>
          <li>Role o ataque. A tela diz se acertou, e <b>Aplicar</b> tira os PV. Errou? <b>Desfazer</b>.</li>
          <li><b>Próximo turno</b>. No meio da luta, <b>+</b> põe ou tira gente.</li>
        </ol>
        <h3>Quem vê o quê</h3>
        <p>Com <b>Só aqui</b>, ninguém mais vê. Com um canal escolhido, a mesa vê lá as rolagens e de quem é a vez. A vida e as condições que você marca, as resistências e as anotações nunca aparecem para a mesa.</p>
        <h3>Atalhos do teclado</h3>
        <p><kbd>n</kbd> próximo turno · <kbd>r</kbd> rolar dados · <kbd>/</kbd> consultar regra ou monstro · <kbd>Esc</kbd> fechar o livro</p>
        <p className="dica">Desenhos: <a href="https://game-icons.net" target="_blank" rel="noopener noreferrer">game-icons.net</a>, de Lorc, Delapouite e outros, licença CC BY 3.0.</p>
        <form method="dialog"><button className="cheio">Entendi</button></form>
      </dialog>
    </Mesa>
  );
}
