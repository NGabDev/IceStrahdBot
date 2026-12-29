import { useEffect, useState } from "react";
import { Botao, ComCerteza, marcasDe, pedir, sinal, Texto, useMesa, Vida } from "./comum.jsx";
import { participantes } from "./Faixa.jsx";
import Retrato from "./Retrato.jsx";

const ANDAR = { walk: "", fly: "voo ", swim: "natação ", climb: "escalada ", burrow: "escavação " };

/** O que falta resolver em cada ficha, do mais urgente ao que é só confirmar. */
function pendencias(f, g, agora) {
  const gasto = f.espacos.filter(([, restam, , naFicha]) => restam !== naFicha);
  return [
    ...g.corrigir.map((t) => ["Corrigir", t]),
    ...(agora && agora.pv[0] !== f.pv[0] ? [["Passar", `Para o Ice5e: PV ${agora.pv[0]} de ${agora.pv[1]}. Na ficha estão ${f.pv[0]}.`]] : []),
    ...(gasto.length ? [["Passar", `Para o Ice5e: ${gasto.map(([n, restam, total]) => `espaços de ${n}º nível, restam ${restam} de ${total}`).join("; ")}.`]] : []),
    ...g.confirmar.map((t) => ["Confirmar", t]),
  ];
}

function Situacao({ irPara }) {
  const { estado, fazer } = useMesa(), c = estado.combate, vez = c.aberto && participantes(estado).find((p) => p.quem === c.vez);
  return (
    <div className="chamada">
      <p>{!c.aberto ? "Nenhum combate agora." : vez ? <>Combate na rodada <b>{c.rodada}</b>, vez de <b>{vez.nome}</b>.</> : c.rolado ? "Iniciativa rolada. Falta começar o combate." : "Combate montado. Falta rolar a iniciativa."}</p>
      <Botao className="cheio" acao={async () => { if (c.aberto || await fazer("combate_montar", {}, { quieto: true })) irPara("combate"); }}>{c.aberto ? "Voltar ao combate" : "Montar combate"}</Botao>
    </div>
  );
}

/** PDF 187: PV e espaços cheios, um nível a menos de exaustão. Só fora da luta e para quem tem pelo menos 1 PV. */
function Descanso({ linhas }) {
  const { fazer, estado } = useMesa(), podem = linhas.filter(({ agora }) => agora.pv[0] > 0), caidos = linhas.filter(({ agora }) => agora.pv[0] <= 0);
  if (estado.combate.aberto || !linhas.length) return null;
  return (
    <div className="chamada descanso">
      <p>Os PV e as condições continuam de uma luta para a outra.{caidos.length > 0 && <> Com 0 PV não dá para descansar: <b>{caidos.map(({ f }) => f.nome).join(", ")}</b>.</>}</p>
      {estado.combate.desfazer && <Botao acao={() => fazer("combate_desfazer")}>Desfazer: {estado.combate.desfazer}</Botao>}
      {podem.length > 0 && <ComCerteza pergunta={`Descansar ${podem.length === 1 ? podem[0].f.nome : `os ${podem.length}`}?`} rotulo="Descanso longo do grupo" acao={() => fazer("descanso_longo", { quais: podem.map(({ f }) => f.chave) })}>Descanso longo</ComCerteza>}
    </div>
  );
}

/** Leva os PV e as condições daqui para o Ice5e. O jogador aceita na ficha dele. */
function ParaOIce() {
  const { fazer, estado } = useMesa(), com = estado.fichas.filter((f) => f.escrita).length;
  if (!com) return null;
  return (
    <div className="chamada para-ice">
      <p>Os PV e as condições daqui podem ir para o Ice5e. Cada jogador aceita na ficha dele. {com} de {estado.fichas.length} com link de escrita.</p>
      <Botao acao={() => fazer("mandar_ice")}>Mandar para o Ice5e</Botao>
    </div>
  );
}

/** Quem faz melhor cada perícia: para pedir o teste à pessoa certa, ou saber quem deixar brilhar. */
function Melhores({ grupo }) {
  const { estado } = useMesa();
  return (
    <ul className="melhores">
      {Object.entries(estado.testes).filter(([k]) => k.startsWith("p:")).map(([k, nome]) => {
        const p = k.slice(2), topo = Math.max(...grupo.map((g) => g.pericias[p])), melhores = grupo.filter((g) => g.pericias[p] === topo);
        return <li key={k}><span>{nome}</span><b>{sinal(topo)}</b><small>{melhores.length === grupo.length && grupo.length > 1 ? "todos" : melhores.map((g) => g.nome).join(", ")}</small></li>;
      })}
    </ul>
  );
}

