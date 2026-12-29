"use strict";
{
// Todo texto vindo do bot entra como texto, nunca como HTML.
const $ = id => document.getElementById(id);
const h = (tag, props = {}, ...filhos) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) k in e && !k.startsWith("aria") ? e[k] = v : e.setAttribute(k, v);
  e.append(...filhos.flat().filter(f => f !== null && f !== undefined && f !== false));
  return e;
};
const guardar = (k, v) => { try { localStorage.setItem(k, v); } catch { /* sem memória, a tela funciona igual */ } };
const lembrar = k => { try { return localStorage.getItem(k) || ""; } catch { return ""; } };
const sinal = n => (n < 0 ? "−" : "+") + Math.abs(n);

let estado = null, bruto = "", ficha = null, escolhido = lembrar("personagem"), aba = "rolar", vantagem = 0, onde = "regra", monstro = null; // monstro: { nome, preencher } da ficha aberta no meio

// --- conversa com o bot -------------------------------------------------------
async function pedir(caminho, corpo) {
  let r;
  try {
    r = await fetch(caminho, corpo && { method: "POST", headers: { "X-Painel": "1", "Content-Type": "application/json" }, body: JSON.stringify(corpo) });
  } catch {
    throw new Error("O bot está desligado. Ligue com F5 no VS Code; esta página volta sozinha.");
  }
  const d = await r.json().catch(() => ({ erro: "O bot respondeu algo que não entendi." }));
  if (!r.ok) throw new Error(d.erro);
  return d;
}

/** Faz um comando do Discord. Devolve null se deu erro, que já fica na tela. */
async function fazer(comando, campos = {}, { botao, canal = $("canal").value, quieto = false, depois } = {}) {
  if (botao) { if (botao.disabled) return null; botao.disabled = true; }
  try {
    const r = await pedir("/api/comando", { comando, campos, canal });
    if (!quieto) mostrar(r, comando, campos);
    depois?.(); // antes de reler o estado
    if (r.aviso) erro(r.aviso);
    return r;
  } catch (e) { erro(e.message); return null; }
  finally { if (botao) botao.disabled = false; await atualizar(); }
}

async function atualizar() {
  try {
    const r = await pedir("/api/estado"), novo = JSON.stringify(r);
    $("situacao").textContent = r.ligado ? "Bot ligado no Discord" : "Bot sem conexão com o Discord";
    $("situacao").className = r.ligado ? "ligado" : "";
    if (novo === bruto) return;
    const antes = estado?.fichas.find(f => f.chave === escolhido);
    estado = r; bruto = novo;
    desenharCanais(); desenharCombate(); desenharFichas();
    const agora = estado.fichas.find(f => f.chave === escolhido);
    if (JSON.stringify(antes) !== JSON.stringify(agora)) await abrirFicha(escolhido, true);
    if (monstro) await reverMonstro();
  } catch (e) {
    $("situacao").textContent = e.message; $("situacao").className = "";
  }
}

// --- texto do Discord ----------------------------------------------------------
function trecho(t) {
  const saida = [], regra = /\*\*(.+?)\*\*|__(.+?)__|`([^`]+)`|\[([^\]]+)\]\(<?(https:\/\/[^)>\s]+)>?\)|\*([^*\s][^*]*)\*/g;
  let fim = 0, m;
  while ((m = regra.exec(t))) {
    saida.push(t.slice(fim, m.index));
    if (m[1]) saida.push(h("b", {}, trecho(m[1])));
    else if (m[2]) saida.push(h("strong", { className: "sub" }, trecho(m[2])));
    else if (m[3]) saida.push(h("code", {}, m[3]));
    else if (m[4]) saida.push(h("a", { href: m[5], target: "_blank", rel: "noopener noreferrer" }, m[4]));
    else saida.push(h("em", {}, m[6]));
    fim = regra.lastIndex;
  }
  return [...saida, t.slice(fim)];
}
function texto(t) {
  return t.split("\n").filter(l => l.trim()).map(l => {
    if (l.startsWith("-# ")) return h("p", { className: "miudo" }, trecho(l.slice(3)));
    if (/^# /.test(l)) return h("p", { className: "grande" }, trecho(l.slice(2)));
    if (/^#+ /.test(l)) return h("p", {}, h("b", {}, trecho(l.replace(/^#+ /, ""))));
    if (l.startsWith("> ")) return h("blockquote", {}, trecho(l.slice(2)));
    if (/^[-•] /.test(l)) return h("p", { className: "item" }, trecho(l.slice(2)));
    return h("p", {}, trecho(l));
  });
}
const camposDe = q => q.campos.map(([n, v]) => h("div", { className: "campo" }, h("h4", {}, n), texto(v)));

// --- resultados -------------------------------------------------------------------
function por(cartao, resumo) {
  $("resultados").querySelector(".vazio")?.remove();
  $("resultados").prepend(cartao);
  while ($("resultados").children.length > 40) $("resultados").lastChild.remove();
  verHistorico(false);
  $("lado").scrollTop = 0;
  const a = $("aviso");
  a.textContent = resumo; a.hidden = false;
  clearTimeout(por.relogio); por.relogio = setTimeout(() => { a.hidden = true; }, 7000);
}
function erro(t) { por(h("article", { className: "erro", role: "alert" }, texto(t)), t.replace(/[*`]/g, "")); }

