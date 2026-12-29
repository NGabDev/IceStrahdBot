// Gasta, devolve e desfaz espaços de magia clicando na tela, e fotografa. Precisa do Chrome e da mesa inventada:
//   npm run build --prefix web; python testes/extras/nuvem_local.py     (mostra o link)
//   node testes/extras/espacos.mjs "<link>" <pasta das fotos>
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
    const r = JSON.parse(await js(medir)), falhas = [r.estouraDeLado && "estoura de lado", ...r.fraco, ...r.pequeno, ...r.semNome, ...r.cortado].filter((x) => x && !/^small\. "magia de/.test(x));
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
  const escrever = (id, valor) => js(`(() => { const i = document.getElementById("${id}"); Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(i, "${valor}"); i.dispatchEvent(new Event("input", { bubbles: true })); })()`);
  await clicar("Combate", ".menu button");
  if (await js(`!!document.querySelector(".convite")`)) {
    await clicar("Montar combate");
    await escrever("monstros", "3 lobos, Vulto = espectro, Capanga Zeca +2");
    await clicar("Adicionar", ".preparar form button");
    await fotografar("0_preparar", 1366, 768);
    await clicar("Rolar iniciativa", ".preparar button");
    await clicar("Começar o combate");
  }
  const certo = (o_que, sim, veio = "") => { if (!sim) ruim++; console.log(sim ? "ok    " : "FALHOU", o_que, sim ? "" : veio); };
  const restam = () => js(`[...document.querySelectorAll(".espacos li b")].map((b) => b.textContent).join()`);
  const daMagia = (nome, resto) => js(`(() => { const a = [...document.querySelectorAll(".magia")].find((a) => a.querySelector("h4").textContent === "${nome}"); return ${resto}; })()`);
  const botaoDe = async (nome, texto) => { await daMagia(nome, `[...a.querySelectorAll("button")].find((b) => b.textContent.includes("${texto}")).click()`); await pausa(900); };
  const escolher = async (nome, valor) => { await daMagia(nome, `(() => { const s = a.querySelector("select"); Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value").set.call(s, "${valor}"); s.dispatchEvent(new Event("change", { bubbles: true })); })()`); await pausa(300); };
  const espacoDe = (nome) => daMagia(nome, `a.querySelector("select")?.value`);
  for (let i = 0; i < 12 && !await js(`document.querySelector(".lado-ator h2")?.textContent.includes("Barda")`); i++) await clicar("Próximo turno");
  const golpes = await js(`document.querySelector(".golpes").textContent`);
  certo("em Ataques, só o que não gasta espaço", golpes.includes("Raio de Fogo") && !golpes.includes("Raio Adoecente"), golpes);
  await clicar("Magias", ".abas button");
  certo("começa com o que está na ficha", await restam() === "3 de 4,2 de 2", await restam());
  await botaoDe("Mísseis Mágicos", "Rolar");
  certo("o primeiro dardo gasta", await restam() === "2 de 4,2 de 2", await restam());
  certo("os outros dardos não gastam", await espacoDe("Mísseis Mágicos") === "0");
  await botaoDe("Mísseis Mágicos", "Rolar");
  await clicar("Testes", ".abas button");
  await clicar("Magias", ".abas button");
  await botaoDe("Mísseis Mágicos", "Rolar");
  certo("nem depois de trocar de aba", await restam() === "2 de 4,2 de 2", await restam());
  await fotografar("gastou", 1366, 768);
  await clicar("Desfazer", ".turno button");
  certo("desfazer devolve", await restam() === "3 de 4,2 de 2", await restam());
  certo("e a magia volta a gastar", await espacoDe("Mísseis Mágicos") === "1");
  await escolher("Mãos Flamejantes", 2);
  await botaoDe("Mãos Flamejantes", "Rolar");
  certo("espaço maior", await restam() === "3 de 4,1 de 2", await restam());
  await js(`document.querySelector('[aria-label="Devolver um espaço de 2º nível"]').click()`); await pausa(900);
  certo("devolver na mão", await restam() === "3 de 4,2 de 2", await restam());
  for (let i = 0; i < 3; i++) await botaoDe("Égide", "Conjurar");
  certo("sem dados para rolar, cada clique é uma conjuração", await restam() === "0 de 4,2 de 2", await restam());
  await botaoDe("Égide", "Conjurar");
  certo("sem espaço avisa e deixa", await restam() === "0 de 4,2 de 2" && await js(`[...document.querySelectorAll(".alerta")].filter((p) => p.textContent.includes("Sem espaço")).length === 1`), await restam());
  certo("ritual não preparado não gasta", await espacoDe("Detectar Magia") === "0");
  for (const [largura, altura] of [[390, 844], [1366, 768]]) await fotografar("acabou", largura, altura);
  await clicar("Mais", ".abas button");
  await clicar("Ajustes", ".abas button");
  certo("avisa antes de atualizar a ficha", await js(`document.querySelector(".ajuste .alerta")?.textContent.includes("restam 0 de 4")`));
  await fotografar("ajustes", 1366, 768);
} finally { chrome.kill(); }
process.exit(ruim ? 1 : 0);
