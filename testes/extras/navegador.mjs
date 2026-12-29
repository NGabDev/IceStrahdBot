// Dirige um Chrome sem janela para os roteiros de clique. Quem usa: luta.mjs.
import { spawn } from "node:child_process";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const J = JSON.stringify;
const medidor = readFileSync(new URL("usabilidade.js", import.meta.url), "utf8").replace(/^\/\/.*$/m, "");
export const pausa = (ms) => new Promise((ok) => setTimeout(ok, ms));

/** Abre a página e devolve o que um roteiro precisa. falhas() conta o que deu errado. */
export async function abrir(link, pasta) {
  const chrome = spawn(process.env.CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe", ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${mkdtempSync(join(tmpdir(), "telas"))}`, "about:blank"]);
  const endereco = await new Promise((ok) => chrome.stderr.on("data", (d) => { const m = /ws:\/\/\S+/.exec(d); if (m) ok(m[0]); }));
  const alvos = await (await fetch(`http://${new URL(endereco).host}/json`)).json();
  const ws = new WebSocket(alvos.find((a) => a.type === "page").webSocketDebuggerUrl);
  await new Promise((ok) => { ws.onopen = ok; });
  let n = 0, ruim = 0;
  const espera = new Map();
  ws.onmessage = (m) => { const d = JSON.parse(m.data); espera.get(d.id)?.(d.result ?? d.error); };
  const cdp = (method, params = {}) => new Promise((ok) => { espera.set(++n, ok); ws.send(J({ id: n, method, params })); });
  const js = async (expression) => { const r = await cdp("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception.description); return r.result.value; };
  const certo = (o_que, sim, veio = "") => { if (!sim) ruim++; console.log(sim ? "ok    " : "FALHOU", o_que, sim ? "" : veio); };
  const tela = (largura, altura) => cdp("Emulation.setDeviceMetricsOverride", { width: largura, height: altura, deviceScaleFactor: 1, mobile: largura < 800 }).then(() => pausa(400));
  const texto = (onde) => js(`document.querySelector(${J(onde)})?.innerText.replace(/\\s+/g, " ") ?? ""`);
  const clicar = async (parte, onde = "button") => {
    const achou = await js(`(() => { const b = [...document.querySelectorAll(${J(onde)})].find((b) => b.checkVisibility() && !b.disabled && (b.innerText + " " + b.ariaLabel).includes(${J(parte)})); b?.click(); return !!b; })()`);
    if (!achou) throw new Error(`não achei o botão ${parte} em ${onde}`);
    await pausa(600);
  };
  /** Põe o mouse de verdade em cima do que casar com o seletor; sem ele, tira o mouse dali. */
  const passar = async (onde, n = 0) => {
    const [x, y] = onde ? await js(`(() => { const r = document.querySelectorAll(${J(onde)})[${n}].getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()`) : [1, 1];
    await cdp("Input.dispatchMouseEvent", { type: "mouseMoved", x, y }); await pausa(400);
  };
  const tecla = async (key) => { for (const type of ["keyDown", "keyUp"]) await cdp("Input.dispatchKeyEvent", { type, key, code: key, windowsVirtualKeyCode: { Tab: 9, Escape: 27 }[key] }); await pausa(300); };
  const por = async (id, valor) => {
    await js(`(() => { const i = document.getElementById(${J(id)}); Object.getOwnPropertyDescriptor(Object.getPrototypeOf(i), "value").set.call(i, ${J(valor)}); i.dispatchEvent(new Event(i.tagName === "SELECT" ? "change" : "input", { bubbles: true })); })()`);
    await pausa(200);
  };
  const valor = (id) => js(`document.getElementById(${J(id)})?.value ?? null`);
  /** Inteiro na tela, sem nada por cima e sem precisar rolar. */
  const aVista = (onde) => js(`(() => { const e = document.querySelector(${J(onde)}); if (!e) return false; const r = e.getBoundingClientRect();
    return [[8, 6], [r.width - 8, 6], [8, r.height - 6], [r.width - 8, r.height - 6]].every(([x, y]) => e.contains(document.elementFromPoint(r.left + x, r.top + y))); })()`);
  /** Foto da tela, com a medida de texto fraco, botão pequeno e texto cortado. */
  const fotografar = async (nome, medir = true) => {
    const { w, h } = await js("({ w: innerWidth, h: innerHeight })");
    if (medir) { const r = JSON.parse(await js(medidor)), falhas = [r.estouraDeLado && "estoura de lado", ...r.fraco, ...r.pequeno, ...r.semNome, ...r.cortado].filter(Boolean); certo(`${w}x${h} ${nome}: legível`, !falhas.length, falhas.join(" | ")); }
    writeFileSync(join(pasta, `${nome}_${w}x${h}.png`), Buffer.from((await cdp("Page.captureScreenshot")).data, "base64"));
  };
  /** Prepara a mesa sem clicar: o mesmo pedido que a tela faz. */
  const mandar = async (comando, campos = {}) => {
    const r = await js(`fetch("/api?rota=comando", { method: "POST", headers: { "X-Painel": "1", "Content-Type": "application/json" }, body: ${J(J({ comando, campos }))} }).then((r) => r.json())`);
    if (r.erro) throw new Error(`${comando}: ${r.erro}`);
    return r;
  };
  const estado = () => js(`fetch("/api?rota=estado").then((r) => r.json())`);
  const recarregar = async () => { await cdp("Page.reload"); await pausa(1500); };
  await cdp("Page.navigate", { url: link });
  await pausa(2000);
  return { js, certo, tela, texto, clicar, passar, tecla, por, valor, aVista, fotografar, mandar, estado, recarregar, falhas: () => ruim, fechar: () => chrome.kill() };
}
