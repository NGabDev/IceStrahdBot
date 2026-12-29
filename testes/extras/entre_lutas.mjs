// Encerra uma luta clicando e confere que ninguém curou sozinho; depois descansa e desfaz. Precisa do Chrome e da mesa inventada:
//   npm run build --prefix web; python testes/extras/nuvem_local.py     (mostra o link)
//   node testes/extras/entre_lutas.mjs "<link>" <pasta das fotos>
import { abrir } from "./navegador.mjs";

const [link, pasta] = process.argv.slice(2);
const t = await abrir(link, pasta);
const { certo, clicar, texto, mandar } = t;
const pvs = async () => (await t.estado()).combate.jogadores.map((j) => j.pv[0]).join();
const linha = (nome) => t.js(`[...document.querySelectorAll(".grupo-todo tbody tr")].find((l) => l.innerText.includes(${JSON.stringify(nome)})).innerText.replace(/\\s+/g, " ")`);
try {
  await t.tela(1366, 768);
  await mandar("combate_montar");
  await mandar("monstro_adicionar", { quais: "3 lobos" });
  await mandar("combate_rolar");
  await mandar("combate_vez", { passo: 1 });
  await mandar("jogador_editar", { personagem: "Aventureira Um", pv: 9 });
  await mandar("jogador_editar", { personagem: "Zé", pv: 0 });
  await mandar("jogador_condicao", { personagem: "Aventureira Um", condicao: "poisoned", nivel: 1 });
  await t.js(`location.hash = "combate"`);
  await t.recarregar();
  await clicar("Encerrar combate");
  await clicar("Acabou mesmo?");
  certo("a luta acabou", !(await t.estado()).combate.aberto);
  certo("ninguém curou sozinho", (await pvs()).startsWith("9,") && (await pvs()).endsWith(",0"), await pvs());
  await clicar("Visão geral", ".menu button");
  certo("a Visão geral mostra os PV de agora e a condição", /9\s*\/\s*38/.test(await linha("Aventureira Um")) && /envenenad/i.test(await linha("Aventureira Um")), await linha("Aventureira Um"));
  certo("e lembra de passar para o Ice5e", (await texto("main")).includes("PV 9 de 38"));
  certo("quem está com 0 PV fica fora do descanso", (await texto(".descanso")).includes("Zé"), await texto(".descanso"));
  await t.fotografar("depois_da_luta");
  await t.tela(390, 844);
  await t.js(`document.querySelector(".descanso").scrollIntoView({ block: "center" })`);
  await t.fotografar("depois_da_luta");
  await t.tela(1366, 768);
  await clicar("Descanso longo", ".descanso button");
  certo("um toque só não descansa", (await pvs()).startsWith("9,"), await pvs());
  await clicar("Descansar os 3?", ".descanso button");
  certo("o segundo descansa", await pvs() === "38,38,38,0", await pvs());
  await t.fotografar("descansou");
  await clicar("Desfazer", ".descanso button");
  certo("Desfazer volta o descanso", (await pvs()).startsWith("9,"), await pvs());
  await clicar("Desfazer", ".descanso button");
  const c = (await t.estado()).combate;
  certo("e mais um traz a luta de volta", c.aberto && c.rodada === 1 && c.monstros.length === 1 && c.jogadores[0].pv[0] === 9, JSON.stringify(c).slice(0, 200));
} finally { t.fechar(); }
console.log(t.falhas() ? `FALHAS: ${t.falhas()}` : "TUDO CERTO");
process.exit(t.falhas() ? 1 : 0);
