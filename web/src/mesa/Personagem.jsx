import { useEffect, useState } from "react";
import Magias, { useEscolhas } from "./Magias.jsx";
import { participantes } from "./Faixa.jsx";
import Explicado from "./Descricao.jsx";
import Pesa from "./Pesa.jsx";
import { Abas, AtaqueDoTurno, Botao, Campos, ComCerteza, Grupo, pedir, sinal, Texto, turnoDe, useBusca, useMesa, useRascunho, VANTAGENS } from "./comum.jsx";

export const DE_FICHA = ["Conferência", "Ficha", "Itens", "Ajustes"]; // na área Fichas, longe da luta
const ABAS = ["Ataques", "Magias", "Testes", "Ficha", "Mais"], MAIS = ["Itens", "Conferência", "Ajustes"]; // na luta, o que quase não se usa fica atrás de Mais

const comSinal = (x) => x.trim() && (/^[+-]/.test(x.trim()) ? ` ${x.trim()}` : ` + ${x.trim()}`);

function Rolar({ ficha, aba }) {
  const { estado, fazer, alvo } = useMesa(), { vez } = estado.combate;
  const noTurno = (o_que) => `luta|${o_que}|${turnoDe(estado.combate)}|${ficha.chave}`; // tudo isto recomeça a cada turno
  const [vantagem, setVantagem] = useRascunho(noTurno("vantagem"), 0);
  const [extra, setExtra] = useRascunho(noTurno("extra"), "");
  const [qual, setQual] = useRascunho(noTurno("qual"), 0);
  const [mais, setMais] = useRascunho(noTurno("mais"), 0); // ataques além dos da ficha
  const [solto, setSolto] = useRascunho(noTurno("dano"), ""), [fixo, setFixo] = useRascunho(`luta|fixo|${ficha.chave}`, null); // com Manter, o que se soma no dano atravessa os turnos
  const dano = fixo ?? solto, setDano = fixo === null ? setSolto : setFixo;
  const manter = (sim) => { setSolto(sim ? "" : dano); setFixo(sim ? dano : null); };
  const [duas, setDuas] = useRascunho(noTurno("duas"), false);
  const [outra, setOutra] = useRascunho(noTurno("outra"), false);
  const [atributo, setAtributo] = useRascunho(noTurno("atributo"), "dexterity");
  const total = ficha.ataques + mais;
  // vantagem e extra valem para uma rolagem só: esquecer ligado estraga a próxima
  const rolar = async (comando, campos) => {
    const saiu = await fazer(comando, { vantagem, ...campos });
    if (saiu) { setVantagem(0); setExtra(""); }
    return saiu;
  };
  const doPersonagem = (comando, campos) => rolar(comando, { personagem: ficha.nome, extra, ...campos });
  const atacar = async (arma) => {
    const saiu = await rolar("ataque", { personagem: ficha.nome, arma, dano_extra: dano, acerto_extra: extra, duas_maos: duas, outra_mao: outra });
    const g = saiu?.golpes[0], ca = participantes(estado).find((p) => p.quem === alvo)?.ca;
    if (g && !g.falha && (g.critico || ca == null || g.total >= ca)) setSolto(""); // acertou: Ataque Furtivo e Destruição Divina não repetem sozinhos
    if (saiu) { setOutra(false); if (vez) setQual((q) => Math.min(q + 1, total)); }
  };
  const gastam = new Set(ficha.magias.lista.filter((m) => m.nivel && m.ataque === m.valor).map((m) => m.valor)); // estas pedem um espaço: só na aba Magias
  const armas = ficha.armas.filter((a) => !gastam.has(a.valor));
  const sigla = (a) => estado.atributos[a].slice(0, 3).toUpperCase();
  const pericias = Object.entries(estado.testes).filter(([k]) => k.startsWith("p:"));
  const somar = <div><label htmlFor="extra">Somar no d20</label><input id="extra" maxLength={200} placeholder="1d4 ou 2" value={extra} onChange={(e) => setExtra(e.target.value)} /></div>;
  return (
    <>
      <div className="opcoes">
        {aba === "Ataques" && <AtaqueDoTurno total={total} qual={qual} mudar={setQual} mais={() => setMais(mais + 1)} />}
        <div><label>Próxima rolagem</label><Grupo rotulo="Vantagem" opcoes={VANTAGENS} valor={vantagem} mudar={setVantagem} /></div>
        {aba !== "Ataques" && somar}
      </div>
      {aba === "Ataques" ? <>
      <Pesa ataca={estado.combate.jogadores.find((j) => j.chave === ficha.chave && j.dentro)?.pesa.ataca} />
      {armas.length ? <div className="golpes">{armas.map((a) => <Explicado key={a.valor} titulo={a.nome} texto={a.texto} acao={() => atacar(a.valor)}><b>{a.nome}</b><span className="conta"><span>{sinal(a.acerto)}{comSinal(extra)}</span>{(a.dano || dano.trim()) && <span>{a.dano}{comSinal(dano)}</span>}</span></Explicado>)}</div> : <p className="dica">Nenhuma arma na ficha.</p>}
      <div className="opcoes">
        {somar}
        <div><label htmlFor="dano-extra">Somar no dano</label><input id="dano-extra" maxLength={200} placeholder="1d6" value={dano} onChange={(e) => setDano(e.target.value)} /></div>
        <label className="marca" title="Para o que vale em todo ataque, como a Fúria. Sem marcar, o campo se esvazia depois de um acerto."><input type="checkbox" checked={fixo !== null} onChange={(e) => manter(e.target.checked)} />Manter no dano</label>
        <label className="marca"><input type="checkbox" checked={duas} onChange={(e) => setDuas(e.target.checked)} />Duas mãos</label>
        <label className="marca"><input type="checkbox" checked={outra} onChange={(e) => setOutra(e.target.checked)} />Segunda arma leve</label>
      </div>
      {gastam.size > 0 && <p className="dica">Ataques de magia que gastam espaço ficam na aba <b>Magias</b>.</p>}
      <div className="botoes"><Botao acao={() => doPersonagem("morte")}>Teste contra a morte</Botao></div>
      </> : <>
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
      </>}
    </>
  );
}