const SEM_DESTINO = new Set(["atualizar", "link", "enviar", "vincular"]);
function mostrar(r, comando, campos) {
  if (!r.mensagens.length) return;
  const pe = h("div", { className: "onde" });
  if (r.enviado) pe.append(h("span", { className: "foi" }, "A mesa viu no Discord"));
  else if (!SEM_DESTINO.has(comando)) pe.append(h("span", {}, "Só você viu"));
  if (comando === "regra" && !r.enviado) pe.append(h("button", { type: "button", onclick: e => {
    if (!$("canal").value) return erro("Escolha primeiro um canal em **Rolagens vão para**, no topo.");
    fazer("regra", { ...campos, publico: true }, { botao: e.currentTarget });
  } }, "Mostrar para a mesa"));
  if (comando === "monstro") {
    const nome = r.mensagens[0].titulo.replace(/^\S+ /, "").replace(/ \([^(]*\)$/, "");
    if (!nome.includes(",")) pe.append(h("button", { type: "button", onclick: e => fazer("monstro_adicionar", { quais: nome }, { botao: e.currentTarget }) }, "Pôr no combate"));
  }
  const corpo = r.mensagens.map(m => [m.titulo && h("h3", {}, m.titulo), texto(m.texto), camposDe(m), m.rodape && h("p", { className: "miudo" }, m.rodape)]);
  const primeira = r.mensagens[0], total = /^# (\S+)/m.exec(primeira.texto);
  por(h("article", { className: "md" }, corpo.flat(2), pe), [primeira.titulo, total && total[1]].filter(Boolean).join(": ") || primeira.texto.replace(/[*`]/g, "").slice(0, 160));
}

/** Botão que pede um segundo clique antes de fazer algo que não se desfaz sozinho. */
function comCerteza(rotulo, pergunta, acao) {
  const b = h("button", { type: "button" }, rotulo);
  let relogio;
  const soltar = () => { b.textContent = rotulo; b.classList.remove("armado"); };
  b.onclick = () => {
    clearTimeout(relogio);
    if (b.classList.contains("armado")) { soltar(); acao(b); return; }
    b.textContent = pergunta; b.classList.add("armado"); relogio = setTimeout(soltar, 4000);
  };
  return b;
}

// --- topo -----------------------------------------------------------------------------
function desenharCanais() {
  const s = $("canal"), quero = s.dataset.pronto ? s.value : lembrar("canal");
  s.replaceChildren(h("option", { value: "" }, "Só aqui (ninguém mais vê)"), ...estado.canais.map(c => h("option", { value: c.id }, `#${c.nome}, para a mesa ver`)));
  s.value = estado.canais.some(c => c.id === quero) ? quero : "";
  if (estado.canais.length) s.dataset.pronto = "1";
  s.classList.toggle("publico", !!s.value);
}
$("canal").onchange = e => { guardar("canal", e.target.value); e.target.classList.toggle("publico", !!e.target.value); };

// --- combate ----------------------------------------------------------------------------
function linhaDoMonstro(m) {
  return [m.nome.toLowerCase().includes(m.de.toLowerCase()) ? "" : m.de, `inic. ${sinal(m.bonus)}`, m.ca !== null && `CA ${m.ca}`, m.pv_maximo && `PV ${m.pv.join(", ")} de ${m.pv_maximo}`, ...m.marcas.map((c, n) => c && (m.marcas.length > 1 ? `${n + 1}º ${c}` : c))].filter(Boolean).join(" · ");
}
/** PV e condições de quem joga, só deste combate. */
function vidaDoJogador(j) {
  const mudar = (comando, campos, e) => fazer(comando, { personagem: j.nome, ...campos }, { botao: e.currentTarget });
  const quanto = h("input", { maxLength: 60, placeholder: "8 ou 2d6+3", "aria-label": `Dano ou cura em ${j.nome}` });
  const tem = estado.condicoes.filter(k => k.chave in j.condicoes);
  const condicao = h("select", { "aria-label": `Condição de ${j.nome}` }, h("option", { value: "" }, "Condição…"), estado.condicoes.map(k => h("option", { value: k.chave }, k.nome)));
  return h("details", {}, h("summary", {}, [`PV ${j.pv[0]} de ${j.pv[1]}`, ...tem.map(k => k.nome)].join(" · ")), h("div", { className: "vida" }, quanto,
    h("button", { type: "button", onclick: e => mudar("jogador_dano", { partes: [{ quanto: quanto.value.trim() || "0", tipo: "" }] }, e) }, "Dano"),
    h("button", { type: "button", onclick: e => mudar("jogador_editar", { pv: Math.min(j.pv[1], j.pv[0] + Math.max(0, Math.trunc(Number(quanto.value)) || 0)) }, e) }, "Cura"),
    condicao, h("button", { type: "button", onclick: e => condicao.value && mudar("jogador_condicao", { condicao: condicao.value, nivel: 1 }, e) }, "Pôr"),
    tem.map(k => h("button", { type: "button", onclick: e => mudar("jogador_condicao", { condicao: k.chave, nivel: 0 }, e) }, `Tirar ${k.nome}`))));
}
function desenharCombate() {
  const c = estado.combate, corpo = $("c-corpo");
  if (!c.aberto) {
    corpo.replaceChildren(h("p", { className: "dica" }, "Nenhum combate montado."), h("div", { className: "botoes" },
      h("button", { type: "button", className: "principal", onclick: e => fazer("combate_montar", {}, { botao: e.currentTarget }) }, "Montar combate"),
      h("button", { type: "button", onclick: e => fazer("iniciativa", { quem: "todos", vantagem: 0 }, { botao: e.currentTarget }) }, "Só rolar a de todos")));
    return;
  }
  const dentro = c.jogadores.filter(j => j.dentro);
  const todos = [...dentro.map(j => ({ nome: j.nome, total: j.total, chave: j.chave, jogador: j })), ...c.monstros.map(m => ({ nome: m.nome, total: m.total, monstro: m }))];
  const lugar = t => c.ordem.indexOf(t.monstro ? "m:" + t.nome : "j:" + t.chave);
  if (c.rolado) todos.sort((a, b) => (lugar(a) + 1 || 999) - (lugar(b) + 1 || 999));
  const falta = todos.some(t => t.total === null);
  const lista = h(c.rolado ? "ol" : "ul", {}, todos.filter(t => c.rolado || t.monstro).map(t => h("li", {}, // antes de rolar, os jogadores já estão na lista de marcar
    t.total !== null && h("b", {}, String(t.total)),
    h("span", {}, t.monstro ? h("button", { type: "button", className: "abre", onclick: () => abrirMonstro(t.nome) }, t.nome) : t.nome, t.monstro && h("small", {}, linhaDoMonstro(t.monstro)), t.jogador && vidaDoJogador(t.jogador), t.total === null && c.rolado && h("small", {}, "falta rolar"), c.vez === (t.monstro ? "m:" + t.nome : "j:" + t.chave) && h("small", {}, `▶ joga agora, rodada ${c.rodada}`)),
    c.ordem.length > 1 && t.total !== null && todos.filter(o => o.total === t.total).length > 1 && h("button", { type: "button", className: "leve", title: "Joga antes no empate", onclick: e => fazer("combate_empate", { quem: t.monstro ? "m:" + t.nome : "j:" + t.chave }, { botao: e.currentTarget }) }, "▲"),
    t.monstro && h("button", { type: "button", className: "leve", "aria-label": `Tirar ${t.nome}`, onclick: e => fazer("monstro_remover", { qual: t.nome }, { botao: e.currentTarget }) }, "Tirar"))));
  const trocar = (chave, entra) => fazer("combate_jogadores", { quais: c.jogadores.filter(j => j.chave === chave ? entra : j.dentro).map(j => j.chave) });
  const quem = h("details", { open: !c.rolado || (corpo.querySelector("details")?.open && corpo.dataset.rolado === "1") }, h("summary", {}, `Jogadores no combate: ${dentro.length} de ${c.jogadores.length}`), h("ul", {}, c.jogadores.map(j =>
    h("li", {}, h("label", {}, h("input", { type: "checkbox", checked: j.dentro, onchange: e => { e.target.disabled = true; trocar(j.chave, e.target.checked); } }), j.nome)))));
  corpo.replaceChildren(todos.length ? lista : h("p", { className: "dica" }, "Marque quem entra ou adicione monstros."), h("div", { className: "botoes" },
    h("button", { type: "button", className: falta || !c.rolado ? "principal" : "", disabled: !todos.length, onclick: e => fazer("combate_rolar", {}, { botao: e.currentTarget }) },
      !c.rolado ? "Rolar iniciativa" : falta ? "Rolar quem falta" : "Mostrar a ordem"),
    c.rolado && h("button", { type: "button", onclick: e => fazer("combate_vez", { passo: -1 }, { botao: e.currentTarget }) }, "Turno anterior"),
    c.rolado && h("button", { type: "button", onclick: e => fazer("combate_vez", { passo: 1 }, { botao: e.currentTarget }) }, "Próximo turno"),
    c.desfazer && h("button", { type: "button", title: `Desfazer: ${c.desfazer}`, onclick: e => fazer("combate_desfazer", {}, { botao: e.currentTarget }) }, "Desfazer"),
    comCerteza("Encerrar", "Encerrar mesmo?", b => fazer("combate_encerrar", {}, { botao: b }))), quem);
  corpo.dataset.rolado = c.rolado ? "1" : "";
}
$("f-monstros").onsubmit = async e => {
  e.preventDefault();
  const campo = $("monstros");
  if (campo.value.trim() && await fazer("monstro_adicionar", { quais: campo.value }, { botao: e.submitter })) campo.value = "";
};

// --- personagem ----------------------------------------------------------------------------
const ABAS = { rolar: "Rolar", ficha: "Ficha", conferencia: "Conferência", itens: "Itens", ajustes: "Ajustes" };
function desenharFichas() {
  if (!estado.fichas.some(f => f.chave === escolhido)) escolhido = estado.fichas[0]?.chave || "";
  $("fichas").replaceChildren(...estado.fichas.map(f => h("button", { type: "button", "aria-pressed": String(!monstro && f.chave === escolhido), onclick: () => abrirFicha(f.chave) }, f.nome)));
  const h2 = $("h-ficha"), v = h2.value;
  h2.replaceChildren(h("option", { value: "" }, "Todos"), ...estado.fichas.map(f => h("option", { value: f.chave }, f.nome)));
  h2.value = v;
}
async function abrirFicha(chave, manter = false) {
  if (!manter) monstro = null;
  if (!chave) { $("p-corpo").replaceChildren(h("p", { className: "vazio" }, "Nenhuma ficha guardada. Envie o arquivo JSON do Ice5e:"), envio()); return; }
  try {
    const nova = await pedir(`/api/ficha?nome=${encodeURIComponent(chave)}`);
    ficha = nova; escolhido = chave; guardar("personagem", chave);
    desenharFichas(); desenharPersonagem(manter);
  } catch (e) { erro(e.message); }
}
function desenharPersonagem(manter) {
  if (monstro) return; // a ficha do monstro está aberta por cima
  const f = estado.fichas.find(x => x.chave === ficha.chave);
  if (!f) return;
  $("p-topo").replaceChildren(h("strong", {}, f.nome), h("span", { className: "nums" }, `PV ${f.pv[0]}/${f.pv[1]} · CA ${f.ca}`),
    ...(f.condicoes.length ? [h("span", { className: "cond" }, f.condicoes.join(", "))] : []), h("span", {}, f.resumo),
    h("span", {}, f.jogador ? `Joga: ${f.jogador}` : "Sem jogador"));
  $("abas").replaceChildren(...Object.entries(ABAS).map(([k, n]) => h("button", { type: "button", "aria-current": String(k === aba), onclick: () => { aba = k; desenharPersonagem(); } }, n)));
  // a ficha mudou por fora: não apaga o que está sendo digitado
  if (manter && $("p-corpo").contains(document.activeElement) && document.activeElement.matches("input")) return;
  $("p-corpo").replaceChildren(...{ rolar: abaRolar, ficha: () => [h("div", { className: "md quadro" }, camposDe(ficha.ficha)), h("p", { className: "dica" }, ficha.ficha.rodape)],
    conferencia: () => [h("div", { className: "md" }, texto(ficha.analise.texto))], itens: abaItens, ajustes: () => abaAjustes(f) }[aba]());
}

// --- ficha do monstro que está no combate --------------------------------------------------
async function abrirMonstro(nome) {
  let f;
  try { f = await pedir(`/api/monstro?nome=${encodeURIComponent(nome)}`); } catch (e) { return erro(e.message); }
  const campos = {}, salvo = h("span", { role: "status", className: "foi" });
  let relogio, editando = false;
  const gravar = async mudancas => {
    const r = await fazer("monstro_editar", { qual: f.nome, ...mudancas }, { quieto: true, canal: "", depois: () => { if (mudancas.nome) meu.nome = f.nome = mudancas.nome.trim(); } });
    if (monstro !== meu) return r; // abriu outra ficha enquanto gravava
    await reverMonstro(!r); // se foi recusado, volta o valor que está gravado
    if (r) { salvo.textContent = "Gravado"; clearTimeout(relogio); relogio = setTimeout(() => { salvo.textContent = ""; }, 2500); }
    return r;
  };
  const inteiro = i => i.value.trim() === "" ? null : Number(i.value);
  const campo = (chave, nome, props, ler) => {
    const i = campos[chave] = h("input", { id: `m-${chave}`, onchange: () => gravar({ [chave]: ler(i) }), ...props });
    return h("div", {}, h("label", { htmlFor: i.id }, nome), i);
  };
  // rolagens e contas: aparecem nos resultados, à direita
  const usar = (comando, campos, botao, canal = "") => fazer(comando, { qual: f.nome, ...campos }, { botao, canal });
  // cada um do grupo: condições marcadas e o que elas fazem
  const nomeDe = k => f.lista_condicoes.find(c => c.chave === k);
  const mudarCondicao = (quem, condicao, nivel) => usar("monstro_condicao", { quem, condicao, nivel }).then(() => reverMonstro());
  const marcas = f.pv.map((_, n) => {
    const escolher = h("select", { id: `m-cond-${n}`, "aria-label": `Pôr condição no ${n + 1}º`, onchange: () => { const c = escolher.value; escolher.value = ""; if (c) mudarCondicao(n, c, 1); } });
    return { escolher, lista: h("div", { className: "marcas" }) };
  });
  const desenharMarcas = () => marcas.forEach(({ escolher, lista }, n) => {
    const tem = f.condicoes[n];
    if (document.activeElement !== escolher) escolher.replaceChildren(h("option", { value: "" }, "+ Condição"), ...f.lista_condicoes.filter(c => !(c.chave in tem)).map(c => h("option", { value: c.chave }, c.nome + (c.imune ? " (imune)" : ""))));
    lista.replaceChildren(...Object.entries(tem).map(([k, nivel]) => h("p", {}, h("b", {}, nomeDe(k).nome + (k === "exhaustion" ? ` ${nivel}` : "")), " ", nomeDe(k).efeito, " ",
      k === "exhaustion" && nivel < 6 && h("button", { type: "button", onclick: () => mudarCondicao(n, k, nivel + 1) }, "Subir nível"), k === "exhaustion" && nivel > 1 && h("button", { type: "button", onclick: () => mudarCondicao(n, k, nivel - 1) }, "Baixar nível"),
      h("button", { type: "button", onclick: () => mudarCondicao(n, k, 0) }, "Tirar"))));
  });
  const vivos = f.pv.map((_, n) => {
    const atual = h("input", { id: `m-pv-${n}`, type: "number", min: 0, "aria-label": `PV atual do ${n + 1}º` }), quanto = h("input", { id: `m-dano-${n}`, maxLength: 60, placeholder: "8 ou 2d6+3", "aria-label": `Dano ou cura no ${n + 1}º` });
    const mandar = v => gravar({ pv: f.pv.map((p, k) => k === n ? v : p) });
    atual.onchange = () => mandar(inteiro(atual));
    const tipos = (id, rotulo) => h("select", { id, "aria-label": rotulo }, h("option", { value: "" }, "sem tipo"), f.tipos.map(t => h("option", { value: t }, t)));
    const tipo = tipos(`m-tipo-${n}`, "Tipo de dano"), origem = h("select", { id: `m-origem-${n}`, "aria-label": "De onde veio o dano" }, Object.entries(f.origens).map(([k, nome]) => h("option", { value: k }, nome)));
    const quanto2 = h("input", { id: `m-dano2-${n}`, maxLength: 60, placeholder: "mais 1d6", "aria-label": "Segundo dano" }), tipo2 = tipos(`m-tipo2-${n}`, "Tipo do segundo dano"), segundo = h("div", { className: "vida", hidden: true }, quanto2, tipo2);
    const ferir = async e => {
      const partes = [[quanto, tipo], [quanto2, tipo2]].filter(([q]) => q.value.trim()).map(([q, t]) => ({ quanto: q.value.trim(), tipo: t.value }));
      if (partes.length && await usar("monstro_dano", { quem: n, partes, origem: origem.value }, e)) quanto.value = quanto2.value = "";
    };
    const curar = () => { const q = Math.trunc(Number(quanto.value)); if (q > 0) { quanto.value = ""; mandar(Math.min(f.pv_maximo, f.pv[n] + q)); } else erro("Para curar, escreva só o número de PV."); };
    quanto.onkeydown = quanto2.onkeydown = e => { if (e.key === "Enter") ferir(); };
    const mais = h("button", { type: "button", className: "leve", title: "Um golpe com dois tipos de dano", onclick: () => { segundo.hidden = !segundo.hidden; if (segundo.hidden) quanto2.value = ""; } }, "+ outro tipo");
    const botoes = [h("button", { type: "button", onclick: e => ferir(e.currentTarget) }, "Dano"), h("button", { type: "button", onclick: curar }, "Cura")], de = h("span", {}), { escolher, lista } = marcas[n];
    return { atual, quanto, botoes, de, linha: h("div", { className: "alvo" }, h("div", { className: "vida" }, f.pv.length > 1 && h("b", {}, `${n + 1}º`), atual, de, quanto, tipo, origem, botoes, mais, escolher), segundo, lista) };
  });
  const ficha = h("div", {}), notas = campos.notas = h("textarea", { id: "m-notas", rows: 3, maxLength: 2000, onchange: () => gravar({ notas: notas.value }) });
  const verTexto = () => {
    editando = false;
    ficha.replaceChildren(h("div", { className: "botoes" }, h("button", { type: "button", onclick: editarTexto }, f.texto ? "Editar o texto" : "Escrever a ficha"),
      f.texto_mudado && comCerteza("Voltar ao original", "Perder o que você escreveu?", () => gravar({ texto: null }))), h("div", { className: "md folha" }, texto(f.texto)));
  };
  const editarTexto = () => {
    editando = true;
    const t = h("textarea", { id: "m-texto", rows: 22, maxLength: 20000, value: f.texto });
    ficha.replaceChildren(h("label", { htmlFor: "m-texto" }, "Texto da ficha"), h("p", { className: "dica" }, "Use **negrito** e comece a linha com - para fazer lista."), t, h("div", { className: "botoes" },
      h("button", { type: "button", className: "principal", onclick: async () => { if (await gravar({ texto: t.value })) verTexto(); } }, "Gravar texto"), h("button", { type: "button", onclick: verTexto }, "Cancelar")));
    t.focus();
  };
  const defesas = h("div", { className: "md" }), desenharDefesas = () => defesas.replaceChildren(...Object.entries(f.defesas).map(([t, v]) => h("p", {}, h("b", {}, `${t}: `), v)));
  // ataques lidos do texto da ficha
  let quem = 0, modo = 0;
  const ataques = h("div", {});
  const desenharAtaques = () => {
    const alguem = f.pv.findIndex(p => p !== 0);
    if (f.pv[quem] === 0 && alguem >= 0) quem = alguem; // o que atacava caiu: passa para o próximo
    const grupo = (rotulo, itens, atual, trocar) => h("div", { className: "grupo", role: "group", "aria-label": rotulo }, itens.map(([v, n, fora]) => h("button", { type: "button", disabled: !!fora, "aria-pressed": String(v === atual), onclick: () => { trocar(v); desenharAtaques(); } }, n)));
    const golpe = (g, i, opcao, nome) => h("button", { type: "button", onclick: async e => {
      if (await usar("monstro_atacar", { golpe: i, quem, vantagem: modo, opcao }, e.currentTarget, $("canal").value)) { modo = 0; desenharAtaques(); }
    } }, h("span", {}, nome), h("i", {}, `${sinal(g.acerto)}${(opcao ? g.outros[opcao - 1].danos : g.danos).map(([d, t]) => ` · ${d} ${t}`).join("")}`));
    ataques.replaceChildren(...(f.golpes.length ? [h("div", { className: "opcoes" }, f.pv.length > 1 && h("div", {}, h("label", {}, "Quem ataca"), grupo("Quem ataca", f.pv.map((p, n) => [n, `${n + 1}º`, p === 0]), quem, v => { quem = v; })),
        h("div", {}, h("label", {}, "Próximo ataque"), grupo("Vantagem", [[0, "Normal"], [1, "Vantagem"], [-1, "Desvantagem"]], modo, v => { modo = v; }))),
      h("div", { className: "botoes golpes" }, f.golpes.flatMap((g, i) => [golpe(g, i, 0, g.nome), ...g.outros.map((o, k) => golpe(g, i, k + 1, `${g.nome} (${o.quando || "outro dano"})`))]))]
      : [h("p", { className: "dica" }, "Não achei ataque no texto. Escreva assim, na ficha: **Clava:** +4 para acertar. Acerto: 1d6+2 de concussão.")]));
  };
  const topo = h("strong", {}), livro = h("span", {});
  const preencher = (novo, tudo) => {
    const mudou = novo.texto !== f.texto || novo.texto_mudado !== f.texto_mudado;
    f = novo;
    const por = (i, v) => { if (tudo || document.activeElement !== i) i.value = v ?? ""; }; // não troca o que está sendo digitado
    for (const [k, i] of Object.entries(campos)) por(i, f[k]);
    vivos.forEach((v, n) => {
      por(v.atual, f.pv[n]); v.de.textContent = f.pv_maximo ? `de ${f.pv_maximo}` : "preencha o PV máximo";
      v.linha.classList.toggle("caiu", f.pv[n] === 0);
      for (const c of [v.atual, v.quanto, ...v.botoes]) c.disabled = !f.pv_maximo;
    });
    topo.textContent = f.nome; livro.textContent = f.de;
    desenharMarcas(); desenharDefesas(); desenharAtaques();
    if (mudou && !editando) verTexto();
  };
  const meu = monstro = { nome: f.nome, preencher };
  desenharFichas();
  $("p-topo").replaceChildren(topo, livro, salvo);
  $("abas").replaceChildren(h("button", { type: "button", onclick: () => abrirFicha(escolhido) }, "← Voltar aos personagens"));
  const numero = { type: "number" };
  $("p-corpo").replaceChildren(h("div", { className: "opcoes" }, campo("nome", "Nome que a mesa vê", { maxLength: 60, className: "largo" }, i => i.value), campo("ca", "CA", numero, inteiro), campo("pv_maximo", "PV máximo", numero, inteiro),
      campo("bonus", "Bônus de iniciativa", numero, inteiro), campo("total", "Iniciativa rolada", { ...numero, placeholder: "ainda não" }, inteiro),
      h("button", { type: "button", onclick: e => usar("monstro_iniciativa", {}, e.currentTarget, $("canal").value) }, "Rolar iniciativa")),
    h("h3", {}, "Ataques"), ataques, h("h3", {}, "Vida, dano e condições"), defesas, ...vivos.map(v => v.linha), h("h3", {}, h("label", { htmlFor: "m-notas" }, "Anotações (só você vê)")), notas,
    h("h3", {}, "Ficha"), ficha, h("p", { className: "dica" }, "Cada campo é gravado quando você sai dele. As mudanças valem só neste combate: o monstro original não muda."));
  verTexto(); preencher(f, true);
  $("personagem").scrollTop = 0;
}
async function reverMonstro(tudo = false) {
  const aberto = monstro;
  if (!estado.combate.monstros.some(m => m.nome === aberto.nome)) { if (!tudo) await abrirFicha(escolhido); return; } // saiu do combate
  try { const f = await pedir(`/api/monstro?nome=${encodeURIComponent(aberto.nome)}`); if (monstro === aberto) aberto.preencher(f, tudo); } catch (e) { erro(e.message); }
}

function abaRolar() {
  const quem = ficha.nome, extra = h("input", { id: "extra", maxLength: 200, placeholder: "1d4 ou 2" });
  const modos = h("div", { className: "grupo", role: "group", "aria-label": "Vantagem" });
  const marcar = v => { vantagem = v; [...modos.children].forEach((b, i) => b.setAttribute("aria-pressed", String([0, 1, -1][i] === v))); };
  ["Normal", "Vantagem", "Desvantagem"].forEach((n, i) => modos.append(h("button", { type: "button", onclick: () => marcar([0, 1, -1][i]) }, n)));
  marcar(0);
  const campo = (id, nome, props) => { const i = h("input", { id, ...props }); return [i, h("div", {}, h("label", { htmlFor: id }, nome), i)]; };
  const caixa = (id, nome) => { const i = h("input", { id, type: "checkbox" }); return [i, h("label", { className: "marca" }, i, nome)]; };
  const rola = async (comando, campos, e) => { // vantagem e extra valem para uma rolagem só: esquecer ligado estraga a próxima
    if (await fazer(comando, { personagem: quem, vantagem, ...campos }, { botao: e.currentTarget })) { marcar(0); extra.value = ""; }
  };
  const botao = (nome, bonus, comando, campos) => h("button", { type: "button", onclick: e => rola(comando, { ...campos, extra: extra.value }, e) }, h("span", {}, nome), bonus !== undefined && h("i", {}, sinal(bonus)));
  const [vezes, cVezes] = campo("vezes", "Quantos ataques", { type: "number", min: 1, max: 5, value: 1 });
  const [dano, cDano] = campo("dano-extra", "Somar no dano", { maxLength: 200, placeholder: "1d6" });
  const [duas, cDuas] = caixa("duas-maos", "Duas mãos"), [outra, cOutra] = caixa("outra-mao", "Segunda arma leve");
  const ataque = a => h("button", { type: "button", onclick: async e => {
    const r = rola("ataque", { arma: a.valor, vezes: Math.min(5, Math.max(1, Math.trunc(Number(vezes.value)) || 1)), dano_extra: dano.value, acerto_extra: extra.value, duas_maos: duas.checked, outra_mao: outra.checked }, e);
    await r;
  } }, a.nome);
  const partes = tipo => Object.entries(estado.testes).filter(([k]) => k.startsWith(tipo));
  const saida = [h("div", { className: "opcoes" }, h("div", {}, h("label", {}, "Próxima rolagem"), modos), h("div", {}, h("label", { htmlFor: "extra" }, "Somar no d20"), extra)),
    h("h3", {}, "Ataques"), ficha.armas.length ? h("div", { className: "botoes" }, ficha.armas.map(ataque)) : h("p", { className: "dica" }, "Nenhuma arma na ficha."),
    h("details", {}, h("summary", {}, "Opções do ataque"), h("div", { className: "opcoes" }, cVezes, cDano, cDuas, cOutra)),
    ...(ficha.magias.lista.length ? [h("h3", {}, "Magias"), h("div", { className: "botoes" }, estado.fichas.find(f => f.chave === ficha.chave).espacos.flatMap(([n, restam, total]) => [
      h("span", {}, `${n}º nível: ${restam} de ${total}`), ...[["Gastar", restam - 1], ["Devolver", restam + 1]].map(([nome, novo]) => h("button", { type: "button", disabled: novo < 0 || novo > total,
        onclick: e => { const b = e.currentTarget; fazer("espacos", { personagem: quem, nivel: n, restam: novo }, { botao: b }); } }, nome))])), h("div", { className: "botoes" }, ficha.magias.lista.flatMap(m => (m.rolagens.length ? m.rolagens : [null]).map((r, i) => h("button", { type: "button", onclick: e => { const b = e.currentTarget; fazer("magia", { personagem: ficha.nome, magia: m.valor, rolagem: i }, { botao: b }); } }, r ? `${m.nome} (${r.dados})` : m.nome))))] : []),
    h("h3", {}, "Salvaguardas"), h("div", { className: "grade" }, Object.entries(estado.atributos).map(([k, n]) => botao(n, ficha.bonus[`s:${k}`], "salvaguarda", { atributo: k }))),
    h("h3", {}, "Perícias"), h("div", { className: "grade" }, partes("p:").map(([k, n]) => botao(n, ficha.bonus[k], "teste", { qual: k }))),
    h("h3", {}, "Atributos e outros"), h("div", { className: "grade" }, partes("a:").map(([k, n]) => botao(n.replace(" (atributo)", ""), ficha.bonus[k], "teste", { qual: k })),
      h("button", { type: "button", onclick: e => { const b = e.currentTarget; fazer("iniciativa", { quem, vantagem }, { botao: b }).then(r => r && marcar(0)); } }, h("span", {}, "Iniciativa"), h("i", {}, sinal(ficha.bonus.iniciativa))),
      botao("Contra a morte", undefined, "morte", {}))];
  if (ficha.ferramentas.length) {
    const atr = h("select", { id: "f-atributo" }, Object.entries(estado.atributos).map(([k, n]) => h("option", { value: k }, n)));
    atr.value = "dexterity";
    saida.push(h("h3", {}, "Ferramentas"), h("div", { className: "opcoes" }, h("div", {}, h("label", { htmlFor: "f-atributo" }, "Atributo pedido"), atr),
      h("div", { className: "botoes" }, ficha.ferramentas.map(t => h("button", { type: "button", onclick: e => rola("teste", { qual: "ferramenta", ferramenta: t.valor, atributo: atr.value, extra: extra.value }, e) }, t.nome)))));
  }
  return saida;
}

function abaItens() {
  const lista = h("div", { className: "md" }, texto(ficha.inventario.texto)), filtro = h("input", { id: "filtro", maxLength: 100, placeholder: "Filtrar itens (mostra a descrição)" });
  filtro.oninput = espera(async () => {
    try { lista.replaceChildren(...texto((await pedir(`/api/ficha?nome=${encodeURIComponent(ficha.chave)}&filtro=${encodeURIComponent(filtro.value)}`)).inventario.texto)); } catch (e) { erro(e.message); }
  });
  return [h("label", { htmlFor: "filtro" }, "Itens"), h("div", { className: "junto" }, filtro), h("br"), lista];
}

function envio() {
  const arq = h("input", { id: "arquivo", type: "file", accept: ".json,application/json" });
  arq.onchange = async () => { if (arq.files[0]) { await fazer("enviar", { arquivo: await arq.files[0].text() }); arq.value = ""; } };
  return h("div", { className: "ajuste" }, h("label", { htmlFor: "arquivo" }, "Enviar o arquivo JSON do Ice5e"), h("p", {}, "Para quem não tem link. Serve também para um personagem novo: o nome vem do arquivo."), arq);
}
function abaAjustes(f) {
  const link = h("input", { id: "endereco", maxLength: 300, placeholder: "https://sheet.ice5e.com/….json" });
  const salvarLink = h("form", { className: "junto", autocomplete: "off", onsubmit: async e => {
    e.preventDefault();
    if (link.value.trim() && await fazer("link", { personagem: f.nome, endereco: link.value }, { botao: e.submitter })) link.value = "";
  } }, link, h("button", {}, "Guardar"));
  const pessoa = h("input", { id: "pessoa", maxLength: 100, placeholder: "Comece a digitar o nome no servidor" }), achadas = h("div", { className: "botoes" });
  pessoa.oninput = espera(async () => {
    try {
      const l = pessoa.value.trim() ? await pedir(`/api/sugestoes?tipo=pessoa&q=${encodeURIComponent(pessoa.value)}`) : [];
      achadas.replaceChildren(...l.map(p => comCerteza(p.nome, `${p.nome} joga com ${f.nome}?`, b => { fazer("vincular", { personagem: f.nome, jogador: p.valor }, { botao: b }).then(r => { if (r) { pessoa.value = ""; achadas.replaceChildren(); } }); })));
      if (pessoa.value.trim() && !l.length) achadas.append(h("p", {}, "Ninguém com esse nome."));
    } catch (e) { erro(e.message); }
  });
  return [h("div", { className: "ajuste" }, h("label", {}, "Buscar a versão nova no Ice5e"), h("p", {}, f.link ? `A que tenho é de ${f.exportada}.` : `Falta o link de dados. A que tenho é de ${f.exportada}.`),
      h("button", { type: "button", className: "principal", disabled: !f.link, onclick: e => fazer("atualizar", { personagem: f.nome }, { botao: e.currentTarget }) }, "Atualizar ficha")),
    h("div", { className: "ajuste" }, h("label", { htmlFor: "endereco" }, f.link ? "Trocar o link de dados" : "Guardar o link de dados"), h("p", {}, "No Ice5e, quem é dono da ficha abre Compartilhar > Avançado > Link de dados."), salvarLink),
    h("div", { className: "ajuste" }, h("label", { htmlFor: "pessoa" }, "Quem joga"), h("p", {}, f.jogador ? `Hoje é ${f.jogador}. Se trocar, essa pessoa fica sem ficha.` : "Ninguém ainda."), pessoa, achadas), envio()];
}

// --- dados, consulta e histórico ---------------------------------------------------------------
function espera(f, ms = 180) { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => f(...a), ms); }; }
$("f-dados").onsubmit = e => { e.preventDefault(); if ($("dados").value.trim()) fazer("rolar", { dados: $("dados").value }, { botao: e.submitter }); };
$("rapidos").append(...[4, 6, 8, 10, 12, 20, 100].map(n => h("button", { type: "button", onclick: e => fazer("rolar", { dados: `1d${n}` }, { botao: e.currentTarget }) }, `d${n}`)));

let vez = 0;
async function sugerir() {
  const minha = ++vez, q = $("busca").value;
  let l = [];
  try { if (q.trim()) l = await pedir(`/api/sugestoes?tipo=${onde}&q=${encodeURIComponent(q)}`); } catch (e) { erro(e.message); }
  if (minha !== vez) return; // chegou depois de outra letra
  $("sugestoes").replaceChildren(...l.slice(0, 8).map(s => h("button", { type: "button", onclick: () => consultar(s.valor) }, s.nome)));
}
function consultar(valor) {
  vez++; $("sugestoes").replaceChildren(); $("busca").select();
  onde === "regra" ? fazer("regra", { busca: valor }) : fazer("monstro", { nome: valor });
}
$("busca").oninput = () => { const minha = ++vez; setTimeout(() => { if (minha === vez) sugerir(); }, 120); }; // Enter antes disso cancela a lista
$("f-busca").onsubmit = e => { e.preventDefault(); if ($("busca").value.trim()) consultar($("busca").value); };
$("f-busca").onkeydown = e => {
  const l = [$("busca"), ...$("sugestoes").children], i = l.indexOf(document.activeElement), passo = { ArrowDown: 1, ArrowUp: -1 }[e.key];
  if (passo && l[i + passo]) { e.preventDefault(); l[i + passo].focus(); }
  if (e.key === "Escape") { vez++; $("sugestoes").replaceChildren(); $("busca").focus(); }
};
for (const [id, tipo, dica] of [["b-regra", "regra", "agarrar, caído, bola de fogo"], ["b-monstro", "monstro", "lobo, ou nd 1/4 morto-vivo"]])
  $(id).onclick = () => {
    onde = tipo; $("busca").placeholder = dica; $("busca").focus(); sugerir();
    $("b-regra").setAttribute("aria-pressed", String(tipo === "regra")); $("b-monstro").setAttribute("aria-pressed", String(tipo === "monstro"));
  };

function verHistorico(sim) {
  $("b-agora").setAttribute("aria-pressed", String(!sim)); $("b-antes").setAttribute("aria-pressed", String(sim));
  $("resultados").hidden = $("limpar").hidden = sim; $("historico").hidden = $("filtros").hidden = !sim;
  if (sim) lerHistorico();
}
async function lerHistorico() {
  if ($("h-tipo").length === 1 && estado) $("h-tipo").append(...Object.entries(estado.tipos).map(([k, n]) => h("option", { value: k }, n)));
  try {
    const l = await pedir(`/api/historico?quantos=60&tipo=${$("h-tipo").value}&ficha=${encodeURIComponent($("h-ficha").value)}`);
    $("historico").replaceChildren(...l.map(e => h("article", { className: "md" }, h("h3", {}, e.titulo),
      e.texto && (e.texto.length > 260 ? h("details", {}, h("summary", {}, "Ver tudo"), texto(e.texto)) : texto(e.texto)),
      h("p", { className: "miudo" }, `${e.quando.slice(8, 10)}/${e.quando.slice(5, 7)} ${e.quando.slice(11, 16)}${e.nome ? ` · ${e.nome}` : ""}${e.secreto ? " · secreto" : ""}`))));
    if (!l.length) $("historico").append(h("p", { className: "vazio" }, "Nada registrado com esse filtro."));
  } catch (e) { erro(e.message); }
}
$("b-agora").onclick = () => verHistorico(false);
$("b-antes").onclick = () => verHistorico(true);
$("h-tipo").onchange = $("h-ficha").onchange = lerHistorico;
$("limpar").onclick = () => $("resultados").replaceChildren(h("p", { className: "vazio" }, "O que você rolar ou consultar aparece aqui."));
$("aviso").onclick = () => { $("aviso").hidden = true; $("resultados").scrollIntoView(); };

addEventListener("keydown", e => {
  if (e.ctrlKey || e.altKey || e.metaKey || e.target.matches("input,select,textarea")) return;
  const campo = { "/": "busca", r: "dados" }[e.key];
  if (campo) { e.preventDefault(); $(campo).focus(); $(campo).select(); }
});

for (const tipo of ["error", "unhandledrejection"]) addEventListener(tipo, e => erro(`A tela teve um defeito. Recarregue com F5 e avise: ${String(e.message || e.reason).slice(0, 200)}`));

// o que os jogadores fazem no Discord aparece aqui sozinho
atualizar();
setInterval(() => { if (!document.hidden) atualizar(); }, 3000);
addEventListener("visibilitychange", () => { if (!document.hidden) atualizar(); });
}
