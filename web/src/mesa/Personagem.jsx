import { useEffect, useState } from "react";
import Sofrer from "./Sofrer.jsx";
import { Botao, Campos, ComCerteza, Escudo, Grupo, pedir, sinal, Texto, useBusca, useMesa, VANTAGENS, Vida, marcasDe } from "./comum.jsx";

const ABAS = { rolar: "Rolar", ficha: "Ficha", conferencia: "Conferência", itens: "Itens", ajustes: "Ajustes" };

function Rolar({ ficha }) {
  const { estado, fazer } = useMesa();
  const [vantagem, setVantagem] = useState(0);
  const [extra, setExtra] = useState("");
  const [vezes, setVezes] = useState("1");
  const [dano, setDano] = useState("");
  const [duas, setDuas] = useState(false);
  const [outra, setOutra] = useState(false);
  const [atributo, setAtributo] = useState("dexterity");
  // vantagem e extra valem para uma rolagem só: esquecer ligado estraga a próxima
  const rolar = async (comando, campos) => {
    if (await fazer(comando, { vantagem, ...campos })) { setVantagem(0); setExtra(""); }
  };
  const doPersonagem = (comando, campos) => rolar(comando, { personagem: ficha.nome, extra, ...campos });
  const atacar = (arma) => rolar("ataque", {
    personagem: ficha.nome, arma, vezes: Math.min(5, Math.max(1, Math.trunc(Number(vezes)) || 1)), dano_extra: dano, acerto_extra: extra, duas_maos: duas, outra_mao: outra,
  });
  const luta = estado.combate.jogadores.find((j) => j.dentro && j.chave === ficha.chave && estado.combate.aberto);
  const sofrer = (comando, campos, opcoes) => fazer(comando, { personagem: ficha.nome, ...campos }, { para: "", ...opcoes });
  const sigla = (a) => estado.atributos[a].slice(0, 3).toUpperCase();
  const pericias = Object.entries(estado.testes).filter(([k]) => k.startsWith("p:"));
  return (
    <>
      <div className="opcoes">
        <div><label>Próxima rolagem</label><Grupo rotulo="Vantagem" opcoes={VANTAGENS} valor={vantagem} mudar={setVantagem} /></div>
        <div><label htmlFor="extra">Somar no d20</label><input id="extra" maxLength={200} placeholder="1d4 ou 2" value={extra} onChange={(e) => setExtra(e.target.value)} /></div>
      </div>
      <h3>Ataques</h3>
      {ficha.armas.length ? <div className="botoes armas">{ficha.armas.map((a) => <Botao key={a.valor} acao={() => atacar(a.valor)}><span>{a.nome}</span><i>{sinal(a.acerto)}{a.dano && ` · ${a.dano}`}</i></Botao>)}</div> : <p className="dica">Nenhuma arma na ficha.</p>}
      <details>
        <summary>Opções do ataque</summary>
        <div className="opcoes">
          <div><label htmlFor="vezes">Quantos ataques</label><input id="vezes" type="number" min={1} max={5} value={vezes} onChange={(e) => setVezes(e.target.value)} /></div>
          <div><label htmlFor="dano-extra">Somar no dano</label><input id="dano-extra" maxLength={200} placeholder="1d6" value={dano} onChange={(e) => setDano(e.target.value)} /></div>
          <label className="marca"><input type="checkbox" checked={duas} onChange={(e) => setDuas(e.target.checked)} />Duas mãos</label>
          <label className="marca"><input type="checkbox" checked={outra} onChange={(e) => setOutra(e.target.checked)} />Segunda arma leve</label>
        </div>
      </details>
      {luta && (
        <>
          <h3>Dano e condições</h3>
          <Sofrer pv={luta.pv[0]} max={luta.pv[1]} tipos={estado.danos} lista={estado.condicoes} condicoes={luta.condicoes}
            ferir={(partes, _, falhou) => sofrer("jogador_dano", { partes }, { falhou })}
            mudarPv={(pv) => sofrer("jogador_editar", { pv }, { quieto: true })}
            marcar={(condicao, nivel) => sofrer("jogador_condicao", { condicao, nivel })} />
          <p className="dica">Vale só neste combate. A ficha no Ice5e não muda.</p>
        </>
      )}
      <h3>Atributos e salvaguardas</h3>
      <div className="atributos">
        {Object.entries(estado.atributos).map(([k, nome]) => (
          <div className="atributo" key={k}>
            <Botao title={`Teste de ${nome}`} acao={() => doPersonagem("teste", { qual: `a:${k}` })}><span>{nome}</span><b>{sinal(ficha.bonus[`a:${k}`])}</b><small>{ficha.atributos[k].valor}</small></Botao>
            <Botao className={ficha.bonus[`s:${k}`] > ficha.atributos[k].mod ? "treinado" : ""} title={`Salvaguarda de ${nome}`} acao={() => doPersonagem("salvaguarda", { atributo: k })}><span>Salvar</span><i>{sinal(ficha.bonus[`s:${k}`])}</i></Botao>
          </div>
        ))}
      </div>
      <h3>Perícias</h3>
      <div className="pericias">
        {pericias.map(([k, nome]) => {
          const a = estado.pericias[k];
          return <Botao key={k} className={ficha.bonus[k] > ficha.bonus[`a:${a}`] ? "treinado" : ""} acao={() => doPersonagem("teste", { qual: k })}><span>{nome} <small>{sigla(a)}</small></span><i>{sinal(ficha.bonus[k])}</i></Botao>;
        })}
      </div>
      <p className="dica">O ponto cheio marca bônus acima do atributo puro, como o de quem tem proficiência.</p>
      <h3>Outros</h3>
      <div className="botoes">
        <Botao acao={() => rolar("iniciativa", { quem: ficha.nome })}>Iniciativa <i>{sinal(ficha.bonus.iniciativa)}</i></Botao>
        <Botao acao={() => doPersonagem("morte")}>Teste contra a morte</Botao>
      </div>
      {ficha.ferramentas.length > 0 && (
        <>
          <h3>Ferramentas</h3>
          <div className="opcoes">
            <div><label htmlFor="f-atributo">Atributo pedido</label>
              <select id="f-atributo" value={atributo} onChange={(e) => setAtributo(e.target.value)}>{Object.entries(estado.atributos).map(([k, nome]) => <option key={k} value={k}>{nome}</option>)}</select></div>
            <div className="botoes">{ficha.ferramentas.map((t) => <Botao key={t.valor} acao={() => doPersonagem("teste", { qual: "ferramenta", ferramenta: t.valor, atributo })}>{t.nome}</Botao>)}</div>
          </div>
        </>
      )}
    </>
  );
}

