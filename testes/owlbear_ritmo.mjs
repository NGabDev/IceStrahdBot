// O ritmo da janelinha do Owlbear: quando reler, quando parar e quando tentar de novo. Quem roda: test_owlbear_pagina.py.
import assert from "node:assert/strict";
import { acharCodigo, consultar, esperar, haQuanto, tamanho } from "../web/src/owlbear/ritmo.js";

const aberto = (mudou_ha = 3) => ({ situacao: "ok", falhas: 0, dados: { aberto: true, mudou_ha } });

// combate aberto e à vista: de cinco em cinco segundos
assert.equal(esperar(aberto(), true), 5000);
assert.equal(esperar(aberto(600), true), 5000);
// conversa comprida no meio da luta, ou luta que ainda não começou: olha mais devagar, mas não para
const fechado = { situacao: "ok", falhas: 0, dados: { aberto: false } }, HORA = 3600e3;
assert.equal(esperar(aberto(601), true), 20000);
assert.equal(esperar(aberto(5000), true, 2 * HORA), 20000);
assert.equal(esperar(fechado, true, HORA), 20000);
// o que gastaria o mês do banco grátis: escondida, duas horas sem sinal de vida ou código que não vale
assert.equal(esperar(aberto(), false), null);
assert.equal(esperar(aberto(9000), true, 2 * HORA + 1), null);
assert.equal(esperar(fechado, true, 2 * HORA + 1), null);
assert.equal(esperar(aberto(3), true, 3 * HORA), 5000); // alguém mexeu agora mesmo
assert.equal(esperar({ situacao: "codigo", falhas: 0, dados: null }, true), null);
// sem conexão: 5, 10, 20 e 60 segundos, e fica em 60
assert.deepEqual([1, 2, 3, 4, 5, 99].map((falhas) => esperar({ situacao: "falhou", falhas, dados: aberto().dados }, true)), [5000, 10000, 20000, 60000, 60000, 60000]);
assert.equal(esperar({ situacao: "falhou", falhas: 1, dados: null }, false), null);

// o que o servidor responde
const servidor = (status, corpo) => async () => ({ status, ok: status < 400, json: async () => { if (corpo === undefined) throw new SyntaxError("html"); return corpo; } });
assert.deepEqual(await consultar("c", servidor(200, { aberto: false })), { situacao: "ok", dados: { aberto: false } });
assert.deepEqual(await consultar("c", servidor(404, { erro: "x" })), { situacao: "codigo" });
for (const ruim of [servidor(503, {}), servidor(500, {}), servidor(200), servidor(200, null), servidor(200, { outra: "coisa" }), async () => { throw new TypeError("sem rede"); }])
  assert.deepEqual(await consultar("c", ruim), { situacao: "falhou" });
let pedido;
await consultar("1.a", async (url, opcoes) => { pedido = { url, ...opcoes }; return servidor(200, { aberto: false })(); });
assert.equal(pedido.url, "/api?sala=1.a");
assert.ok(pedido.signal instanceof AbortSignal && !pedido.method);

// colar com espaço, aspas ou a mensagem inteira do Discord também serve
const codigo = `1814083200.${"ab12".repeat(16)}`;
for (const colado of [codigo, `  ${codigo}\n`, `\`\`\`\n${codigo}\n\`\`\``, `Código da sala, vale até 27/06/2027:\n${codigo}\nNo Owlbear…`, `vale até 27/06/2027:${codigo}No Owlbear, abra` /* o campo de texto tira as quebras de linha */]) assert.equal(acharCodigo(colado), codigo);
for (const ruim of ["", "1814083200", codigo.slice(0, -1), codigo + "0", "ab12".repeat(16), undefined, null, 5, {}]) assert.equal(acharCodigo(ruim), "");

assert.deepEqual([0, 59, 60, 119, 3599, 3600, 7300].map(haQuanto), ["há 0 s", "há 59 s", "há 1 min", "há 1 min", "há 59 min", "há 1 h", "há 2 h"]);
// nome comprido encolhe, para caber na janelinha
assert.deepEqual(["Zé", "Barda Comprida", "Capitã da Guarda Velha", "x".repeat(60)].map(tamanho), ["g1", "g2", "g3", "g4"]);
assert.equal(tamanho("Desassossegadíssimo"), "g4"); // uma palavra só não tem onde quebrar
console.log("ritmo certo");
