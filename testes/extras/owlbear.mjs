// A janelinha do Owlbear dentro de um Owlbear de mentira, no Chrome, com as regras de verdade do vercel.json e o combate vindo do bot:
//   npm run build --prefix web; python testes/extras/nuvem_local.py     (mostra o link)
//   node testes/extras/owlbear.mjs "<link>" <pasta das fotos> [--ver]   (--ver deixa o Chrome aberto na tela, para mexer à mão)
// O endereço https://www.owlbear.rodeo é respondido por este programa: nada sai do PC.
import { spawn } from "node:child_process";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { extname, join } from "node:path";
import { fileURLToPath } from "node:url";

const [link, pasta, ver] = process.argv.slice(2), J = JSON.stringify, BOT = new URL(link).origin;
const RAIZ = fileURLToPath(new URL("../../", import.meta.url)), DIST = join(RAIZ, "web/dist");
const pausa = (ms) => new Promise((ok) => setTimeout(ok, ms));
let ruim = 0;
const certo = (o_que, sim, veio = "") => { if (!sim) ruim++; console.log(sim ? "ok    " : "FALHOU", o_que, sim ? "" : veio); };

// --- o site, com os cabeçalhos do Vercel, e três jeitos de estragar a resposta
const REGRAS = JSON.parse(readFileSync(join(RAIZ, "vercel.json"), "utf8")).headers, TIPOS = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".svg": "image/svg+xml", ".woff2": "font/woff2" };
const rede = { caida: false, idade: null, pedidos: 0, corpos: [] };
const site = createServer(async (p, r) => {
  const caminho = p.url.split("?")[0];
  if (caminho === "/api") {
    rede.pedidos++;
    if (rede.caida) return p.socket.destroy();
    const veio = await fetch(BOT + p.url), corpo = await veio.json();
    if (rede.idade !== null && corpo.aberto) corpo.mudou_ha = rede.idade;
    rede.corpos.push(J(corpo));
    return r.writeHead(veio.status, { "Content-Type": "application/json", "Cache-Control": veio.headers.get("cache-control") }).end(J(corpo));
  }
  const cab = { "Access-Control-Allow-Origin": "*", "Content-Type": TIPOS[extname(caminho)] ?? "text/plain" }; // o * é do próprio Vercel, nos arquivos fixos
  for (const regra of REGRAS) if (new RegExp(`^${regra.source}$`).test(caminho)) for (const c of regra.headers) cab[c.key] = c.value;
  try { const corpo = readFileSync(join(DIST, caminho)); r.writeHead(200, cab).end(corpo); } catch { r.writeHead(404, cab).end(); }
});
await new Promise((ok) => site.listen(0, "localhost", ok));
const SITE = `http://localhost:${site.address().port}`;

// --- o Mestre, na Mesa
const entrada = await fetch(`${BOT}/api?entrar`, { method: "POST", headers: { "X-Painel": "1" }, body: J({ chave: new URL(link).hash.split("chave=")[1] }) });
const Cookie = entrada.headers.get("set-cookie").split(";")[0];
const mandar = async (comando, campos = {}) => {
  const r = await (await fetch(`${BOT}/api?rota=comando`, { method: "POST", headers: { "X-Painel": "1", Cookie }, body: J({ comando, campos }) })).json();
  if (r.erro) throw new Error(`${comando}: ${r.erro}`);
};
const codigoAtual = async () => (await (await fetch(`${BOT}/api?rota=owlbear`, { headers: { Cookie } })).json()).codigo;

// --- o Chrome
const chrome = spawn(process.env.CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe", [...(ver ? [] : ["--headless=new"]), "--remote-debugging-port=0", "--no-first-run",
  "--disable-features=LocalNetworkAccessChecks", `--user-data-dir=${mkdtempSync(join(tmpdir(), "owlbear"))}`, "about:blank"]);
