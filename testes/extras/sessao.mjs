// Área Sessão: anota, troca de sessão, entrega item, marca lembrete e recarrega a página, clicando na tela. Precisa do Chrome e da mesa inventada:
//   npm run build --prefix web; python testes/extras/nuvem_local.py     (mostra o link)
//   node testes/extras/sessao.mjs "<link>" <pasta das fotos>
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
  await clicar("Sessão", ".menu button");
  await clicar("Nova sessão");
  await por("s-notas", "O grupo chegou à ponte.");
  await pausa(2300);
  certo("grava sozinho quando para de digitar", (await texto(".detalhe .salvo")) === "Gravado", await texto(".detalhe .salvo"));
  await por("s-notas", "O grupo chegou à ponte. E fugiu.");
  await clicar("Nova sessão"); await pausa(400); // sem esperar: trocar de sessão não pode perder o texto
  certo("a sessão nova começa vazia", (await js('document.getElementById("s-notas").value')) === "");
  await clicar("Sessão 1", ".lista li button");
  certo("o texto da anterior ficou", (await js('document.getElementById("s-notas").value')).endsWith("E fugiu."));
  await por("l-novo", "Trazer o mapa"); await clicar("Guardar", ".lista form button"); await pausa(300);
  await js('document.querySelector(".caderno input[type=checkbox]").click()'); await pausa(700);
  certo("marca o lembrete", await js('!!document.querySelector(".caderno .feito")'));
  for (const [largura, altura] of [[390, 844], [768, 1024], [1366, 768]]) await fotografar("notas", largura, altura);
  await clicar("Itens", ".detalhe .abas button");
  await por("i-novo", "Corda"); await clicar("Anotar item"); await pausa(300);
  await js('(() => { const s = document.querySelector(".caderno select[aria-label]"); s.value = [...s.options].at(1).value; s.dispatchEvent(new Event("change", { bubbles: true })); })()');
  await pausa(900);
  const dono = await js('document.querySelector(".detalhe .caderno select").value');
  for (const [largura, altura] of [[390, 844], [1366, 768]]) await fotografar("itens", largura, altura);
  await cdp("Page.reload"); await pausa(2500);
  await clicar("Itens", ".detalhe .abas button");
  certo("depois de recarregar, o item continua com a mesma pessoa", !!dono && (await js('document.querySelector(".detalhe .caderno select").value')) === dono, dono);
  await clicar("Histórico", ".detalhe .abas button");
  certo("o caderno não aparece no histórico", !(await texto(".detalhe")).includes("ponte"));
  await fotografar("historico", 1366, 768);
} finally { chrome.kill(); }
process.exit(ruim ? 1 : 0);
