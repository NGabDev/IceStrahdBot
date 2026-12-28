// Fotografa a Mesa do Mestre em vários tamanhos e mede cada um. Precisa do Chrome e da mesa inventada:
//   npm run build --prefix web; python testes/extras/nuvem_local.py     (mostra o link)
//   node testes/extras/telas.mjs "<link>" <pasta das fotos>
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
  await cdp("Page.navigate", { url: link });
  await pausa(2500);
  // um combate completo, clicando como o Mestre
  const clicar = async (texto, onde = "button") => {
    const achou = await js(`(() => { const b = [...document.querySelectorAll(${JSON.stringify(onde)})].find((b) => b.textContent.includes(${JSON.stringify(texto)})); b?.click(); return !!b; })()`);
    if (!achou) throw new Error(`não achei o botão ${texto}`);
    await pausa(700);
  };
  if (await js(`!!document.querySelector(".passos")`)) {
    await clicar("Montar combate");
    await js(`(() => { const i = document.getElementById("monstros"); Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(i, "3 lobos, Vulto = espectro, Capanga +2"); i.dispatchEvent(new Event("input", { bubbles: true })); })()`);
    await clicar("Adicionar", ".combate form button");
    await clicar("Rolar iniciativa", ".combate button");
    await clicar("Começar o combate");
  }
  for (const [largura, altura] of [[390, 844], [768, 1024], [1024, 768], [1366, 768], [1920, 1080]]) {
    await cdp("Emulation.setDeviceMetricsOverride", { width: largura, height: altura, deviceScaleFactor: 1, mobile: largura < 800 });
    for (const [nome, abrir] of [["ficha", "Aventureira Um"], ["monstro", "3 lobos"]]) {
      await clicar(abrir, ".quem .abre");
      const r = JSON.parse(await js(medir)), falhas = [r.estouraDeLado && "estoura de lado", ...r.fraco, ...r.pequeno, ...r.semNome, ...r.cortado].filter(Boolean);
      ruim += falhas.length;
      console.log(`${largura}x${altura} ${nome}:`, falhas.length ? falhas.join(" | ") : "ok");
      writeFileSync(join(pasta, `${largura}_${nome}.png`), Buffer.from((await cdp("Page.captureScreenshot", { captureBeyondViewport: largura < 800 })).data, "base64"));
    }
  }
} finally { chrome.kill(); }
process.exit(ruim ? 1 : 0);
