// Cole no console da Mesa do Mestre (com testes/extras/nuvem_local.py ligado). Mede a tela aberta; não muda nada. Corte de propósito, com o texto inteiro no title, não conta.
(() => {
  const vis = (e) => { const r = e.getBoundingClientRect(); return r.width > 1 && r.height > 1 && e.checkVisibility({ visibilityProperty: true }); };
  const tela = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  const cor = (c) => { tela.clearRect(0, 0, 1, 1); tela.fillStyle = "#000"; tela.fillStyle = c; tela.fillRect(0, 0, 1, 1); const d = tela.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const luz = (c) => c.slice(0, 3).map((v) => (v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4).reduce((s, v, i) => s + v * [0.2126, 0.7152, 0.0722][i], 0);
  const fundo = (e) => { const camadas = []; for (let n = e; n; n = n.parentElement) { const c = cor(getComputedStyle(n).backgroundColor); if (c[3]) camadas.push(c); if (c[3] === 1) break; } return camadas.reverse().reduce((b, c) => b.map((v, i) => v * (1 - c[3]) + c[i] * c[3]), [255, 255, 255]); };
  const nome = (e) => `${e.tagName.toLowerCase()}.${e.className || ""} "${(e.innerText || e.placeholder || e.getAttribute("aria-label") || "").trim().slice(0, 24)}"`;
  const fraco = new Set(), pequeno = [], semNome = [], cortado = [];
  for (const e of document.querySelectorAll("body *")) {
    if (!vis(e)) continue;
    const s = getComputedStyle(e);
    if ([...e.childNodes].some((n) => n.nodeType === 3 && n.data.trim()) && !e.closest(":disabled")) {
      const a = luz(cor(s.color)), b = luz(fundo(e)), r = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05), t = parseFloat(s.fontSize);
      if (r < (t >= 24 || (t >= 18.6 && s.fontWeight >= 700) ? 3 : 4.5)) fraco.add(`${nome(e)} ${r.toFixed(1)}`);
      if (t < 13) fraco.add(`${nome(e)} letra de ${t}px`);
    }
    if (e.matches("button,input,select,textarea,summary,a")) {
      const r = (e.closest("label") ?? e).getBoundingClientRect();
      if (r.height < 28 || r.width < 28) pequeno.push(`${nome(e)} ${Math.round(r.width)}x${Math.round(r.height)}`);
      if (!(e.innerText?.trim() || e.getAttribute("aria-label") || e.labels?.length)) semNome.push(nome(e));
    }
    if (e.scrollWidth > e.clientWidth + 2 && (s.overflowX !== "visible" || e.matches("button")) && !e.matches(".faixa ol, .faixa ul") && !e.closest("[aria-hidden]") && s.display !== "inline" && !e.matches("input,select,textarea,.some") && !(s.textOverflow === "ellipsis" && e.closest("[title]"))) cortado.push(nome(e));
  }
  const alturas = Object.fromEntries([...document.querySelectorAll("section")].map((s) => [s.getAttribute("aria-label") || s.className, `${s.scrollHeight} de ${s.clientHeight}`]));
  return JSON.stringify({ janela: `${innerWidth}x${innerHeight}`, estouraDeLado: document.documentElement.scrollWidth > innerWidth, fraco: [...fraco], pequeno, semNome, cortado, alturas }, null, 1);
})()
