import { useCallback, useEffect, useState } from "react";
import { Botao, ComCerteza, Grupo, largarRascunho, pedir, semAcento, Texto, useMesa, useRascunho } from "./comum.jsx";
import Retrato from "./Retrato.jsx";

const MODELO = `*Médio · humanoide · tendência: qualquer uma*
**CA:** 12 · **PV:** 11 (2d8+2)
**Deslocamento:** 30 pés (9 m)
FOR 10 (+0) · DES 12 (+1) · CON 12 (+1) · INT 10 (+0) · SAB 10 (+0) · CAR 10 (+0)
**Sentidos:** Percepção passiva 10
**Idiomas:** Comum
**ND:** 1/8 (25 XP) · **Proficiência:** +2

__Ações__
- **Clava:** Ataque corpo a corpo com arma: +3 para acertar, alcance 5 pés (1,5 m), um alvo. Acerto: 3 (1d4 + 1) de concussão.`;
const valorDoNd = (nd) => { const [a, b = 1] = nd.split("/").map(Number); return a / b; };
const MOSTRAR = 60;

/** Põe no combate já com quantos são e o nome que a mesa vê. */
function Entrar({ nome }) {
  const { fazer } = useMesa(), [quantos, setQuantos] = useRascunho(`monstros|quantos|${nome}`, "1"), [visto, setVisto] = useRascunho(`monstros|visto|${nome}`, ""), [entrou, setEntrou] = useState("");
  const por = async () => {
    const n = Math.min(20, Math.max(1, Math.trunc(Number(quantos)) || 1)), limpo = nome.replaceAll(",", ""), rotulo = visto.replace(/[,=]/g, " ").trim();
    if (await fazer("monstro_adicionar", { quais: `${n > 1 ? `${n} ` : ""}${rotulo || limpo} = ${limpo}` })) { setEntrou(`${n > 1 ? `${n} ` : ""}${rotulo || nome} no combate`); setVisto(""); }
  };
  return (
    <div className="opcoes entrar">
      <div><label htmlFor="e-quantos">Quantos</label><input id="e-quantos" type="number" min={1} max={20} value={quantos} onChange={(e) => setQuantos(e.target.value)} /></div>
      <div><label htmlFor="e-visto">Nome que a mesa vê</label><input id="e-visto" className="largo" maxLength={50} placeholder={nome} value={visto} onChange={(e) => setVisto(e.target.value)} /></div>
      <Botao className="cheio" acao={por}>Pôr no combate</Botao><span role="status">{entrou}</span>
    </div>
  );
}

function Editor({ de, pronto, desistir }) {
  const { fazer } = useMesa(), [falha, setFalha] = useState("");
  const [nome, setNome] = useRascunho("editor|nome", de.nome), [apelidos, setApelidos] = useRascunho("editor|apelidos", de.apelidos.join(", ")), [texto, setTexto] = useRascunho("editor|texto", de.texto);
  const gravar = async () => {
    setFalha("");
    if (await fazer("monstro_guardar", { antes: de.antes, nome, texto, apelidos }, { falhou: setFalha, quieto: true })) pronto(nome);
  };
  return (
    <>
      <h2>{de.antes ? `Editar ${de.antes}` : "Monstro novo"}</h2>
      {de.antes && !de.da_mesa && <p className="dica">Este é do livro. Gravar cria a sua versão, que passa a valer no lugar dele. Dá para voltar ao original depois.</p>}
      <div className="opcoes">
        <div><label htmlFor="g-nome">Nome</label><input id="g-nome" className="largo" maxLength={60} value={nome} onChange={(e) => setNome(e.target.value)} /></div>
        <div><label htmlFor="g-apelidos">Outros nomes, com vírgula</label><input id="g-apelidos" className="largo" maxLength={400} placeholder="para achar na busca" value={apelidos} onChange={(e) => setApelidos(e.target.value)} /></div>
      </div>
      <label htmlFor="g-texto">Ficha</label>
      <p className="dica">Mantenha o formato: os botões de ataque, a CA, os PV e a iniciativa saem deste texto.</p>
      <textarea id="g-texto" rows={20} maxLength={20000} value={texto} onChange={(e) => setTexto(e.target.value)} />
      <p role="alert" className="falhou">{falha}</p>
      <div className="botoes"><Botao className="cheio" acao={gravar}>Gravar</Botao><button type="button" onClick={desistir}>Cancelar</button></div>
    </>
  );
}