function Itens({ ficha }) {
  const [filtro, setFiltro] = useState("");
  const [achado] = useBusca(filtro, (q) => pedir("ficha", { filtros: { nome: ficha.chave, filtro: q } }));
  return (
    <>
      <label htmlFor="filtro">Itens</label>
      <div className="junto"><input id="filtro" maxLength={100} placeholder="Filtrar itens (mostra a descrição)" value={filtro} onChange={(e) => setFiltro(e.target.value)} /></div>
      <br />
      <div className="md"><Texto>{(achado ?? ficha).inventario.texto}</Texto></div>
    </>
  );
}

function Enviar() {
  const { fazer } = useMesa();
  const mandar = async (e) => {
    const campo = e.target, [arquivo] = campo.files;
    if (arquivo) { await fazer("enviar", { arquivo: await arquivo.text() }); campo.value = ""; }
  };
  return (
    <div className="ajuste">
      <label htmlFor="arquivo">Enviar o arquivo JSON do Ice5e</label>
      <p>Para quem não tem link. Serve também para um personagem novo: o nome vem do arquivo.</p>
      <input id="arquivo" type="file" accept=".json,application/json" onChange={mandar} />
    </div>
  );
}

function Ajustes({ f }) {
  const { fazer } = useMesa();
  const [endereco, setEndereco] = useState("");
  const [pessoa, setPessoa] = useState("");
  const [achadas] = useBusca(pessoa, (q) => pedir("sugestoes", { filtros: { tipo: "pessoa", q } }), 300);
  const guardarLink = async () => { if (endereco.trim() && await fazer("link", { personagem: f.nome, endereco })) setEndereco(""); };
  return (
    <>
      <div className="ajuste">
        <label>Buscar a versão nova no Ice5e</label>
        <p>{!f.link && "Falta o link de dados. "}A que tenho é de {f.exportada}.</p>
        <Botao className="principal" disabled={!f.link} acao={() => fazer("atualizar", { personagem: f.nome })}>Atualizar ficha</Botao>
      </div>
      <div className="ajuste">
        <label htmlFor="endereco">{f.link ? "Trocar" : "Guardar"} o link de dados</label>
        <p>No Ice5e, quem é dono da ficha abre Compartilhar &gt; Avançado &gt; Link de dados.</p>
        <div className="junto">
          <input id="endereco" maxLength={300} autoComplete="off" placeholder="https://sheet.ice5e.com/….json" value={endereco} onChange={(e) => setEndereco(e.target.value)} />
          <Botao acao={guardarLink}>Guardar</Botao>
        </div>
      </div>
      <div className="ajuste">
        <label htmlFor="pessoa">Quem joga</label>
        <p>{f.jogador ? `Hoje é ${f.jogador}. Se trocar, essa pessoa fica sem ficha.` : "Ninguém ainda."}</p>
        <input id="pessoa" maxLength={100} autoComplete="off" placeholder="Comece a digitar o nome no servidor" value={pessoa} onChange={(e) => setPessoa(e.target.value)} />
        <div className="botoes">
          {achadas?.map((p) => (
            <ComCerteza key={p.valor} pergunta={`${p.nome} joga com ${f.nome}?`} acao={async () => { if (await fazer("vincular", { personagem: f.nome, jogador: p.valor })) setPessoa(""); }}>{p.nome}</ComCerteza>
          ))}
          {achadas?.length === 0 && <p>Ninguém com esse nome.</p>}
        </div>
      </div>
      <Enviar />
    </>
  );
}