function Itens({ ficha }) {
  const [filtro, setFiltro] = useRascunho(`itens|${ficha.chave}`, "");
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

export function Enviar() {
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
  const [endereco, setEndereco] = useRascunho(`link|${f.chave}`, "");
  const [pessoa, setPessoa] = useState("");
  const [achadas] = useBusca(pessoa, (q) => pedir("sugestoes", { filtros: { tipo: "pessoa", q } }), 300);
  const guardarLink = async () => { if (endereco.trim() && await fazer("link", { personagem: f.nome, endereco })) setEndereco(""); };
  const [escrita, setEscrita] = useRascunho(`escrita|${f.chave}`, "");
  const guardarEscrita = async () => { if (escrita.trim() && await fazer("link_escrita", { personagem: f.nome, endereco: escrita })) setEscrita(""); };
  const mudou = f.espacos.filter(([, restam, , naFicha]) => restam !== naFicha);
  return (
    <>
      <div className="ajuste">
        <label>Buscar a versão nova no Ice5e</label>
        <p>{!f.link && "Falta o link de dados. "}A que tenho é de {f.exportada}.</p>
        {mudou.length > 0 && <p className="alerta">Antes, passe para o Ice5e os espaços de magia, senão o que foi gasto aqui se perde: {mudou.map(([n, restam, total]) => `${n}º nível, restam ${restam} de ${total}`).join("; ")}.</p>}
        <Botao className="cheio" disabled={!f.link} acao={() => fazer("atualizar", { personagem: f.nome })}>Atualizar ficha</Botao>
      </div>
      <div className="ajuste">
        <label htmlFor="endereco">{f.link ? "Trocar" : "Guardar"} o link de dados</label>
        <p>No Ice5e, quem é dono da ficha abre Compartilhar &gt; Ferramentas &gt; Link de dados.</p>
        <div className="junto">
          <input id="endereco" maxLength={300} autoComplete="off" placeholder="https://sheet.ice5e.com/….json" value={endereco} onChange={(e) => setEndereco(e.target.value)} />
          <Botao acao={guardarLink}>Guardar</Botao>
        </div>
      </div>
      <div className="ajuste">
        <label htmlFor="escrita">{f.escrita ? "Trocar" : "Guardar"} o link de escrita</label>
        <p>Com ele, os PV e as condições daqui chegam à ficha do Ice5e, e o jogador aceita ou ignora. Quem é dono da ficha abre Compartilhar &gt; Ferramentas &gt; Link de escrita.</p>
        <div className="junto">
          <input id="escrita" maxLength={300} autoComplete="off" placeholder="https://sheet.ice5e.com/….json" value={escrita} onChange={(e) => setEscrita(e.target.value)} />
          <Botao acao={guardarEscrita}>Guardar</Botao>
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

/** Só as correções, prontas para mandar a quem joga. Quem envia é o Mestre. */
function Copiar({ ficha }) {
  const [feito, setFeito] = useState("");
  const itens = ficha.analise.texto.split("\n").filter((l) => /^\d+\. /.test(l)).map((l) => l.replace(/^\d+\. /, "• "));
  if (!itens.length) return null;
  const copiar = async () => {
    try { await navigator.clipboard.writeText(`Oi! Dá uma olhada nisto na ficha de ${ficha.nome}, no Ice5e:\n${itens.join("\n")}\nSe algo estiver certo do jeito que está, me explica. Pode ser engano meu.`); setFeito("Copiado. É só colar na conversa."); }
    catch { setFeito("O navegador não deixou copiar. Selecione o texto acima."); }
  };
  return <div className="botoes"><Botao acao={copiar}>Copiar mensagem para quem joga</Botao><span role="status">{feito}</span></div>;
}

/** A ficha inteira, relida quando chega versão nova. Ao voltar para alguém já aberto, aparece na hora. */
export function useFicha(f) {
  const { erro } = useMesa(), [ficha, setFicha] = useRascunho(`ficha|${f.chave}`, null), versao = JSON.stringify(f);
  useEffect(() => {
    let vale = true;
    pedir("ficha", { filtros: { nome: f.chave } }).then((r) => vale && setFicha(r), (e) => vale && erro(e));
    return () => { vale = false; };
  }, [versao, erro]);
  return ficha;
}

/** A ficha como o jogador a vê no Ice5e, mas com os PV e os espaços que valem agora na Mesa. */
export function Folha({ f, ficha }) {
  const { estado: { combate: c } } = useMesa(), [pv, max] = c.jogadores.find((j) => j.chave === f.chave)?.pv ?? f.pv;
  const espacos = f.espacos.map(([n, restam, total]) => `${n}º: ${restam} de ${total}`).join(", ");
  const campos = ficha.ficha.campos.map(([nome, valor]) => [nome, valor.replace(/^PV \S+\/\d+/, `PV ${pv}/${max}`).replace(/^(Espaços de magia: ).*$/m, (_, t) => t + espacos)]);
  return <><div className="md campos"><Campos de={{ campos }} /></div><p className="dica">{ficha.ficha.rodape}. Os PV e os espaços de magia são os da Mesa, agora.</p></>;
}

export default function Personagem({ f, aba, setAba, abas = ABAS }) {
  const [escolhas, setEscolhas] = useEscolhas(f.chave, f.espacos), ficha = useFicha(f);
  const naLuta = abas === ABAS, atual = (naLuta ? [...ABAS, ...MAIS] : abas).includes(aba) ? aba : abas[0];
  return (
    <>
      <Abas nomes={abas} atual={naLuta && MAIS.includes(atual) ? "Mais" : atual} mudar={(a) => setAba(a === "Mais" ? MAIS[0] : a)} />
      {naLuta && MAIS.includes(atual) && <Abas nomes={MAIS} atual={atual} mudar={setAba} />}
      {!ficha ? <p className="dica" role="status">Abrindo a ficha…</p> : (
        <>
          {(atual === "Ataques" || atual === "Testes") && <Rolar ficha={ficha} aba={atual} />}
          {atual === "Magias" && <Magias ficha={ficha} espacos={f.espacos} {...{ escolhas, setEscolhas }} />}
          {atual === "Ficha" && <Folha f={f} ficha={ficha} />}
          {atual === "Conferência" && <><div className="md"><Texto>{ficha.analise.texto}</Texto></div><Copiar ficha={ficha} /></>}
          {atual === "Itens" && <Itens ficha={ficha} />}
          {atual === "Ajustes" && <Ajustes f={f} />}
        </>
      )}
    </>
  );
}