process.on("exit", () => ver || chrome.kill());
const endereco = await new Promise((ok) => chrome.stderr.on("data", (d) => { const m = /ws:\/\/\S+/.exec(d); if (m) ok(m[0]); }));
const alvos = await (await fetch(`http://${new URL(endereco).host}/json`)).json();
const ws = new WebSocket(alvos.find((a) => a.type === "page").webSocketDebuggerUrl);
await new Promise((ok) => { ws.onopen = ok; });
let n = 0, sessoes = [];
const espera = new Map(), FALSO = readFileSync(new URL("owlbear_falso.html", import.meta.url)).toString("base64"), avisos = [];
const cdp = (method, params = {}, sessionId) => new Promise((ok) => { espera.set(++n, ok); ws.send(J({ id: n, method, params, sessionId })); });
ws.onmessage = (m) => {
  const d = JSON.parse(m.data), p = d.params;
  if (d.id) return espera.get(d.id)?.(d.result ?? d.error);
  if (d.method === "Fetch.requestPaused") cdp("Fetch.fulfillRequest", { requestId: p.requestId, responseCode: 200, responseHeaders: [{ name: "Content-Type", value: "text/html; charset=utf-8" }], body: FALSO });
  if (d.method === "Target.attachedToTarget") { sessoes.push(p.sessionId); cdp("Log.enable", {}, p.sessionId); cdp("Runtime.enable", {}, p.sessionId); }
  if (d.method === "Target.detachedFromTarget") sessoes = sessoes.filter((s) => s !== p.sessionId);
  if (d.method === "Log.entryAdded") avisos.push(p.entry.text);
  if (d.method === "Runtime.exceptionThrown") avisos.push(p.exceptionDetails.exception?.description ?? p.exceptionDetails.text);
};
const js = async (expression, sessionId) => { const r = await cdp("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true }, sessionId); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text); return r.result?.value; };
await cdp("Page.enable"); await cdp("Log.enable");
await cdp("Target.setAutoAttach", { autoAttach: true, waitForDebuggerOnStart: false, flatten: true });
await cdp("Fetch.enable", { patterns: [{ urlPattern: "https://www.owlbear.rodeo/*" }, { urlPattern: "https://outro.test/*" }] });
await cdp("Emulation.setDeviceMetricsOverride", { width: 640, height: 380, deviceScaleFactor: 1, mobile: false }); // com 2, o Chrome dá meia largura ao iframe
const ir = async (origem) => { await cdp("Page.navigate", { url: `${origem}/?site=${encodeURIComponent(SITE)}` }); await pausa(800); };

await ir("https://www.owlbear.rodeo");
// --- instalar, pelo manifesto
const manifesto = await js("instalar()");
certo("o manifesto abre de outro site, e a página, com a letra e os arquivos de /assets/, dentro do Owlbear", manifesto.name === "Ordem do combate");
await pausa(1500);
const dentro = {};
for (const s of sessoes) dentro[(await js("document.body.innerText", s)).includes("/mestre owlbear") ? "mestre" : "jogador"] = s;
const texto = (quem) => js("document.body.innerText.replace(/\\s+/g, ' ').trim()", dentro[quem]);
/** Espera a tela dizer algo, até um prazo. */
const espere = async (quem, trecho, ms = 7000) => { const fim = Date.now() + ms; let t; do { t = await texto(quem); if (t.includes(trecho)) return true; await pausa(150); } while (Date.now() < fim); console.log(`   ${quem} mostra: ${t}`); return false; };
const clicar = (quem, parte) => js(`[...document.querySelectorAll("button")].find((b) => b.innerText.includes(${J(parte)})).click()`, dentro[quem]);
const passarOMouse = async (quem) => { const r = await js(`(() => { const r = document.getElementById(${J(quem)}).getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()`); await cdp("Input.dispatchMouseEvent", { type: "mouseMoved", x: r[0] - 20, y: r[1] }); await cdp("Input.dispatchMouseEvent", { type: "mouseMoved", x: r[0], y: r[1] }); };
const pedidosEm = async (ms) => { const antes = rede.pedidos; await pausa(ms); return rede.pedidos - antes; };
const medidor = readFileSync(new URL("usabilidade.js", import.meta.url), "utf8").replace(/^\/\/.*$/m, "");
const fotografar = async (quem, nome) => {
  await pausa(500);
  const r = JSON.parse(await js(medidor, dentro[quem])), falhas = [r.estouraDeLado && "estoura de lado", ...r.fraco, ...r.pequeno, ...r.semNome, ...r.cortado].filter(Boolean);
  certo(`foto ${nome}: legível em ${r.janela}`, !falhas.length, falhas.join(" | "));
  const sobra = await js("(() => { const q = document.querySelector('main'); return q.scrollHeight - q.clientHeight; })()", dentro[quem]);
  certo(`foto ${nome}: cabe inteira`, sobra <= 1, `sobram ${sobra} pontos`);
  const clip = await js(`(() => { const r = document.getElementById(${J(quem)}).getBoundingClientRect(); return { x: r.x, y: r.y, width: r.width, height: r.height, scale: 2 }; })()`);
  writeFileSync(join(pasta, `${nome}.png`), Buffer.from((await cdp("Page.captureScreenshot", { clip })).data, "base64"));
};
const colar = async (t) => { await js(`(() => { const i = document.getElementById("codigo"); Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(i, ${J(t)}); i.dispatchEvent(new Event("input", { bubbles: true })); })()`, dentro.mestre); await clicar("mestre", "Ligar"); };
const guardado = () => js("JSON.stringify(sala.metadata)");

// --- ligar a sala
certo("sem código, o Mestre lê onde pegar", await espere("mestre", "Ligar a sala"));
certo("sem código, o jogador não precisa fazer nada", await espere("jogador", "O Mestre precisa ligar a sala"));
certo("as letras da Mesa carregaram", await js("document.fonts.ready.then(() => [...document.fonts].filter((f) => f.status === 'loaded').length)", dentro.mestre) >= 2);
certo("sem código, ninguém pergunta nada ao servidor", rede.pedidos === 0, rede.pedidos);
await fotografar("mestre", "ligar_mestre");
await colar("qualquer coisa");
certo("texto que não é código é recusado aqui mesmo", await espere("mestre", "não parece o código") && rede.pedidos === 0);
await colar(`1814083200.${"0".repeat(64)}`);
certo("código falso não é guardado", await espere("mestre", "não vale mais") && (await guardado()) === "{}");
await fotografar("mestre", "codigo_recusado_mestre");
await mandar("owlbear");
await colar(`Código da sala do Owlbear:\n${await codigoAtual()}\nNo Owlbear…`);
certo("com o código, o Mestre liga a sala", await espere("mestre", "Nenhum combate agora"));
certo("e a janelinha do jogador liga sozinha", await espere("jogador", "Nenhum combate agora"));

// --- fechado
await fotografar("jogador", "fechado");
certo("sem combate, para de perguntar", await pedidosEm(11000) === 0);

// --- combate
await mandar("combate_montar");
await mandar("monstro_adicionar", { quais: "Vulto = espectro, 3 lobos, Capanga +2" });
await passarOMouse("jogador");
await pausa(1500);
certo("montado e sem iniciativa, não conta quem vai entrar", await espere("jogador", "Nenhum combate agora") && !rede.corpos.join().includes("Vulto"));
await mandar("combate_rolar");
await pausa(3000);
await passarOMouse("jogador");
certo("passar o mouse já traz a ordem", await espere("jogador", "A ordem saiu", 3000));
await fotografar("jogador", "ordem_pronta");
await clicar("mestre", "Atualizar");
await mandar("combate_vez", { passo: 1 });
const { combate, fichas } = await (await fetch(`${BOT}/api?rota=estado`, { headers: { Cookie } })).json();
const nomeDe = (q) => (q[0] === "m" ? q.slice(2) : fichas.find((f) => f.chave === q.slice(2)).nome), nomes = combate.ordem.map(nomeDe);
certo("em até 5 segundos, os dois veem de quem é a vez", await espere("jogador", `Agora é a vez de Rodada 1 ${nomes[0]} Depois: ${nomes[1]}`) && await espere("mestre", nomes[0]));
certo("a lista é a mesma do bot", J(await js("[...document.querySelectorAll('li span')].map((s) => s.innerText)", dentro.jogador)) === J(nomes));
await fotografar("jogador", "combate");
for (let i = 1; i < 5; i++) await mandar("combate_vez", { passo: 1 });
certo("a vez anda sozinha", await espere("jogador", `Rodada 1 ${nomes[4]}`));
await fotografar("jogador", "combate_meio_da_lista");
certo("quem joga fica à vista na lista", await js("(() => { const l = document.querySelector('[aria-current]').getBoundingClientRect(), o = document.querySelector('ol').getBoundingClientRect(); return l.top >= o.top - 1 && l.bottom <= o.bottom + 1; })()", dentro.jogador));
const varios = await pedidosEm(15000);
certo("duas janelinhas abertas: uns 6 pedidos em 15 segundos", varios >= 5 && varios <= 7, varios);

// --- parar
for (const q of ["mestre", "jogador"]) await js(`mostrar(${J(q)}, false)`);
certo("janelinha fechada não pergunta", await pedidosEm(7000) === 0);
for (const q of ["mestre", "jogador"]) await js(`mostrar(${J(q)}, true)`);
await pausa(1000);
certo("reaberta, volta na hora", await pedidosEm(6000) >= 2);
// os 20 segundos do ritmo devagar viram 4, só aqui: o número de verdade é conferido em owlbear_ritmo.mjs
for (const q of ["mestre", "jogador"]) await js("{ const marcar = window.setTimeout.bind(window); window.setTimeout = (f, ms) => marcar(f, ms === 20000 ? 4000 : ms); }", dentro[q]);
rede.idade = 700;
await pausa(6000);
certo("dez minutos sem mudança: não diz que parou", !(await texto("jogador")).includes("Pausado"));
const devagar = await pedidosEm(8500);
certo("e continua perguntando, devagar", devagar >= 3 && devagar <= 5, devagar);
rede.idade = null;
await mandar("combate_vez", { passo: -1 });
certo("a vez muda sozinha depois da conversa comprida", await espere("jogador", `Rodada 1 ${nomes[3]}`, 6000));
await mandar("combate_vez", { passo: 1 });
certo("e daí em diante volta aos 5 segundos", await espere("jogador", `Rodada 1 ${nomes[4]}`, 10000));
rede.idade = 9000;
for (const q of ["mestre", "jogador"]) await js("{ const agora = Date.now; Date.now = () => agora() + 3 * 3600e3; }", dentro[q]);
certo("duas horas sem sinal de vida: pausa", await espere("jogador", "Pausado") && await espere("mestre", "Pausado"));
await fotografar("jogador", "pausado");
certo("e não pergunta mais", await pedidosEm(7000) === 0);
rede.idade = null;
await clicar("jogador", "Atualizar"); await clicar("mestre", "Atualizar");
await pausa(800);
certo("Atualizar volta ao normal", !(await texto("jogador")).includes("Pausado"));

// --- sem conexão
rede.caida = true;
certo("sem conexão, avisa", await espere("jogador", "Sem conexão. Última atualização há", 9000));
certo("e a última ordem continua na tela", (await texto("jogador")).includes(nomes[4]));
await fotografar("jogador", "sem_conexao");
rede.caida = false;
await pausa(500);
await clicar("jogador", "Atualizar");
certo("a conexão voltou: o aviso some", await (async () => { await pausa(1200); return !(await texto("jogador")).includes("Sem conexão"); })());

// --- código trocado
await mandar("owlbear", { trocar: true });
certo("código trocado: o Mestre cola o novo", await espere("mestre", "Cole o código novo", 25000));
certo("código trocado: o jogador espera", await espere("jogador", "O Mestre precisa ligar a sala"));
await fotografar("mestre", "codigo_errado_mestre");
await fotografar("jogador", "codigo_errado_jogador");
await colar("de novo errado");
await espere("mestre", "não parece o código");
await fotografar("mestre", "codigo_errado_recusado_mestre");
certo("e ninguém insiste", await pedidosEm(7000) === 0);
await colar(await codigoAtual());
certo("colado o novo, os dois voltam", await espere("jogador", nomes[4]) && await espere("mestre", nomes[4]));

// --- nomes no limite
await mandar("monstro_adicionar", { quais: `${"Cavaleira Desmontada da Torre Velha do Norte e do Vale Fundo".slice(0, 58)} +0, Desassossegadíssimo +0, Zé +0` });
for (const [qual, foto] of [["Cavaleira", "nome_de_60_letras"], ["Desassossegad", "nome_sem_quebra"], ["Zé", "nome_curto"]]) {
  const c = (await (await fetch(`${BOT}/api?rota=estado`, { headers: { Cookie } })).json()).combate, quem = c.ordem.find((q) => q.startsWith(`m:${qual}`));
  await mandar("combate_vez", { para: quem });
  certo(`vez de ${foto}`, await espere("jogador", `Rodada 1 ${quem.slice(2)}`));
  await fotografar("jogador", foto);
}

// --- fim
await mandar("combate_encerrar");
certo("combate encerrado", await espere("jogador", "Nenhum combate agora") && await espere("mestre", "Nenhum combate agora"));
const depois = await pedidosEm(8500);
certo("e continua olhando devagar, para achar o próximo combate", depois >= 3 && depois <= 5, depois);
rede.caida = true;
await js("telas.jogador.f.src += ''");
certo("aberta sem conexão, diz isso", await espere("jogador", "Sem conexão Continuo tentando"));
await fotografar("jogador", "sem_conexao_ao_abrir");
rede.caida = false;
certo("e volta sozinha", await espere("jogador", "Nenhum combate agora", 21000));
const visto = rede.corpos.join();
certo("em nenhuma resposta saiu o nome verdadeiro, número de iniciativa ou chave", visto.includes("Vulto") && !/spectro|"m:|"j:|total|bonus|pv/i.test(visto));
certo("só o código ficou guardado no Owlbear", J(Object.keys(JSON.parse(await guardado()))) === '["app.vercel.ice-strahd-bot/sala"]');
certo("a página só pediu ao Owlbear o que existe no SDK", (await js("estranhas.join()")) === "", await js("estranhas.join()"));
const barrados = avisos.filter((t) => /Content Security Policy|Refused|TypeError|ReferenceError/.test(t));
certo("a política não barrou nada, e a página não deu erro", !barrados.length, barrados.join(" | "));

// --- quem pode abrir dentro de quem
/** A página rodou dentro do iframe? */
const abre = async (origem, caminho) => { await ir(origem); sessoes = []; await js(`abrir("jogador", ${J(caminho)}, 280, 320)`); await pausa(1500); const r = []; for (const s of sessoes) r.push(await js("document.getElementById('raiz')?.children.length ?? 0", s)); return r.some(Boolean); };
certo("a janelinha abre dentro do Owlbear", await abre("https://www.owlbear.rodeo", "/owlbear/index.html"));
certo("a Mesa do Mestre não abre dentro do Owlbear", !(await abre("https://www.owlbear.rodeo", "/mesa.html")));
certo("a página de regras também não", !(await abre("https://www.owlbear.rodeo", "/index.html")));
certo("a janelinha não abre dentro de outro site", !(await abre("https://outro.test", "/owlbear/index.html")));
await cdp("Emulation.setDeviceMetricsOverride", { width: 280, height: 320, deviceScaleFactor: 2, mobile: false });
await cdp("Page.navigate", { url: `${SITE}/owlbear/index.html` });
await pausa(1200);
certo("fora do Owlbear, explica em vez de travar", (await js("document.body.innerText")).includes("Abra pelo Owlbear"));
writeFileSync(join(pasta, "fora_do_owlbear.png"), Buffer.from((await cdp("Page.captureScreenshot")).data, "base64"));

console.log(ruim ? `${ruim} FALHAS` : "tudo certo");
if (ver) { await cdp("Emulation.clearDeviceMetricsOverride"); await ir("https://www.owlbear.rodeo"); await js("instalar().then(() => 1)"); console.log("Chrome aberto. Ctrl+C para fechar."); } else { chrome.kill(); process.exit(ruim ? 1 : 0); }