function Grupos({ grupos, reler }) {
  const { fazer } = useMesa(), [nome, setNome] = useRascunho("grupo|nome", ""), [quais, setQuais] = useRascunho("grupo|quais", ""), [falha, setFalha] = useState(""), [entrou, setEntrou] = useState("");
  const guardar = async (e) => {
    e.preventDefault();
    setFalha("");
    if (!nome.trim() || !quais.trim()) return setFalha("Preencha o nome do grupo e quem faz parte.");
    if (await fazer("grupo_guardar", { nome, quais }, { falhou: setFalha, quieto: true })) { setNome(""); setQuais(""); reler(); }
  };
  return (
    <>
      <h2>Grupos prontos</h2>
      <p className="dica">Monte antes da sessão e ponha todos no combate com um clique.</p>
      {grupos.map((g) => (
        <article key={g.nome}><h3>{g.nome}</h3><p>{g.quais}</p>
          <div className="botoes">
            <Botao className="cheio" acao={async () => { if (await fazer("monstro_adicionar", { quais: g.quais })) setEntrou(g.nome); }}>Pôr no combate</Botao>
            <button type="button" onClick={() => { setNome(g.nome); setQuais(g.quais); }}>Editar</button>
            <ComCerteza pergunta="Apagar o grupo?" acao={async () => { if (await fazer("grupo_apagar", { nome: g.nome }, { quieto: true })) reler(); }}>Apagar</ComCerteza>
            <span role="status">{entrou === g.nome && "Entrou no combate"}</span>
          </div>
        </article>
      ))}
      <form className="novo-grupo" autoComplete="off" onSubmit={guardar}>
        <label htmlFor="gr-nome">Nome do grupo</label><input id="gr-nome" maxLength={60} placeholder="Emboscada na ponte" value={nome} onChange={(e) => setNome(e.target.value)} />
        <label htmlFor="gr-quais">Quem faz parte</label><input id="gr-quais" maxLength={1000} placeholder="3 lobos, Capanga +2, Vulto = espectro" value={quais} onChange={(e) => setQuais(e.target.value)} />
        <p role="alert" className="falhou">{falha}</p>
        <button>{grupos.some((g) => semAcento(g.nome) === semAcento(nome.trim())) ? "Trocar o grupo" : "Guardar grupo"}</button>
      </form>
    </>
  );
}

function Folha({ nome, editar, apagou }) {
  const { erro, fazer } = useMesa(), [m, setM] = useState(null);
  useEffect(() => {
    let vale = true;
    setM(null);
    pedir("monstro_guardado", { filtros: { nome } }).then((r) => vale && setM(r), (e) => vale && erro(e));
    return () => { vale = false; };
  }, [nome, erro]);
  if (!m) return <p className="dica" role="status">Abrindo a ficha…</p>;
  const copia = { ...m, antes: "", nome: `${m.nome.replaceAll(",", "")} cópia`.slice(0, 60), apelidos: [] };
  return (
    <>
      <h2>{m.nome}</h2>
      <p className="miudo">{[m.en !== m.nome && m.en, m.da_mesa ? (m.troca_o_original ? "sua versão, no lugar da do livro" : "da sua mesa") : "SRD 5.1 (2014)", m.fonte].filter(Boolean).join(" · ")}</p>
      <Entrar key={m.nome} nome={m.nome} />
      <div className="md folha"><Texto>{m.texto}</Texto></div>
      <div className="botoes">
        <button type="button" onClick={() => editar({ ...m, antes: m.nome })}>Editar</button>
        <button type="button" onClick={() => editar(copia)}>Fazer uma cópia</button>
        {m.da_mesa && <ComCerteza pergunta={m.troca_o_original ? "Perder a sua versão?" : `Apagar ${m.nome}?`} acao={async () => { if (await fazer("monstro_apagar", { nome: m.nome }, { quieto: true })) apagou(m); }}>{m.troca_o_original ? "Voltar ao original" : "Apagar"}</ComCerteza>}
      </div>
    </>
  );
}

