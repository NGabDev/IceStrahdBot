import { useCallback, useEffect, useRef, useState } from "react";
import { guardar, lembrar, Mesa, pedir } from "./comum.jsx";
import Combate from "./Combate.jsx";
import Lado from "./Lado.jsx";
import Monstro from "./Monstro.jsx";
import Personagem from "./Personagem.jsx";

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
  const publicoRef = useRef(""); // o canal só vale se o bot ainda puder escrever nele
  const bruto = useRef(""), vez = useRef(0), numero = useRef(0), aberto = useRef(null);

  const abrirMonstro = useCallback((nome) => { aberto.current = nome; setMonstro(nome); }, []);
  const por = useCallback((cartao, resumo) => {
    setResultados((r) => [{ ...cartao, id: ++numero.current }, ...r].slice(0, 40));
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
  const fazer = useCallback(async (comando, campos = {}, { para = publicoRef.current, quieto = false, depois } = {}) => {
    try {
      const r = await pedir("comando", { corpo: { comando, campos, canal: para } });
      if (!quieto && r.mensagens.length) {
        const [m] = r.mensagens, total = /^# (\S+)/m.exec(m.texto);
        por({ r, comando, campos }, [m.titulo, total?.[1]].filter(Boolean).join(": ") || m.texto.replace(/[*`]/g, "").slice(0, 160));
      }
      depois?.(); // antes de reler o estado
      if (r.aviso) erro(new Error(r.aviso));
      return r;
    } catch (e) { erro(e); return null; }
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
  const escolher = (chave) => { abrirMonstro(null); setEscolhido(chave); guardar("personagem", chave); };
  const sair = async () => {
    await fetch("/api?sair", { method: "POST", headers: { "X-Painel": "1" }, body: "{}" }).catch(() => {});
    setFora("Você saiu.");
  };

  return (
    <Mesa value={{ estado, canal: publico ? canal : "", fazer, erro, abrirMonstro }}>
      <header>
        <h1>Mesa do Mestre</h1>
        <p role="status" className={`situacao ${estado.ligado && !situacao ? "ligado" : ""}`}>{situacao || (estado.ligado ? "Ligado ao Discord" : "O Discord não respondeu")}</p>
        <label htmlFor="canal">Rolagens vão para</label>
        <select id="canal" className={publico ? "publico" : ""} value={publico ? canal : ""} onChange={(e) => { setCanal(e.target.value); guardar("canal", e.target.value); }}>
          <option value="">Só aqui (ninguém mais vê)</option>
          {estado.canais.map((c) => <option key={c.id} value={c.id}>#{c.nome}, para a mesa ver</option>)}
        </select>
        <button type="button" onClick={sair}>Sair</button>
      </header>
      <main>
        <Combate />
        <section aria-label="Personagens" key={monstro ? "monstro" : "personagem"}>
          <div className="fichas" role="group" aria-label="Escolher personagem">
            {estado.fichas.map((f) => <button key={f.chave} type="button" aria-pressed={!monstro && f === atual} onClick={() => escolher(f.chave)}>{f.nome}</button>)}
          </div>
          {monstro ? <Monstro key={monstro} nome={monstro} voltar={() => abrirMonstro(null)} /> : <Personagem f={atual} />}
        </section>
        <Lado resultados={resultados} limpar={() => setResultados([])} />
      </main>
      {aviso && <button type="button" className="aviso" onClick={() => { setAviso(""); document.getElementById("resultados")?.scrollIntoView(); }}>{aviso}</button>}
    </Mesa>
  );
}