export default function Geral({ irPara, abrirFicha }) {
  const { estado, erro } = useMesa(), [grupo, setGrupo] = useState(null);
  const versao = JSON.stringify(estado.fichas);
  useEffect(() => {
    let vale = true;
    pedir("geral").then((r) => vale && setGrupo(r.personagens), (e) => vale && erro(e));
    return () => { vale = false; };
  }, [versao, erro]);
  const linhas = estado.fichas.map((f) => ({ f, g: grupo?.find((g) => g.chave === f.chave), agora: estado.combate.jogadores.find((j) => j.chave === f.chave) }));
  const prontas = linhas.filter((l) => l.g), faltam = prontas.map((l) => ({ ...l, lista: pendencias(l.f, l.g, l.agora) })).filter((l) => l.lista.length);
  const semLink = linhas.filter((l) => !l.f.link), semDono = linhas.filter((l) => !l.f.jogador), nomes = (l) => l.map(({ f }) => f.nome).join(", ");
  return (
    <main className="area">
      <Situacao irPara={irPara} />
      <h2>O grupo</h2>
      {!grupo ? <p className="dica" role="status">Lendo as fichas…</p> : !linhas.length ? <p>Nenhuma ficha guardada ainda.</p> : <>
        <div className="rolavel" tabIndex={0} role="region" aria-label="Tabela do grupo">
          <table className="grupo-todo">
            <thead><tr><th>Personagem</th><th>PV</th><th>CA</th><th><abbr title="Percepção passiva">Percepção</abbr></th><th><abbr title="Intuição passiva">Intuição</abbr></th><th><abbr title="Investigação passiva">Investigação</abbr></th><th>Iniciativa</th><th>Andar</th><th>CD</th><th>Espaços</th></tr></thead>
            <tbody>{prontas.map(({ f, g, agora }) => {
              const [pv, max] = agora ? agora.pv : f.pv, marcas = marcasDe(f, agora, estado);
              return (
                <tr key={f.chave}>
                  <th scope="row"><button type="button" onClick={() => abrirFicha(f.chave, "Ficha")}><Retrato de={f} /><span>{f.nome}<small>{f.resumo}</small>{marcas.length > 0 && <small className="cond">{marcas.join(", ")}</small>}</span></button></th>
                  <td className="vida"><Vida pv={pv} max={max} /></td>
                  <td data-nome="CA"><b>{f.ca}</b></td>
                  {[["perception", "Percepção"], ["insight", "Intuição"], ["investigation", "Investigação"]].map(([k, nome]) => <td key={k} data-nome={nome}>{k === "perception" ? <b>{g.passivas[k]}</b> : g.passivas[k]}</td>)}
                  <td data-nome="Iniciativa">{sinal(g.iniciativa)}</td>
                  <td data-nome="Andar">{Object.entries(g.desloca).map(([k, n]) => `${ANDAR[k] ?? ""}${n} pés`).join(", ") || "?"}{g.escuro && <small>vê no escuro</small>}</td>
                  <td data-nome="CD">{g.cd}</td>
                  <td data-nome="Espaços">{f.espacos.map(([n, restam, total]) => <span key={n} className="nivel">{n}º: <b>{restam}</b> de {total}</span>)}</td>
                </tr>
              );
            })}</tbody>
          </table>
        </div>
        <p className="dica">Percepção, Intuição e Investigação são as passivas: 10 mais o bônus. Os PV são os de agora: o que mudou na luta continua valendo até a ficha mudar no Ice5e.</p>
        <Descanso linhas={linhas.filter((l) => l.agora)} /><ParaOIce />
        <div className="colunas">
          <section>
            <h2>O que falta resolver</h2>
            {!faltam.length && !semLink.length && !semDono.length && <p>Nada pendente nas fichas.</p>}
            {semLink.length > 0 && <article><h3>Sem link de dados do Ice5e</h3><p>{nomes(semLink)}. Sem o link, a ficha não atualiza sozinha.</p></article>}
            {semDono.length > 0 && <article><h3>Sem jogador</h3><p>{nomes(semDono)}</p></article>}
            {faltam.map(({ f, lista }) => (
              <article key={f.chave}><h3><button type="button" className="leve" onClick={() => abrirFicha(f.chave, "Conferência")}>{f.nome}</button></h3><ul>{lista.map(([tipo, t], i) => <li key={i} className="md"><b>{tipo}.</b> <Texto>{t}</Texto></li>)}</ul></article>
            ))}
          </section>
          <section><h2>Quem faz melhor</h2>{prontas.length > 0 && <Melhores grupo={prontas.map((l) => l.g)} />}</section>
        </div>
      </>}
    </main>
  );
}