export default function Personagem({ f }) {
  const { estado, erro } = useMesa();
  const [aba, setAba] = useState("rolar");
  const [ficha, setFicha] = useState(null);
  const versao = JSON.stringify(f);
  useEffect(() => {
    if (!f) return;
    let vale = true;
    pedir("ficha", { filtros: { nome: f.chave } }).then((r) => vale && setFicha(r), (e) => vale && erro(e));
    return () => { vale = false; };
  }, [versao, erro]);
  if (!f) return <><p className="vazio">Nenhuma ficha guardada.</p><Enviar /></>;
  const pronta = ficha?.chave === f.chave;
  const luta = estado.combate.aberto && estado.combate.jogadores.find((j) => j.dentro && j.chave === f.chave), pv = luta ? luta.pv : f.pv;
  return (
    <>
      <div className="topo">
        <Escudo ca={f.ca} />
        <div>
          <strong>{f.nome}</strong>
          <p>{f.resumo} · {f.jogador ? `joga: ${f.jogador}` : "sem jogador"}</p>
        </div>
        <div className="saude" title={luta ? `PV neste combate. Na ficha: ${f.pv[0]}/${f.pv[1]}` : `PV da ficha de ${f.exportada}`}><span>Pontos de vida</span><Vida pv={pv[0]} max={pv[1]} />{marcasDe(f, luta, estado).map((c) => <span className="cond" key={c}>{c}</span>)}</div>
      </div>
      <nav className="abas" aria-label="Partes da ficha">
        {Object.entries(ABAS).map(([k, nome]) => <button key={k} type="button" aria-current={k === aba} onClick={() => setAba(k)}>{nome}</button>)}
      </nav>
      {!pronta ? <p className="dica" role="status">Abrindo a ficha…</p> : (
        <div key={f.chave + aba}>
          {aba === "rolar" && <Rolar ficha={ficha} />}
          {aba === "ficha" && <><div className="md quadro"><Campos de={ficha.ficha} /></div><p className="dica">{ficha.ficha.rodape}</p></>}
          {aba === "conferencia" && <div className="md"><Texto>{ficha.analise.texto}</Texto></div>}
          {aba === "itens" && <Itens ficha={ficha} />}
          {aba === "ajustes" && <Ajustes f={f} />}
        </div>
      )}
    </>
  );
}
