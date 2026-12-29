import { useEffect } from "react";
import { Botao, Grupo, porRascunho, sinal, Texto, turnoDe, useMesa, useRascunho, VANTAGENS } from "./comum.jsx";

const rotulo = (r) => ({ dano: `Rolar ${r.dados} (${r.tipo})`, cura: `Curar ${r.dados}`, temporarios: `${r.dados} PV temporários` })[r.para] ?? `Rolar ${r.dados}`;

function Magia({ m, cd, ataque, espacos, espaco, escolher, saiu, atacar, conjurar }) {
  const [topo, ...resto] = m.texto.split("\n"), [, tempo, alcance] = topo.replace(/\*/g, "").split(" · ");
  const notas = [tempo, alcance, m.concentracao && "concentração", m.salva && `teste de ${m.salva}${cd ? `, CD ${cd}` : ""}`,
    !m.preparada && (m.ritual ? "não preparada: só como ritual" : "não preparada")].filter(Boolean);
  const servem = espacos.filter(([n]) => n >= m.nivel);
  return (
    <article className={`magia ${m.preparada ? "" : "guardada"}`}>
      <h4>{m.nome}</h4>
      <p>{notas.join(" · ")}</p>
      <div className="botoes">
        {m.ataque && <Botao className="cheio" acao={() => atacar(m)}>Atacar {sinal(ataque)}</Botao>}
        {m.rolagens.map((r, i) => <Botao key={i} className={m.ataque ? "" : "cheio"} acao={() => conjurar(m, i)}>{rotulo(r)}</Botao>)}
        {!m.ataque && !m.rolagens.length && <Botao acao={() => conjurar(m, 0)}>Conjurar</Botao>}
        {m.nivel > 0 && servem.length > 0 && (
          <select className="gasta" aria-label={`Espaço para ${m.nome}`} value={espaco} onChange={(e) => escolher(m, Number(e.target.value))}>
            {servem.map(([n, restam]) => <option key={n} value={n}>Gasta 1 de {n}º nível ({restam ? `restam ${restam}` : "acabou"})</option>)}
            <option value={0}>{m.ritual ? "Ritual: não gasta" : "Não gasta espaço"}</option>
          </select>
        )}
      </div>
      {saiu && espaco === 0 && <p className="dica">Já gastou o espaço neste turno. Os próximos dados são da mesma conjuração.</p>}
      {m.texto ? <details><summary>Ler a regra</summary><div className="md"><p className="miudo">{topo}</p><Texto>{resto.join("\n")}</Texto></div></details>
        : <p className="dica">Não encontrei a página desta magia na base de regras. Veja no Ice5e.</p>}
    </article>
  );
}

/** escolhas: {magia: espaço a gastar}. Mora no personagem e vale pelo turno: trocar de aba, de área ou abrir outra ficha não faz gastar de novo. */
export function useEscolhas(chave, espacos) {
  const { estado: { combate: c } } = useMesa(), onde = `luta|escolhas|${turnoDe(c)}|${chave}`;
  const [escolhas, setEscolhas] = useRascunho(onde, {});
  const soma = espacos.reduce((s, [, restam]) => s + restam, 0), [antes, setAntes] = useRascunho(`luta|soma|${chave}`, soma);
  useEffect(() => {
    if (soma > antes) setEscolhas({}); // devolveu ou desfez: a próxima conjuração volta a gastar
    setAntes(soma);
  }, [soma]);
  useEffect(() => (c.vez ? undefined : () => porRascunho(onde, {})), [onde, c.vez]); // fora da luta não há turno: sair da ficha recomeça
  return [escolhas, setEscolhas];
}

export default function Magias({ ficha, espacos, escolhas, setEscolhas }) {
  const { estado, fazer } = useMesa(), { lista, cd, ataque } = ficha.magias;
  const [vantagem, setVantagem] = useRascunho(`luta|vantagem-magia|${turnoDe(estado.combate)}|${ficha.chave}`, 0);
  if (!lista.length) return <p className="dica">Nenhuma magia nesta ficha. Se deveria ter, confira no Ice5e e atualize em <b>Mais</b>, <b>Ajustes</b>.</p>;
  const espacoDe = (m) => !m.nivel ? 0 : escolhas[m.valor]?.espaco ?? (m.ritual && !m.preparada ? 0 : espacos.find(([n]) => n >= m.nivel)?.[0] ?? 0);
  const escolher = (m, espaco, saiu = false) => setEscolhas((e) => ({ ...e, [m.valor]: { espaco, saiu } }));
  // vários dados da mesma conjuração (raios, dardos, ataque e depois dano) gastam um espaço só
  const saiu = (m, espaco) => { if (espaco && (m.ataque || m.rolagens.length)) escolher(m, 0, true); };
  const atacar = async (m) => {
    const espaco = espacoDe(m);
    if (await fazer("ataque", { personagem: ficha.nome, arma: m.ataque, vantagem, magia: m.valor, espaco })) { setVantagem(0); saiu(m, espaco); }
  };
  const conjurar = async (m, rolagem) => {
    const espaco = espacoDe(m);
    if (await fazer("magia", { personagem: ficha.nome, magia: m.valor, rolagem, espaco })) saiu(m, espaco);
  };
  const mudar = (nivel, restam) => fazer("espacos", { personagem: ficha.nome, nivel, restam }, { quieto: true });
  return (
    <>
      <div className="opcoes">
        {cd && <p className="conjura"><b>CD {cd}</b> <b>Ataque {sinal(ataque)}</b></p>}
        {lista.some((m) => m.ataque) && <div><label>Próximo ataque</label><Grupo rotulo="Vantagem no próximo ataque" opcoes={VANTAGENS} valor={vantagem} mudar={setVantagem} /></div>}
      </div>
      {espacos.length > 0 && (
        <div className="espacos">
          <h3>Espaços de magia</h3>
          <ul>
            {espacos.map(([n, restam, total]) => (
              <li key={n}>
                <span>{n}º nível</span>
                <span className="casas" aria-hidden="true">{Array.from({ length: total }, (_, i) => <i key={i} className={i < restam ? "cheia" : ""} />)}</span>
                <b>{restam} de {total}</b>
                <Botao aria-label={`Gastar um espaço de ${n}º nível`} title="Gastar um" disabled={!restam} acao={() => mudar(n, restam - 1)}>−</Botao>
                <Botao aria-label={`Devolver um espaço de ${n}º nível`} title="Devolver um" disabled={restam >= total} acao={() => mudar(n, restam + 1)}>+</Botao>
              </li>
            ))}
          </ul>
        </div>
      )}
      {[...new Set(lista.map((m) => m.nivel))].map((n) => (
        <section key={n}>
          <h3>{n ? `${n}º nível` : "Truques"}</h3>
          {espacos.some(([nivel, restam]) => nivel === n && !restam) && <p className="dica alerta">Sem espaço de {n}º nível. Dá para conjurar mesmo assim, e nada é descontado.</p>}
          <div className="magias">{lista.filter((m) => m.nivel === n).map((m) => <Magia key={m.valor} {...{ m, cd, ataque, espacos, escolher, atacar, conjurar }} espaco={espacoDe(m)} saiu={escolhas[m.valor]?.saiu} />)}</div>
        </section>
      ))}
      <p className="dica">O que você gasta aqui fica só na Mesa. Quem joga desconta no Ice5e, e ao atualizar a ficha volta a valer o que está lá. Com espaço de nível maior, some o que a regra manda no campo de dados, embaixo.</p>
    </>
  );
}