/** Todos os monstros, longe da luta: procurar, mudar, criar e deixar grupos prontos. */
export default function Monstros() {
  const { erro } = useMesa(), [dados, setDados] = useState(null);
  const [busca, setBusca] = useRascunho("monstros|busca", ""), [nd, setNd] = useRascunho("monstros|nd", ""), [tipo, setTipo] = useRascunho("monstros|tipo", ""), [quais, setQuais] = useRascunho("monstros|da-mesa", false);
  const [aberto, setAberto] = useRascunho("monstros|aberto", ""), [edita, setEdita] = useRascunho("monstros|edita", null), [versao, setVersao] = useState(0); // sem nenhum aberto: os grupos
  const reler = useCallback(() => pedir("monstros").then(setDados, erro), [erro]);
  useEffect(() => { reler(); }, [reler]);
  if (!dados) return <main className="area"><p role="status">Lendo os monstros…</p></main>;
  const alvo = semAcento(busca).split(/\s+/).filter(Boolean);
  const nomeDe = (m) => semAcento([m.nome, m.en, ...m.apelidos].join(" ")), comeca = (m) => (alvo.length && semAcento(m.nome).startsWith(alvo[0]) ? 0 : 1);
  const achados = dados.monstros.filter((m) => (!nd || m.nd === nd) && (!tipo || m.tipo === tipo) && (!quais || m.da_mesa) && alvo.every((p) => nomeDe(m).includes(p)))
    .sort((a, b) => comeca(a) - comeca(b) || a.nome.localeCompare(b.nome, "pt-BR"));
  const nds = [...new Set(dados.monstros.map((m) => m.nd))].sort((a, b) => valorDoNd(a) - valorDoNd(b)), tipos = [...new Set(dados.monstros.map((m) => m.tipo))].sort((a, b) => a.localeCompare(b, "pt-BR"));
  const ver = (nome) => { setEdita(null); setAberto(nome); requestAnimationFrame(() => { if (matchMedia("(max-width:900px)").matches) document.querySelector(".detalhe")?.scrollIntoView(); }); };
  const editar = (de) => { for (const k of ["nome", "apelidos", "texto"]) largarRascunho(`editor|${k}`); setEdita(de); requestAnimationFrame(() => document.getElementById("g-nome")?.focus()); };
  return (
    <main className="area fichas">
      <section className="lista" aria-label="Todos os monstros">
        <div className="titulo"><h2>Monstros</h2><button type="button" className="cheio" onClick={() => editar({ antes: "", nome: "", apelidos: [], texto: MODELO })}>Criar monstro</button></div>
        <label htmlFor="mo-busca">Procurar</label>
        <input id="mo-busca" type="search" maxLength={100} placeholder="lobo, wolf, vampiro" value={busca} onChange={(e) => setBusca(e.target.value)} />
        <div className="filtros">
          <select aria-label="Nível de desafio" value={nd} onChange={(e) => setNd(e.target.value)}><option value="">Todo ND</option>{nds.map((n) => <option key={n} value={n}>ND {n}</option>)}</select>
          <select aria-label="Tipo" value={tipo} onChange={(e) => setTipo(e.target.value)}><option value="">Todo tipo</option>{tipos.map((t) => <option key={t} value={t}>{t}</option>)}</select>
        </div>
        <Grupo rotulo="De onde" opcoes={[[false, "Todos"], [true, "Da mesa"]]} valor={quais} mudar={setQuais} />
        <p className="dica" role="status">{achados.length} {achados.length === 1 ? "monstro" : "monstros"}{achados.length > MOSTRAR && `. Mostro os ${MOSTRAR} primeiros: escreva um nome ou use os filtros`}.</p>
        <button type="button" aria-pressed={!aberto && !edita} onClick={() => ver("")}>Grupos prontos ({dados.grupos.length})</button>
        <ul>{achados.slice(0, MOSTRAR).map((m) => (
          <li key={m.nome}><button type="button" aria-current={(!edita && aberto === m.nome) || undefined} onClick={() => ver(m.nome)}>
            <Retrato de={{ nome: m.nome, monstro: { de: m.nome, tipo: m.tipo, pv_maximo: 1 } }} /><span><b>{m.nome}</b><small>{m.tipo} · ND {m.nd} · CA {m.ca} · {m.pv} PV{m.da_mesa && " · da mesa"}</small></span>
          </button></li>
        ))}</ul>
      </section>
      <section className="detalhe" aria-label={edita ? "Editar monstro" : aberto || "Grupos prontos"}>
        {edita ? <Editor key={edita.antes || edita.nome} de={edita} desistir={() => setEdita(null)} pronto={(nome) => { reler(); setVersao(versao + 1); ver(nome.trim().replace(/\s+/g, " ")); }} />
          : aberto ? <Folha key={`${aberto} ${versao}`} nome={aberto} editar={editar} apagou={(m) => { reler(); setVersao(versao + 1); if (!m.troca_o_original) setAberto(""); }} />
          : <Grupos grupos={dados.grupos} reler={reler} />}
      </section>
    </main>
  );
}
