import { Botao, ComCerteza, Escudo, Texto, turnoDe, useMesa, useMonstro, useRascunho, Vida } from "./comum.jsx";
import Concentra, { EtiquetaDeConcentracao } from "./Concentra.jsx";
import Duelo from "./Duelo.jsx";
import { participantes } from "./Faixa.jsx";
import Morte from "./Morte.jsx";
import { Folha, useFicha } from "./Personagem.jsx";
import Retrato from "./Retrato.jsx";
import Sofrer from "./Sofrer.jsx";

function Criatura({ nome, ver }) {
  const { estado, alvoN: n, setAlvoN, agirCom } = useMesa();
  const { f, usar, gravar } = useMonstro(nome);
  const m = estado.combate.monstros.find((x) => x.nome === nome);
  if (!f || !m) return <p className="dica" role="status">Abrindo…</p>;
  if (!f.pv_maximo) return <><p>Sem PV nem CA, não dá para marcar dano.</p><button type="button" className="cheio" onClick={() => agirCom(`m:${nome}`, "Mudar")}>Pôr PV e CA</button></>;
  return (
    <>
      {f.pv.length > 1 && (
        <div className="alvos" role="group" aria-label="Qual do grupo">
          {f.pv.map((p, k) => <button key={k} type="button" aria-pressed={k === n} onClick={() => setAlvoN(k)}><Vida pv={p} max={f.pv_maximo} numero={k + 1} />{m.marcas[k] && <small>{m.marcas[k]}</small>}</button>)}
        </div>
      )}
      {ver ? <div className="md folha"><Texto>{f.texto}</Texto></div> : <Sofrer key={n} id={`m:${nome}|${n}`} pv={f.pv[n] ?? 0} max={f.pv_maximo} tipos={estado.danos} lista={f.lista_condicoes} condicoes={f.condicoes[n] ?? {}} prazos={m.prazos[n]} origens={f.origens} defesas={f.defesas}
        ferir={(partes, origem, falhou) => usar("monstro_dano", { quem: n, partes, origem }, "", falhou)}
        mudarPv={(v, falhou) => gravar({ pv: f.pv.map((p, k) => (k === n ? v : p)) }, falhou)}
        marcar={(condicao, nivel, rodadas = 0) => usar("monstro_condicao", { quem: n, condicao, nivel, rodadas })} />}
    </>
  );
}

function FichaDoJogador({ f }) {
  const ficha = useFicha(f);
  return ficha ? <Folha f={f} ficha={ficha} /> : <p className="dica" role="status">Abrindo a ficha…</p>;
}

function Jogador({ chave, nome, ver }) {
  const { estado, fazer } = useMesa(), j = estado.combate.jogadores.find((x) => x.chave === chave);
  const sofrer = (comando, campos, opcoes) => fazer(comando, { personagem: nome, ...campos }, { para: "", ...opcoes });
  return (
    <>
      {j.pv[0] === 0 && <Morte nome={nome} morte={j.morte} />}
      <Concentra nome={nome} concentra={j.concentra} /><EtiquetaDeConcentracao nome={nome} concentra={j.concentra} />
      {ver ? <FichaDoJogador f={estado.fichas.find((f) => f.chave === chave)} /> : <><Sofrer id={`j:${chave}`} pv={j.pv[0]} max={j.pv[1]} tipos={estado.danos} lista={estado.condicoes} condicoes={j.condicoes} prazos={j.prazos}
        ferir={(partes, _, falhou) => sofrer("jogador_dano", { partes }, { falhou })}
        mudarPv={(pv, falhou) => sofrer("jogador_editar", { pv }, { quieto: true, falhou })}
        marcar={(condicao, nivel, rodadas = 0) => sofrer("jogador_condicao", { condicao, nivel, rodadas })} />
      <p className="dica">Continua até você tirar. A ficha no Ice5e não muda.</p></>}
    </>
  );
}

/** O lado direito do palco: em quem se bate. */
export default function Alvo({ golpes, feito, dispensar }) {
  const { estado, alvo, ator, agirCom, fazer } = useMesa(), c = estado.combate;
  const p = participantes(estado).find((x) => x.quem === alvo);
  const [ver, setVer] = useRascunho(`luta|ver|${turnoDe(c)}|${alvo}`, false); // a ficha de quem apanha, sem tirar quem age do outro lado
  if (!p) return (
    <div className="convite">
      {golpes ? <Duelo golpes={golpes} feito={feito} fechar={dispensar} /> : <><h2>Em quem?</h2><p>Clique em alguém na faixa de cima. Aqui você vê se o golpe acertou, dá dano, cura e põe condições.</p></>}
    </div>
  );
  return (
    <>
      <div className="fundo" aria-hidden="true"><Retrato de={p} /></div>
      <div className="topo">
        <Retrato de={p} className="talha" />
        <div className="quem"><small>Alvo{p.monstro?.pv_maximo && ` · ${p.monstro.de}`}</small>
          {(!p.monstro || p.monstro.pv_maximo) && <button type="button" className="leve" aria-expanded={ver} onClick={() => setVer(!ver)}>{ver ? "Fechar ficha" : "Ver ficha"}</button>}<h2>{p.nome}</h2>
          {p.vidas.length === 1 && <Vida pv={p.vidas[0][0]} max={p.vidas[0][1]} />}</div>
        <Escudo ca={p.ca} />
      </div>
      <button type="button" className="so-celular" onClick={() => document.querySelector(".lado-ator").scrollIntoView()}>Voltar a quem age</button>
      {golpes && <Duelo golpes={golpes} feito={feito} fechar={dispensar} />}
      {p.monstro ? <Criatura key={p.nome} nome={p.nome} ver={ver} /> : <Jogador key={alvo} chave={alvo.slice(2)} nome={p.nome} ver={ver} />}
      <div className="botoes pe">
        {ator !== alvo && <button type="button" onClick={() => agirCom(alvo)}>Abrir ficha e agir</button>}
        {c.vez && c.vez !== alvo && p.total !== null && <Botao acao={async () => { if (await fazer("combate_vez", { para: alvo }, { quieto: true })) agirCom(alvo); }}>Dar a vez</Botao>}
        {p.monstro && <ComCerteza className="firme" pergunta="Tirar?" rotulo={`Tirar ${p.nome} do combate`} acao={() => fazer("monstro_remover", { qual: p.nome })}>Tirar do combate</ComCerteza>}
      </div>
    </>
  );
}
