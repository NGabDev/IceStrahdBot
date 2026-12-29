// Monta o combate pelo celular e pelo notebook, com grupo pronto, e confere o que aparece depois de encerrar. Precisa do Chrome e da mesa inventada:
//   npm run build --prefix web; python testes/extras/nuvem_local.py     (mostra o link)
//   node testes/extras/montar.mjs "<link>" <pasta das fotos>
import { abrir } from "./navegador.mjs";

const [link, pasta] = process.argv.slice(2);
const t = await abrir(link, pasta);
const { certo, clicar, texto, mandar } = t;
const topo = (seletor) => t.js(`document.querySelector(${JSON.stringify(seletor)})?.getBoundingClientRect().top ?? 9999`);
try {
  await t.tela(1366, 768);
  await mandar("grupo_guardar", { nome: "Emboscada", quais: "3 lobos, Capanga +2" });
  await t.tela(390, 844);
  await clicar("Visão geral", ".menu button");
  await clicar("Montar combate", ".chamada button");
  certo("um toque já monta", (await t.estado()).combate.aberto);
  certo("no celular, montar vem antes da ficha", await topo(".preparar") < await topo(".lado-ator"), `${await topo(".preparar")} e ${await topo(".lado-ator")}`);
  certo("e está à vista", await topo(".preparar") < 700, await topo(".preparar"));
  await t.fotografar("montar");
  await t.js(`(() => { const s = document.getElementById("grupo-pronto"); s.value = "Emboscada"; s.dispatchEvent(new Event("change", { bubbles: true })); })()`);
  await new Promise((ok) => setTimeout(ok, 900));
  certo("o grupo pronto entra por ali", (await t.estado()).combate.monstros.map((m) => m.nome).join() === "3 lobos,Capanga", (await t.estado()).combate.monstros.map((m) => m.nome).join());
  await t.fotografar("com_grupo");
  await clicar("Rolar iniciativa", ".preparar button");
  await t.tela(1366, 768);
  await mandar("jogador_editar", { personagem: "Aventureira Um", pv: 9 });
  await mandar("jogador_condicao", { personagem: "Aventureira Um", condicao: "frightened", nivel: 1 });
  await t.recarregar();
  await clicar("Aventureira Um", ".faixa .abre");
  certo("a tela diz que continua depois da luta", !(await texto("main")).includes("Vale só neste combate"));
  await mandar("combate_encerrar");
  await t.recarregar();
  await clicar("Combate", ".menu button");
  certo("depois da luta, a faixa mostra os PV de agora", /9\/38/.test(await texto(".faixa")), await texto(".faixa"));
  await clicar("Aventureira Um", ".faixa .abre");
  certo("e o painel de quem joga também, com a condição", /9\/38/.test(await texto(".lado-ator .topo")) && /amedrontad/i.test(await texto(".lado-ator .topo")), await texto(".lado-ator .topo"));
  await t.fotografar("encerrado");
  await clicar("Visão geral", ".menu button");
  certo("sem link de escrita, o botão do Ice5e não aparece", !(await texto("main")).includes("Mandar para o Ice5e"));
  await mandar("link_escrita", { personagem: "Aventureira Um", endereco: "https://sheet.ice5e.com/abcdefgh1234.json" }); // inventado: não clicar em mandar
  await t.recarregar();
  certo("com ele, aparece", (await texto(".para-ice")).includes("Mandar para o Ice5e"), await texto(".para-ice"));
  await t.fotografar("para_ice");
} finally { t.fechar(); }
console.log(t.falhas() ? `FALHAS: ${t.falhas()}` : "TUDO CERTO");
process.exit(t.falhas() ? 1 : 0);
