import { useState } from "react";
import { Botao, ComCerteza, useMesa } from "./comum.jsx";
import Personagem, { DE_FICHA, Enviar } from "./Personagem.jsx";
import Retrato from "./Retrato.jsx";

const mexida = (f) => f.espacos.some(([, restam, , naFicha]) => restam !== naFicha);

/** Cuidar das fichas longe da luta: buscar todas, conferir, link e quem joga. */
export default function Fichas({ aberta, abrir, aba, setAba }) {
  const { estado, fazer } = useMesa(), [novo, setNovo] = useState(false);
  const { fichas } = estado, f = fichas.find((x) => x.chave === aberta) ?? fichas[0];
  const comLink = fichas.filter((x) => x.link), perdem = comLink.filter(mexida);
  const buscar = () => fazer("atualizar_todas");
  const rotulo = `Atualizar ${comLink.length === fichas.length ? "todas" : `${comLink.length} de ${fichas.length}`}`;
  return (
    <main className="area fichas">
      <section className="lista" aria-label="Todas as fichas">
        <div className="titulo"><h2>Fichas</h2>
          {perdem.length ? <ComCerteza className="cheio" pergunta="Perder o gasto e atualizar?" acao={buscar}>{rotulo}</ComCerteza> : <Botao className="cheio" disabled={!comLink.length} acao={buscar}>{rotulo}</Botao>}
        </div>
        {perdem.length > 0 && <p className="dica alerta">Os espaços de magia gastos aqui voltam ao que está no Ice5e: {perdem.map((x) => x.nome).join(", ")}. Passe para lá antes.</p>}
        {comLink.length < fichas.length && <p className="dica">Só dá para buscar quem tem o link de dados guardado.</p>}
        <ul>{fichas.map((x) => (
          <li key={x.chave}><button type="button" aria-current={!novo && x === f || undefined} onClick={() => { setNovo(false); abrir(x.chave); }}>
            <Retrato de={x} /><span><b>{x.nome}</b><small>{x.resumo}</small><small>{x.jogador ? `joga: ${x.jogador}` : "sem jogador"} · {x.link ? "com link" : "sem link"}</small><small>versão de {x.exportada}</small></span>
          </button></li>
        ))}</ul>
        <button type="button" aria-pressed={novo} onClick={() => setNovo(!novo)}>Guardar uma ficha nova</button>
      </section>
      <section className="detalhe" aria-label={novo || !f ? "Ficha nova" : f.nome}>
        {novo || !f ? <><h2>Ficha nova</h2><Enviar /></> : <><h2>{f.nome}</h2><Personagem key={f.chave} f={f} aba={aba} setAba={setAba} abas={DE_FICHA} /></>}
      </section>
    </main>
  );
}
