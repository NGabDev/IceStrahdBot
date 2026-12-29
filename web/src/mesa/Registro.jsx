import { useEffect, useRef, useState } from "react";
import { Abas, Botao, Campos, Grupo, pedir, semEmoji, Texto, useBusca, useMesa, useRascunho } from "./comum.jsx";

const SEM_DESTINO = new Set(["atualizar", "atualizar_todas", "link", "link_escrita", "mandar_ice", "enviar", "vincular"]);
const DICAS = { regra: "agarrar, caído, bola de fogo", monstro: "lobo, ou nd 1/4 morto-vivo" };

function Cartao({ c, primeiro }) {
  const { estado, fazer, erro, canal } = useMesa();
  if (c.erro) return <article className="erro" role="alert"><Texto>{c.erro}</Texto></article>;
  const { r, comando, campos } = c;
  const nome = r.mensagens[0].titulo.replace(/^\S+ /, "").replace(/ \([^(]*\)$/, "");
  const golpe = /^\S+ (.+) sofre (\d+)$/.exec(r.mensagens[0].titulo), deste = golpe && estado.combate.desfazer === `${golpe[2]} de dano em ${golpe[1]}`; // só desfaz o próprio golpe
  const mostrar = () => canal ? fazer("regra", { ...campos, publico: true }) : erro(new Error("Escolha primeiro um canal em **Rolagens**, no topo."), true);
  const tudo = r.mensagens.map((m) => m.texto).join(" "), sorte = /CRÍTICO|20 natural/.test(tudo) ? "critico" : /1 natural/.test(tudo) ? "falha" : "";
  return (
    <article className={`md novo ${sorte}`}>
      {r.mensagens.map((m, i) => (
        <div key={i}>{m.titulo && <h3>{semEmoji(m.titulo)}</h3>}<Texto>{m.texto}</Texto><Campos de={m} />{m.rodape && <p className="miudo">{m.rodape}</p>}</div>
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

/** semConsultas: no livro, o que foi consultado só aparece se for pedido no filtro. */
export function Historico({ semConsultas = false }) {
  const { estado, erro } = useMesa();
  const [tipo, setTipo] = useState("");
  const [ficha, setFicha] = useState("");
  const [linhas, setLinhas] = useState(null), [quantos, setQuantos] = useState(60);
  useEffect(() => {
    let vale = true;
    pedir("historico", { filtros: { quantos, tipo, ficha } }).then((l) => vale && setLinhas(l), (e) => vale && erro(e));
    return () => { vale = false; };
  }, [tipo, ficha, quantos, erro]);
  return (
    <>
      <div className="filtros">
        <select aria-label="Tipo" value={tipo} onChange={(e) => setTipo(e.target.value)}><option value="">{semConsultas ? "Tudo, menos consultas" : "Tudo"}</option>{Object.entries(estado.tipos).map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select>
        <select aria-label="Personagem" value={ficha} onChange={(e) => setFicha(e.target.value)}><option value="">Todos</option>{estado.fichas.map((f) => <option key={f.chave} value={f.chave}>{f.nome}</option>)}</select>
      </div>
      {linhas?.filter((e) => tipo || !semConsultas || e.tipo !== "consulta").map((e, i) => (
        <article className="md" key={e.quando + i}>
          <h3>{semEmoji(e.titulo)}</h3>
          {e.texto.length > 260 ? <details><summary>Ver tudo</summary><Texto>{e.texto}</Texto></details> : <Texto>{e.texto}</Texto>}
          <p className="miudo">{`${e.quando.slice(8, 10)}/${e.quando.slice(5, 7)} ${e.quando.slice(11, 16)}`}{e.nome && ` · ${e.nome}`}{e.secreto && " · só você e quem rolou"}</p>
        </article>
      ))}
      {linhas?.length >= quantos && quantos < 9000 && <button type="button" onClick={() => setQuantos(quantos + 200)}>Ver mais antigos</button>}
      {linhas?.length === 0 && <p className="vazio">Nada registrado com esse filtro.</p>}
    </>
  );
}

function Consulta() {
  const { fazer } = useMesa();
  const [onde, setOnde] = useRascunho("livro|onde", "regra");
  const [texto, setTexto] = useRascunho("livro|busca", "");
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

/** Gaveta da direita. A consulta tem uma aba só dela; rolagens, avisos e histórico ficam na outra. */
export default function Registro({ resultados, limpar, aba, setAba, antes, setAntes, fechar }) {
  const consulta = aba === "Consulta", daAba = resultados.filter((c) => !!c.consulta === consulta);
  const topo = useRef(null), ultimo = daAba[0]?.id;
  useEffect(() => { if (ultimo) topo.current.scrollTop = 0; }, [ultimo]);
  return (
    <aside className="registro" aria-label="Consulta e resultados" ref={topo}>
      <div className="titulo"><h2>Livro</h2><button type="button" className="leve" onClick={fechar}>Fechar <kbd>Esc</kbd></button></div>
      <Abas rotulo="Partes do livro" nomes={["Consulta", "Rolagens"]} atual={aba} mudar={setAba} />
      {consulta && <Consulta />}
      <div className="linha">
        {!consulta && <Grupo rotulo="O que mostrar" opcoes={[[false, "Desta vez"], [true, "Histórico"]]} valor={antes} mudar={setAntes} />}
        {(consulta || !antes) && daAba.length > 0 && <button type="button" className="leve" onClick={() => limpar(consulta)}>Limpar</button>}
      </div>
      {!consulta && antes ? <Historico semConsultas /> : (
        <div id="resultados">
          {daAba.map((c, i) => <Cartao key={c.id} c={c} primeiro={i === 0} />)}
          {!daAba.length && <p className="dica">{consulta ? "Procure uma regra, magia, condição ou monstro. A resposta aparece aqui." : "O que você rolar aparece aqui."}</p>}
        </div>
      )}
    </aside>
  );
}
