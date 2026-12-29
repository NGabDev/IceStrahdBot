// Área Monstros: procura, cria, renomeia, apaga e monta um grupo, clicando na tela. Precisa do Chrome e da mesa inventada:
//   npm run build --prefix web; python testes/extras/nuvem_local.py     (mostra o link)
//   node testes/extras/monstros.mjs "<link>" <pasta das fotos>
import { spawn } from "node:child_process";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const [link, pasta] = process.argv.slice(2);
const CHROME = process.env.CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const medir = readFileSync(new URL("usabilidade.js", import.meta.url), "utf8").replace(/^\/\/.*$/m, "");
const chrome = spawn(CHROME, ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${mkdtempSync(join(tmpdir(), "telas"))}`, "about:blank"]);
const endereco = await new Promise((ok) => chrome.stderr.on("data", (d) => { const m = /ws:\/\/\S+/.exec(d); if (m) ok(m[0]); }));
const alvos = await (await fetch(`http://${new URL(endereco).host}/json`)).json();
const ws = new WebSocket(alvos.find((a) => a.type === "page").webSocketDebuggerUrl);
await new Promise((ok) => { ws.onopen = ok; });
let n = 0;
const espera = new Map();
ws.onmessage = (m) => { const d = JSON.parse(m.data); espera.get(d.id)?.(d.result ?? d.error); };
const cdp = (method, params = {}) => new Promise((ok) => { espera.set(++n, ok); ws.send(JSON.stringify({ id: n, method, params })); });
const js = async (expression) => { const r = await cdp("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception.description); return r.result.value; };
const pausa = (ms) => new Promise((ok) => setTimeout(ok, ms));
let ruim = 0;
try {
  const fotografar = async (nome, largura, altura) => {
    await cdp("Emulation.setDeviceMetricsOverride", { width: largura, height: altura, deviceScaleFactor: 1, mobile: largura < 800 });
    await pausa(500);
    const r = JSON.parse(await js(medir)), falhas = [r.estouraDeLado && "estoura de lado", ...r.fraco, ...r.pequeno, ...r.semNome, ...r.cortado].filter(Boolean);
    ruim += falhas.length;
    console.log(`${largura}x${altura} ${nome}:`, falhas.length ? falhas.join(" | ") : "ok");
    writeFileSync(join(pasta, `${largura}_${nome}.png`), Buffer.from((await cdp("Page.captureScreenshot", { captureBeyondViewport: largura < 800 })).data, "base64"));
  };
  await cdp("Page.navigate", { url: link });
  await pausa(2500);
  // um combate completo, clicando como o Mestre
  const clicar = async (texto, onde = "button") => {
    const achou = await js(`(() => { const b = [...document.querySelectorAll(${JSON.stringify(onde)})].find((b) => b.textContent.includes(${JSON.stringify(texto)})); b?.click(); return !!b; })()`);
    if (!achou) throw new Error(`não achei o botão ${texto}`);
    await pausa(700);
  };
  const certo = (o_que, sim, veio = "") => { if (!sim) ruim++; console.log(sim ? "ok    " : "FALHOU", o_que, sim ? "" : veio); };
  const por = async (id, valor) => { await js(`(() => { const i = document.getElementById("${id}"), P = i.tagName === "TEXTAREA" ? HTMLTextAreaElement : HTMLInputElement; Object.getOwnPropertyDescriptor(P.prototype, "value").set.call(i, ${JSON.stringify(valor)}); i.dispatchEvent(new Event("input", { bubbles: true })); })()`); await pausa(250); };
  const texto = (onde) => js(`document.querySelector(${JSON.stringify(onde)})?.innerText ?? ""`);
  await clicar("Monstros", ".menu button");
  await fotografar("grupos", 1366, 768);
  await por("mo-busca", "lobo atroz");
  await por("mo-busca", "lobo");
  certo("a busca acha pelo nome", (await texto(".lista li")).startsWith("Lobo"), await texto(".lista li"));
  await clicar("Lobo", ".lista li button");
  certo("abre a ficha", (await texto(".detalhe")).includes("Mordida"));
  await por("e-quantos", "2"); await por("e-visto", "Vulto");
  await clicar("Pôr no combate", ".detalhe button");
  certo("entra na luta com o nome falso", (await texto(".entrar")).includes("2 Vulto no combate"), await texto(".entrar"));
  await clicar("Criar monstro");
  await clicar("Gravar", ".detalhe button");
  certo("sem nome, diz o que falta", (await texto(".detalhe .falhou")).includes("nome"), await texto(".detalhe .falhou"));
  await por("g-nome", "Colher Voadora"); await por("g-apelidos", "talher");
  await fotografar("criar", 1366, 768);
  await clicar("Gravar", ".detalhe button"); await pausa(500);
  certo("gravou e abriu", (await texto(".detalhe h2")) === "Colher Voadora", await texto(".detalhe h2"));
  await por("mo-busca", "talher");
  certo("acha pelo apelido", (await texto(".lista li")).includes("Colher"));
  for (const [largura, altura] of [[390, 844], [768, 1024], [1366, 768]]) await fotografar("ficha", largura, altura);
  await clicar("Editar", ".detalhe button");
  await por("g-nome", "Garfo Voador");
  await clicar("Gravar", ".detalhe button"); await pausa(500);
  certo("renomeou", (await texto(".detalhe h2")) === "Garfo Voador", await texto(".detalhe h2"));
  await clicar("Apagar", ".detalhe button"); await clicar("Apagar Garfo", ".detalhe button"); await pausa(500);
  certo("apagou e voltou aos grupos", (await texto(".detalhe h2")) === "Grupos prontos", await texto(".detalhe h2"));
  await por("gr-nome", "Emboscada"); await por("gr-quais", "3 lobos, Capanga +2");
  await clicar("Guardar grupo"); await pausa(500);
  await clicar("Pôr no combate", ".detalhe button");
  certo("o grupo entra com um clique", (await texto(".detalhe article")).includes("Entrou"), await texto(".detalhe article"));
  await fotografar("grupo", 1366, 768);
  await clicar("Combate", ".menu button");
  const bando = await texto(".bando");
  certo("todos na luta", ["2 Vulto", "3 lobos", "Capanga"].every((n) => bando.includes(n)), bando);
} finally { chrome.kill(); }
process.exit(ruim ? 1 : 0);
