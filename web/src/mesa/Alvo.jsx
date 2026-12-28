import { useEffect, useRef } from "react";
import { Botao, ComCerteza, Escudo, useMesa, useMonstro, Vida } from "./comum.jsx";
import Duelo from "./Duelo.jsx";
import { participantes } from "./Faixa.jsx";
import Morte from "./Morte.jsx";
import Retrato from "./Retrato.jsx";
import Sofrer from "./Sofrer.jsx";

function Criatura({ nome }) {
  const { estado, alvoN: n, setAlvoN, agirCom } = useMesa();
  const { f, usar, gravar } = useMonstro(nome), escolheu = useRef(false);
  useEffect(() => { if (f && !escolheu.current) { escolheu.current = true; setAlvoN(Math.max(0, f.pv.findIndex((p) => p !== 0))); } }, [f, setAlvoN]); // abre no primeiro de pé
  if (!f) return <p className="dica" role="status">Abrindo…</p>;
  if (!f.pv_maximo) return <><p>Sem PV nem CA, não dá para marcar dano.</p><button type="button" className="cheio" onClick={() => agirCom(`m:${nome}`, "Mudar")}>Pôr PV e CA</button></>;
  return (
    <>
      {f.pv.length > 1 && (
        <div className="alvos" role="group" aria-label="Qual do grupo">
          {f.pv.map((p, k) => <button key={k} type="button" aria-pressed={k === n} onClick={() => setAlvoN(k)}><Vida pv={p} max={f.pv_maximo} numero={k + 1} />{f.marcas[k] && <small>{f.marcas[k]}</small>}</button>)}
        </div>
      )}
      <Sofrer key={n} pv={f.pv[n] ?? 0} max={f.pv_maximo} tipos={estado.danos} lista={f.lista_condicoes} condicoes={f.condicoes[n] ?? {}} origens={f.origens} defesas={f.defesas}
        ferir={(partes, origem, falhou) => usar("monstro_dano", { quem: n, partes, origem }, "", falhou)}
        mudarPv={(v, falhou) => gravar({ pv: f.pv.map((p, k) => (k === n ? v : p)) }, falhou)}
        marcar={(condicao, nivel) => usar("monstro_condicao", { quem: n, condicao, nivel })} />
    </>
  );
}

function Jogador({ chave, nome }) {
  const { estado, fazer } = useMesa(), j = estado.combate.jogadores.find((x) => x.chave === chave);
  const sofrer = (comando, campos, opcoes) => fazer(comando, { personagem: nome, ...campos }, { para: "", ...opcoes });
  return (
    <>
      {j.pv[0] === 0 && <Morte nome={nome} morte={j.morte} />}
      <Sofrer pv={j.pv[0]} max={j.pv[1]} tipos={estado.danos} lista={estado.condicoes} condicoes={j.condicoes}
        ferir={(partes, _, falhou) => sofrer("jogador_dano", { partes }, { falhou })}
        mudarPv={(pv, falhou) => sofrer("jogador_editar", { pv }, { quieto: true, falhou })}
        marcar={(condicao, nivel) => sofrer("jogador_condicao", { condicao, nivel })} />
      <p className="dica">Vale só neste combate. A ficha no Ice5e não muda.</p>
    </>
  );
}

/** O lado direito do palco: em quem se bate. */
export default function Alvo({ golpes, dispensar }) {
  const { estado, alvo, ator, agirCom, fazer } = useMesa(), c = estado.combate;
  const p = participantes(estado).find((x) => x.quem === alvo);
  if (!p) return (
    <div className="convite">
      {golpes ? <Duelo golpes={golpes} fechar={dispensar} /> : <><h2>Em quem?</h2><p>Clique em alguém na faixa de cima. Aqui você vê se o golpe acertou, dá dano, cura e põe condições.</p></>}
    </div>
  );
  return (
    <>
      <div className="fundo" aria-hidden="true"><Retrato de={p} /></div>
      <div className="topo">
        <Retrato de={p} className="talha" />
        <div className="quem"><small>Alvo{p.monstro?.pv_maximo && ` · ${p.monstro.de}`}</small><h2>{p.nome}</h2>
          {p.vidas.length === 1 && <Vida pv={p.vidas[0][0]} max={p.vidas[0][1]} />}</div>
        <Escudo ca={p.ca} />
      </div>
      {golpes && <Duelo golpes={golpes} fechar={dispensar} />}
      {p.monstro ? <Criatura key={p.nome} nome={p.nome} /> : <Jogador key={alvo} chave={alvo.slice(2)} nome={p.nome} />}
      <div className="botoes pe">
        {ator !== alvo && <button type="button" onClick={() => agirCom(alvo)}>Abrir ficha e agir</button>}
        {c.vez && c.vez !== alvo && p.total !== null && <Botao acao={async () => { if (await fazer("combate_vez", { para: alvo }, { quieto: true })) agirCom(alvo); }}>Dar a vez</Botao>}
        {p.monstro && <ComCerteza className="firme" pergunta="Tirar?" rotulo={`Tirar ${p.nome} do combate`} acao={() => fazer("monstro_remover", { qual: p.nome })}>Tirar do combate</ComCerteza>}
      </div>
    </>
  );
}
