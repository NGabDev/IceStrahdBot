import { useEffect, useRef, useState } from "react";
import { Botao, Campos, Dado, Grupo, pedir, Texto, useBusca, useMesa } from "./comum.jsx";

const SEM_DESTINO = new Set(["atualizar", "link", "enviar", "vincular"]);
const DICAS = { regra: "agarrar, caído, bola de fogo", monstro: "lobo, ou nd 1/4 morto-vivo" };

function Cartao({ c, primeiro }) {
  const { estado, fazer, erro, canal } = useMesa();
  if (c.erro) return <article className="erro" role="alert"><Texto>{c.erro}</Texto></article>;
  const { r, comando, campos } = c;
  const nome = r.mensagens[0].titulo.replace(/^\S+ /, "").replace(/ \([^(]*\)$/, "");
  const golpe = /^\S+ (.+) sofre (\d+)$/.exec(r.mensagens[0].titulo), deste = golpe && estado.combate.desfazer === `${golpe[2]} de dano em ${golpe[1]}`; // só desfaz o próprio golpe
  const mostrar = () => canal ? fazer("regra", { ...campos, publico: true }) : erro(new Error("Escolha primeiro um canal em **Rolagens vão para**, no topo."));
  const tudo = r.mensagens.map((m) => m.texto).join(" "), sorte = /CRÍTICO|20 natural/.test(tudo) ? "critico" : /1 natural/.test(tudo) ? "falha" : "";
  return (
    <article className={`md novo ${sorte}`}>
      {r.mensagens.map((m, i) => (
        <div key={i}>{m.titulo && <h3>{m.titulo}</h3>}<Texto>{m.texto}</Texto><Campos de={m} />{m.rodape && <p className="miudo">{m.rodape}</p>}</div>
      ))}
      <div className="onde">
        {r.enviado ? <span className="foi">A mesa viu no Discord</span> : !SEM_DESTINO.has(comando) && <span>Só você viu</span>}
        {primeiro && deste && <Botao title={`Desfazer: ${estado.combate.desfazer}`} acao={() => fazer("combate_desfazer")}>Desfazer</Botao>}
        {comando === "regra" && !r.enviado && <Botao acao={mostrar}>Mostrar para a mesa</Botao>}
        {comando === "monstro" && !nome.includes(",") && <Botao acao={() => fazer("monstro_adicionar", { quais: nome })}>Pôr no combate</Botao>}
      </div>
    </article>
  );
}

function Historico() {
  const { estado, erro } = useMesa();
  const [tipo, setTipo] = useState("");
  const [ficha, setFicha] = useState("");
  const [linhas, setLinhas] = useState(null);
  useEffect(() => {
    let vale = true;
    pedir("historico", { filtros: { quantos: 60, tipo, ficha } }).then((l) => vale && setLinhas(l), (e) => vale && erro(e));
    return () => { vale = false; };
  }, [tipo, ficha, erro]);
  return (
    <>
      <div className="filtros">
        <select aria-label="Tipo" value={tipo} onChange={(e) => setTipo(e.target.value)}><option value="">Tudo</option>{Object.entries(estado.tipos).map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select>
        <select aria-label="Personagem" value={ficha} onChange={(e) => setFicha(e.target.value)}><option value="">Todos</option>{estado.fichas.map((f) => <option key={f.chave} value={f.chave}>{f.nome}</option>)}</select>
      </div>
      {linhas?.map((e, i) => (
        <article className="md" key={e.quando + i}>
          <h3>{e.titulo}</h3>
          {e.texto.length > 260 ? <details><summary>Ver tudo</summary><Texto>{e.texto}</Texto></details> : <Texto>{e.texto}</Texto>}
          <p className="miudo">{`${e.quando.slice(8, 10)}/${e.quando.slice(5, 7)} ${e.quando.slice(11, 16)}`}{e.nome && ` · ${e.nome}`}{e.secreto && " · secreto"}</p>
        </article>
      ))}
      {linhas?.length === 0 && <p className="vazio">Nada registrado com esse filtro.</p>}
    </>
  );
}

function Consulta() {
  const { fazer } = useMesa();
  const [onde, setOnde] = useState("regra");
  const [texto, setTexto] = useState("");
  const [procura, setProcura] = useState("");
  const campo = useRef(null), lista = useRef(null);
  const [achados] = useBusca(procura, () => pedir("sugestoes", { filtros: { tipo: onde, q: texto } }), 120);
  const consultar = (valor) => {
    setProcura("");
    campo.current.select();
    if (onde === "regra") fazer("regra", { busca: valor }); else fazer("monstro", { nome: valor });
  };
  const trocar = (v) => { setOnde(v); setProcura(texto && `${v}:${texto}`); campo.current.focus(); };
  const teclas = (e) => {
    const l = [campo.current, ...lista.current.children], passo = { ArrowDown: 1, ArrowUp: -1 }[e.key], alvo = passo && l[l.indexOf(document.activeElement) + passo];
    if (alvo) { e.preventDefault(); alvo.focus(); }
    if (e.key === "Escape") { setProcura(""); campo.current.focus(); }
  };
  return (
    <form autoComplete="off" onKeyDown={teclas} onSubmit={(e) => { e.preventDefault(); if (texto.trim()) consultar(texto); }}>
      <div className="linha">
        <label htmlFor="busca">Consultar <kbd>/</kbd></label>
        <Grupo rotulo="Onde procurar" opcoes={[["regra", "Regras"], ["monstro", "Monstros"]]} valor={onde} mudar={trocar} />
      </div>
      <input id="busca" ref={campo} maxLength={100} placeholder={DICAS[onde]} value={texto} onChange={(e) => { setTexto(e.target.value); setProcura(e.target.value.trim() && `${onde}:${e.target.value}`); }} />
      <div className="sugestoes" ref={lista}>
        {procura && achados?.slice(0, 8).map((s) => <button key={s.valor} type="button" onClick={() => consultar(s.valor)}>{s.nome}</button>)}
      </div>
    </form>
  );
}

export default function Lado({ resultados, limpar }) {
  const { fazer } = useMesa();
  const [dados, setDados] = useState("");
  const [antes, setAntes] = useState(false);
  const tela = useRef(null), ultimo = resultados[0]?.id;
  useEffect(() => { if (ultimo) { setAntes(false); tela.current.scrollTop = 0; } }, [ultimo]);
  useEffect(() => {
    const atalho = (e) => {
      if (e.ctrlKey || e.altKey || e.metaKey || e.target.matches("input,select,textarea")) return;
      if (e.key === "n" && !document.querySelector("dialog[open]")) return document.getElementById("proximo")?.click();
      const campo = document.getElementById({ "/": "busca", r: "dados" }[e.key]);
      if (campo) { e.preventDefault(); campo.focus(); campo.select(); }
    };
    addEventListener("keydown", atalho);
    return () => removeEventListener("keydown", atalho);
  }, []);
  return (
    <section className="lado" aria-label="Dados, consulta e resultados" ref={tela}>
      <form autoComplete="off" onSubmit={(e) => { e.preventDefault(); if (dados.trim()) fazer("rolar", { dados }); }}>
        <label htmlFor="dados">Rolar dados <kbd>r</kbd></label>
        <div className="junto"><input id="dados" maxLength={200} placeholder="2d6+3" value={dados} onChange={(e) => setDados(e.target.value)} /><button>Rolar</button></div>
        <div className="rapidos">{[4, 6, 8, 10, 12, 20, 100].map((n) => <Botao key={n} aria-label={`Rolar d${n}`} title={`Rolar d${n}`} acao={() => fazer("rolar", { dados: `1d${n}` })}><Dado lados={n} /></Botao>)}</div>
      </form>
      <Consulta />
      <div className="linha">
        <Grupo rotulo="O que mostrar" opcoes={[[false, "Resultados"], [true, "Histórico"]]} valor={antes} mudar={setAntes} />
        {!antes && <button type="button" className="leve" onClick={limpar}>Limpar</button>}
      </div>
      {antes ? <Historico /> : (
        <div id="resultados" aria-live="polite">
          {resultados.map((c, i) => <Cartao key={c.id} c={c} primeiro={i === 0} />)}
          {!resultados.length && <p className="vazio">O que você rolar ou consultar aparece aqui.</p>}
        </div>
      )}
    </section>
  );
}
