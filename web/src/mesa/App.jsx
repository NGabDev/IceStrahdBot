import { useCallback, useEffect, useRef, useState } from "react";
import { guardar, lembrar, Mesa, pedir } from "./comum.jsx";
import Combate from "./Combate.jsx";
import Lado from "./Lado.jsx";
import Monstro from "./Monstro.jsx";
import Personagem from "./Personagem.jsx";
import Turno from "./Turno.jsx";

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
let entrada; // uma vez só, mesmo que o React monte a tela de novo

export default function App() {
  const [estado, setEstado] = useState(null);
  const [fora, setFora] = useState("");
  const [situacao, setSituacao] = useState("Conectando…");
  const [canal, setCanal] = useState(() => lembrar("canal"));
  const [escolhido, setEscolhido] = useState(() => lembrar("personagem"));
  const [monstro, setMonstro] = useState(null);
  const [resultados, setResultados] = useState([]);
  const [aviso, setAviso] = useState("");
  const [papel, setPapel] = useState(() => lembrar("folha") !== "noite");
  const ajuda = useRef(null), jaAbriu = useRef(false);
  const publicoRef = useRef(""); // o canal só vale se o bot ainda puder escrever nele
  const bruto = useRef(""), vez = useRef(0), numero = useRef(0), aberto = useRef(null);

  const abrirMonstro = useCallback((nome) => { aberto.current = nome; setMonstro(nome); }, []);
  const por = useCallback((cartao, resumo) => {
    const id = ++numero.current;
    setResultados((r) => [{ ...cartao, id }, ...r.filter((c) => !c.erro)].slice(0, 40));
    setAviso(resumo);
  }, []);
  const erro = useCallback((e) => {
    if (e.codigo === 401) return setFora(e.message);
    por({ erro: e.message }, e.message.replace(/[*`]/g, ""));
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
      if (aberto.current && !r.combate.monstros.some((m) => m.nome === aberto.current)) abrirMonstro(null); // saiu do combate
    } catch (e) {
      if (minha !== vez.current) return;
      if (e.codigo === 401) setFora(e.message);
      setSituacao(e.message);
    }
  }, [abrirMonstro]);

  /** Faz um comando do Discord. Devolve null se deu erro, que já fica na tela. */
  const fazer = useCallback(async (comando, campos = {}, { para = publicoRef.current, quieto = false, depois, falhou } = {}) => {
    try {
      const r = await pedir("comando", { corpo: { comando, campos, canal: para } });
      if (!quieto && r.mensagens.length) {
        const [m] = r.mensagens, total = /^# (\S+)/m.exec(m.texto);
        por({ r, comando, campos }, [m.titulo, total?.[1]].filter(Boolean).join(": ") || m.texto.replace(/[*`]/g, "").slice(0, 160));
      }
      depois?.(); // antes de reler o estado
      if (r.aviso) erro(new Error(r.aviso));
      return r;
    } catch (e) {
      if (falhou && e.codigo !== 401) falhou(e.message.replace(/[*`]/g, "")); else erro(e); // o erro fica ao lado do campo, quando há um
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

  const abrir = useCallback((quem) => {
    if (matchMedia("(max-width:760px)").matches) requestAnimationFrame(() => document.querySelector(".centro")?.scrollIntoView()); // no celular a ficha fica embaixo da lista
    if (quem.startsWith("m:")) return abrirMonstro(quem.slice(2));
    abrirMonstro(null);
    setEscolhido(quem.slice(2));
    guardar("personagem", quem.slice(2));
  }, [abrirMonstro]);
  const vezAoAbrir = estado?.combate.vez;
  useEffect(() => { if (vezAoAbrir && !jaAbriu.current && !matchMedia("(max-width:760px)").matches) abrir(vezAoAbrir); if (estado) jaAbriu.current = true; }, [estado, vezAoAbrir, abrir]); // página recarregada no meio da luta
  /** Muda a vez e já abre a ficha de quem joga. */
  const passar = useCallback(async (passo) => {
    if (await fazer("combate_vez", { passo }, { quieto: true })) abrir(JSON.parse(bruto.current).combate.vez);
  }, [fazer, abrir]);

  useEffect(() => {
    if (!aviso) return;
    const relogio = setTimeout(() => setAviso(""), 7000);
    return () => clearTimeout(relogio);
  }, [aviso]);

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
  const atual = estado.fichas.find((f) => f.chave === escolhido) ?? estado.fichas[0];
  const trocarFolha = () => { guardar("folha", papel ? "noite" : "papel"); setPapel(!papel); };
  const sair = async () => {
    await fetch("/api?sair", { method: "POST", headers: { "X-Painel": "1" }, body: "{}" }).catch(() => {});
    setFora("Você saiu.");
  };

  return (
    <Mesa value={{ estado, canal: publico ? canal : "", fazer, erro, abrir, abrirMonstro, aberto: monstro ? `m:${monstro}` : `j:${atual?.chave}` }}>
      <header>
        <h1>Mesa do Mestre</h1>
        <p role="status" className={`situacao ${estado.ligado && !situacao ? "ligado" : ""}`}>{situacao || (estado.ligado ? "Ligado ao Discord" : "O Discord não respondeu")}</p>
        <label htmlFor="canal">Rolagens vão para</label>
        <select id="canal" className={publico ? "publico" : ""} value={publico ? canal : ""} onChange={(e) => { setCanal(e.target.value); guardar("canal", e.target.value); }}>
          <option value="">Só aqui (ninguém mais vê)</option>
          {estado.canais.map((c) => <option key={c.id} value={c.id}>#{c.nome}, para a mesa ver</option>)}
        </select>
        <button type="button" onClick={trocarFolha}>{papel ? "Folha escura" : "Folha de papel"}</button>
        <button type="button" onClick={() => ajuda.current.showModal()}>Ajuda</button>
        <button type="button" onClick={sair}>Sair</button>
      </header>
      <Turno passar={passar} />
      <main>
        <Combate />
        <section aria-label="Ficha" className={`centro ${papel ? "papel" : ""}`} key={monstro ? "monstro" : "personagem"}>
          <div className="fichas" role="group" aria-label="Escolher personagem">
            {estado.fichas.map((f) => <button key={f.chave} type="button" aria-pressed={!monstro && f === atual} onClick={() => abrir(`j:${f.chave}`)}>{f.nome}</button>)}
          </div>
          {monstro ? <Monstro key={monstro} nome={monstro} voltar={() => abrirMonstro(null)} /> : <Personagem f={atual} />}
        </section>
        <Lado resultados={resultados} limpar={() => setResultados([])} />
      </main>
      <dialog ref={ajuda} aria-labelledby="t-ajuda">
        <h2 id="t-ajuda">Como usar</h2>
        <h3>Um combate do começo ao fim</h3>
        <ol>
          <li><b>Montar combate</b>, à esquerda. Desmarque quem não entra e adicione os monstros.</li>
          <li><b>Rolar iniciativa</b>. Em empate, ▲ põe a pessoa na frente.</li>
          <li><b>Começar o combate</b> e, depois, <b>Próximo turno</b>. A ficha de quem joga abre sozinha, pronta para atacar.</li>
          <li>Alguém se feriu? Clique no nome, escreva o dano e aperte Enter. Errou? <b>Desfazer</b>.</li>
        </ol>
        <h3>Quem vê o quê</h3>
        <p>Com <b>Só aqui</b>, ninguém mais vê. Com um canal escolhido, a mesa vê lá as rolagens e de quem é a vez. A vida e as condições que você marca, as resistências e as anotações nunca aparecem para a mesa.</p>
        <h3>Atalhos do teclado</h3>
        <p><kbd>n</kbd> próximo turno · <kbd>r</kbd> rolar dados · <kbd>/</kbd> consultar regra ou monstro</p>
        <form method="dialog"><button className="principal">Entendi</button></form>
      </dialog>
      {aviso && <button type="button" className="aviso" onClick={() => { setAviso(""); document.getElementById("resultados")?.scrollIntoView(); }}>{aviso}</button>}
    </Mesa>
  );
}
