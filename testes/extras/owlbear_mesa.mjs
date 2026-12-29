// Clica no cantinho do Owlbear da Mesa (Sessão > Owlbear): fazer, copiar e trocar o código. Uso: node testes/extras/owlbear_mesa.mjs "<link>" <pasta>
import { abrir } from "./navegador.mjs";

const [link, pasta] = process.argv.slice(2);
const { js, certo, tela, texto, clicar, valor, fotografar, fechar, falhas } = await abrir(link, pasta);
await tela(1366, 768);
await clicar("Sessão");
await clicar("Owlbear");
certo("sem código, oferece fazer um", (await texto(".detalhe")).includes("Fazer o código"));
await clicar("Fazer o código");
const antes = await valor("o-codigo");
certo("código no formato certo", /^\d{10}\.[0-9a-f]{64}$/.test(antes), antes);
certo("link do manifesto", (await valor("o-link")) === new URL("/owlbear/manifest.json", link).href);
await js(`navigator.clipboard.writeText = async (t) => { window.copiado = t; }`);
await clicar("Copiar", ".copiar:has(#o-codigo) button");
certo("copia o código inteiro", (await js("window.copiado")) === antes && (await texto(".copiar:has(#o-codigo) .salvo")) === "Copiado");
await fotografar("mesa_owlbear");
await clicar("Trocar código");
certo("um clique não troca", (await valor("o-codigo")) === antes);
await clicar("Trocar?");
const depois = await valor("o-codigo");
certo("o segundo clique troca", /^\d{10}\./.test(depois) && depois !== antes, depois);
await tela(390, 844);
await fotografar("mesa_owlbear");
fechar();
console.log(falhas() ? `${falhas()} FALHAS` : "tudo certo");
process.exit(falhas() ? 1 : 0);
