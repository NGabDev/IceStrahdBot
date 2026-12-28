import { useState } from "react";
import { Botao, Grupo, sinal, Texto, useMesa, VANTAGENS } from "./comum.jsx";

const rotulo = (r) => ({ dano: `Rolar ${r.dados} (${r.tipo})`, cura: `Curar ${r.dados}`, temporarios: `${r.dados} PV temporários` })[r.para] ?? `Rolar ${r.dados}`;

function Magia({ m, cd, ataque, atacar, conjurar }) {
  const [topo, ...resto] = m.texto.split("\n"), [, tempo, alcance] = topo.replace(/\*/g, "").split(" · ");
  const notas = [tempo, alcance, m.concentracao && "concentração", m.salva && `teste de ${m.salva}${cd ? `, CD ${cd}` : ""}`,
    !m.preparada && (m.ritual ? "não preparada: só como ritual" : "não preparada")].filter(Boolean);
  return (
    <article className={`magia ${m.preparada ? "" : "guardada"}`}>
      <h4>{m.nome}</h4>
      <p>{notas.join(" · ")}</p>
      <div className="botoes">
        {m.ataque && <Botao className="cheio" acao={() => atacar(m.ataque)}>Atacar {sinal(ataque)}</Botao>}
        {m.rolagens.map((r, i) => <Botao key={i} className={m.ataque ? "" : "cheio"} acao={() => conjurar(m.valor, i)}>{rotulo(r)}</Botao>)}
        {!m.ataque && !m.rolagens.length && <Botao acao={() => conjurar(m.valor, 0)}>Conjurar</Botao>}
      </div>
      {m.texto ? <details><summary>Ler a regra</summary><div className="md"><p className="miudo">{topo}</p><Texto>{resto.join("\n")}</Texto></div></details>
        : <p className="dica">Não encontrei a página desta magia na base de regras. Veja no Ice5e.</p>}
    </article>
  );
}

export default function Magias({ ficha }) {
  const { fazer } = useMesa(), { lista, espacos, cd, ataque } = ficha.magias;
  const [vantagem, setVantagem] = useState(0);
  if (!lista.length) return <p className="dica">Nenhuma magia nesta ficha. Se deveria ter, confira no Ice5e e atualize em <b>Ajustes</b>.</p>;
  const atacar = async (arma) => { if (await fazer("ataque", { personagem: ficha.nome, arma, vantagem })) setVantagem(0); };
  const conjurar = (magia, rolagem) => fazer("magia", { personagem: ficha.nome, magia, rolagem });
  return (
    <>
      <div className="opcoes">
        {cd && <p className="conjura"><b>CD {cd}</b> <b>Ataque {sinal(ataque)}</b></p>}
        {lista.some((m) => m.ataque) && <div><label>Próximo ataque</label><Grupo rotulo="Vantagem no próximo ataque" opcoes={VANTAGENS} valor={vantagem} mudar={setVantagem} /></div>}
      </div>
      {[...new Set(lista.map((m) => m.nivel))].map((n) => {
        const e = espacos.find(([nivel]) => nivel === n);
        return (
          <section key={n}>
            <h3>{n ? `${n}º nível` : "Truques"}{e && <small> {e[1]} de {e[2]} espaços na ficha</small>}</h3>
            <div className="magias">{lista.filter((m) => m.nivel === n).map((m) => <Magia key={m.valor} {...{ m, cd, ataque, atacar, conjurar }} />)}</div>
          </section>
        );
      })}
      <p className="dica">Os espaços são os da ficha: quem conjura desconta no Ice5e. Com espaço de nível maior, some o que a regra manda no campo de dados, embaixo.</p>
    </>
  );
}
