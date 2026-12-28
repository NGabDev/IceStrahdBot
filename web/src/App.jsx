import { useEffect, useState } from "react";

async function chamar(caminho, opcoes) {
  const inicio = performance.now();
  const r = await fetch(caminho, opcoes);
  const dados = await r.json().catch(() => ({ erro: "O servidor não respondeu direito." }));
  if (!r.ok) throw new Error(dados.erro);
  return { ...dados, ms: Math.round(performance.now() - inicio) };
}

// **negrito**, *itálico* e __sublinhado__ do Discord; o resto é texto puro, nunca HTML
const MARCAS = [["**", "strong"], ["__", "u"], ["*", "em"]];
function Texto({ children }) {
  return children.split(/(\*\*.+?\*\*|__.+?__|\*[^*\n]+\*)/g).map((t, i) => {
    if (i % 2 === 0) return t;
    const [marca, Tag] = MARCAS.find(([m]) => t.startsWith(m));
    return <Tag key={i}>{t.slice(marca.length, -marca.length)}</Tag>;
  });
}

export default function App() {
  const [busca, setBusca] = useState("");
  const [lista, setLista] = useState(null);
  const [regra, setRegra] = useState(null);
  const [aviso, setAviso] = useState("");
  const [medidas, setMedidas] = useState([]);

  useEffect(() => {
    const parar = new AbortController();
    const espera = setTimeout(async () => {
      try {
        const r = await chamar(`/api?busca=${encodeURIComponent(busca)}`, { signal: parar.signal });
        setLista(r.achados);
        setAviso("");
        setMedidas((m) => [{ busca, ms: r.ms, codigo: r.ms_no_codigo, acordou: r.acordou_agora }, ...m].slice(0, 8));
      } catch (erro) {
        if (!parar.signal.aborted) setAviso(erro.message);
      }
    }, 150);
    return () => {
      clearTimeout(espera);
      parar.abort();
    };
  }, [busca]);

  async function abrir(id) {
    try {
      setRegra(await chamar(`/api?regra=${id}`));
      setAviso("");
    } catch (erro) {
      setAviso(erro.message);
    }
  }

  async function registrar() {
    try {
      const r = await chamar("/api?registrar", { method: "POST" });
      setAviso(`Comandos prontos no Discord: /${r.registrados.join(", /")}`);
    } catch (erro) {
      setAviso(erro.message);
    }
  }

  return (
    <main>
      <h1>Regras da mesa <small>teste no Vercel</small></h1>
      <label htmlFor="busca">O que você quer consultar?</label>
      <input id="busca" type="search" autoFocus value={busca} placeholder="Ex.: agarrar, caído, bola de fogo"
        onChange={(e) => setBusca(e.target.value)} />
      <p role="status" className="aviso">{aviso}</p>
      <div className="colunas">
        <section aria-label="Resultados">
          {!lista && !aviso && <p>Acordando o servidor…</p>}
          {lista?.length === 0 && <p>Não encontrei. Tente com outras palavras.</p>}
          <ul>
            {lista?.map((a) => (
              <li key={a.id}><button onClick={() => abrir(a.id)}>{a.nome}</button></li>
            ))}
          </ul>
        </section>
        <article aria-live="polite">
          {regra ? (
            <>
              <h2>{regra.titulo}</h2>
              <p className="texto"><Texto>{regra.texto}</Texto></p>
              {regra.campos.map(([nome, valor]) => (
                <div key={nome}><h3>{nome}</h3><p className="texto"><Texto>{valor}</Texto></p></div>
              ))}
              <footer>{regra.rodape}</footer>
            </>
          ) : (
            <p>Escolha um resultado para ler a regra.</p>
          )}
        </article>
      </div>
      <details open>
        <summary>Medidas de tempo</summary>
        <table>
          <thead><tr><th>Busca</th><th>Total</th><th>No código</th><th>Servidor</th></tr></thead>
          <tbody>
            {medidas.map((m, i) => (
              <tr key={medidas.length - i}>
                <td>{m.busca || "(vazia)"}</td><td>{m.ms} ms</td><td>{m.codigo} ms</td>
                <td>{m.acordou ? "acordou agora" : "já acordado"}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <button onClick={registrar}>Registrar comandos no bot de teste</button>
      </details>
    </main>
  );
}
