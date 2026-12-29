// Joga pedaços de uma luta clicando na tela e confere o que o Mestre não pode perder. Precisa do Chrome e da mesa inventada:
//   npm run build --prefix web; python testes/extras/nuvem_local.py     (mostra o link)
//   node testes/extras/luta.mjs "<link>" <pasta das fotos> [só estas partes: pendente ...]
import { abrir, pausa } from "./navegador.mjs";

const [link, pasta, ...so] = process.argv.slice(2);
const t = await abrir(link, pasta);
const { certo, clicar, texto, mandar } = t;
const LOBOS = "m:3 lobos", BARDA = "j:barda de nome comprido", UM = "j:aventureira um";
/** Uma luta nova, já na vez de quem se pede. A CA dos lobos é 0: só o 1 natural erra. */
const comecar = async (vez, monstros = "3 lobos, Vulto = espectro") => {
  await mandar("combate_encerrar").catch(() => {});
  await mandar("combate_montar");
  await mandar("monstro_adicionar", { quais: monstros });
  await mandar("combate_rolar");
  if (monstros.includes("3 lobos")) await mandar("monstro_editar", { qual: "3 lobos", ca: 0 });
  await mandar("combate_vez", { passo: 1 });
  await mandar("combate_vez", { para: vez });
  await t.js(`location.hash = "combate"`);
  await t.recarregar();
};
const mirar = (nome) => clicar(nome, ".faixa .abre");
const daMagia = async (nome, botao) => { await t.js(`[...document.querySelectorAll(".magia")].find((a) => a.querySelector("h4").textContent === "${nome}").querySelector("${botao}").click()`); await pausa(800); };
const pvDosLobos = async () => (await t.estado()).combate.monstros.find((m) => m.nome === "3 lobos").pv.join();

const PARTES = {
  async rapido() { // o grupo inteiro ataca de uma vez, em quem estiver marcado, e um Desfazer volta todos
    await t.tela(1366, 768);
    await comecar(LOBOS);
    const vidas = async () => (await t.estado()).combate.jogadores.map((j) => j.pv[0]).join();
    const cheios = await vidas();
    certo("começa como sempre foi: um de cada vez", !await texto(".rapido") && !await t.js(`document.querySelector(".golpes button").disabled`));
    await clicar("Todos", ".lado-ator .grupo button");
    certo("sem alvo marcado, não ataca", await t.js(`document.querySelector(".golpes button").disabled`) && (await texto(".rapido")).includes("Marque ao menos um alvo"), await texto(".rapido"));
    await clicar("Zé", ".rapido button"); await clicar("Aventureira Um", ".rapido button"); await clicar("Médio", ".rapido button");
    certo("o ataque continua à vista", await t.aVista(".golpes button"));
    await t.fotografar("rapido_marcar");
    for (let i = 0; i < 8 && await vidas() === cheios; i++) await clicar("Mordida", ".golpes button"); // com azar, todos erram
    const dito = await texto(".saiu"), feridos = await vidas();
    certo("diz por alvo quantos acertaram e o dano", /\d de \d acert(ou|aram)/.test(dito) && /\d+ de perfuração/.test(dito) && !dito.includes("contra CA"), dito);
    certo("só os marcados apanham", feridos !== cheios && feridos.split(",").slice(1, 3).join() === cheios.split(",").slice(1, 3).join(), feridos);
    certo("o resultado aparece sem rolar a tela", await t.aVista(".saiu"));
    await t.fotografar("rapido_saiu");
    await t.js(`document.querySelector(".saiu summary").click()`); await pausa(300);
    certo("os dados abrem com um toque", (await texto(".saiu")).includes("contra CA"), await texto(".saiu"));
    await clicar("Desfazer", ".turno button");
    certo("um Desfazer volta todos, e o resultado some", await vidas() === cheios && !await texto(".saiu") && !(await t.estado()).combate.desfazer, await vidas());
    await clicar("1º", '.rapido [aria-label="Atacam"] button'); await clicar("Mordida", ".golpes button");
    certo("quem fica de fora não ataca", !(await t.js(`document.querySelector(".saiu").textContent`)).includes("1º em"), await texto(".saiu"));
    await t.js(`document.querySelector(".rapido summary").click()`); await clicar("Vulto", ".rapido button");
    certo("alvo com defesa pergunta de onde veio o golpe", await t.js(`!!document.getElementById("r-origem")`));
    await clicar("2º", '[aria-label="Quem ataca"] button'); await clicar("Mordida", ".golpes button");
    certo("um de cada vez continua igual", /Acertou|Errou|1 natural|Crítico|Em quem/.test(await texto(".duelo")) && !await texto(".rapido"), await texto(".duelo"));
    await clicar("Próximo turno", ".turno button"); await mandar("combate_vez", { para: LOBOS }); await t.recarregar();
    await t.tela(390, 844); await clicar("Todos", ".lado-ator .grupo button"); await clicar("Zé", ".rapido button"); await clicar("Barda", ".rapido button");
    await t.js(`document.querySelector(".rapido").scrollIntoView()`); await pausa(300); await t.fotografar("rapido_marcar");
    await clicar("Mordida", ".golpes button");
    certo("no celular o resultado aparece sozinho", await t.aVista(".saiu p"), await texto(".saiu"));
    await t.fotografar("rapido_saiu");
  },
  async perigo() { // montar a luta mostra o quanto ela é perigosa, e a conta só abre com um toque
    await t.tela(1366, 768);
    await mandar("combate_encerrar").catch(() => {}); await mandar("combate_montar");
    await t.js(`location.hash = "combate"`); await t.recarregar();
    certo("sem monstro, nenhum aviso", !await texto(".perigo"));
    const por = async (quais) => { await t.por("monstros", quais); await clicar("Adicionar", ".preparar button"); };
    await por("lobo");
    const leve = await texto(".perigo summary");
    await por("Vulto = dragão vermelho jovem");
    certo("um dragão muda o aviso para mortal", leve && leve !== await texto(".perigo summary") && (await texto(".perigo summary")).includes("mortal"), `${leve} / ${await texto(".perigo summary")}`);
    certo("e não proíbe rolar", await t.js(`![...document.querySelectorAll(".preparar .grande")].at(-1).disabled`));
    const aberta = () => t.js(`document.querySelector(".perigo .md").checkVisibility()`);
    const antes = await aberta();
    await t.js(`document.querySelector(".perigo summary").click()`); await pausa(300);
    certo("a conta abre com um toque", !antes && await aberta() && (await texto(".perigo .md")).includes("Vulto"), await texto(".perigo"));
    await por("Capanga +2");
    certo("quem não tem XP é dito pelo nome", (await texto(".perigo")).includes("pelo menos mortal") && (await texto(".perigo .md")).includes("Capanga: sem XP"), await texto(".perigo"));
    for (const [largura, altura] of [[1366, 768], [390, 844]]) {
      await t.tela(largura, altura); await t.js(`document.querySelector(".perigo").scrollIntoView({ block: "center" })`); await pausa(300);
      await t.fotografar("perigo");
    }
  },
  async duracao() { // cego por 1 rodada: conta, avisa e só sai com o Mestre
    await t.tela(1366, 768); await comecar(BARDA); await mirar("Vulto");
    await t.por("d-cond", "blinded"); await t.por("d-rodadas", "1");
    await t.fotografar("duracao_por");
    await clicar("Pôr condição", ".lado-alvo button");
    certo("a marca diz quanto falta", (await texto(".lado-alvo .marcas")).includes("1 rodada"), await texto(".lado-alvo"));
    for (let i = 0; i < 6; i++) await clicar("Próximo turno", ".turno button");
    certo("na mesma vez, uma rodada depois, avisa com os botões à vista", (await texto(".vencidas")).includes("Vulto") && await t.aVista(".vencidas button"), await texto(".lado-ator"));
    await t.fotografar("duracao_acabou");
    await clicar("Tirar", ".vencidas button");
    certo("Tirar resolve", !await texto(".vencidas") && !(await t.estado()).combate.monstros.find((m) => m.nome === "Vulto").marcas.some(Boolean));
  },
  async iniciativa() { // dado de verdade: o Mestre escreve o total de quem rolou, e a Mesa rola o resto
    await t.tela(1366, 768);
    await mandar("combate_encerrar").catch(() => {}); await mandar("combate_montar"); await mandar("monstro_adicionar", { quais: "3 lobos, Vulto = espectro" });
    await t.js(`location.hash = "combate"`); await t.recarregar();
    const escrever = async (rotulo, v) => { await t.js(`(() => { const i = document.querySelector('[aria-label="Iniciativa de ${rotulo}"]'); i.focus(); Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(i, "${v}"); i.dispatchEvent(new Event("input", { bubbles: true })); })()`); await t.js(`document.querySelector('[aria-label="Iniciativa de ${rotulo}"]').dispatchEvent(new FocusEvent("focusout", { bubbles: true }))`); await pausa(700); };
    await escrever("Zé", 27); await escrever("Vulto", -5);
    await t.fotografar("iniciativa");
    await clicar("Rolar iniciativa", ".preparar button");
    const c = (await t.estado()).combate;
    certo("quem escreveu 27 abre a ordem e quem tem -5 fecha", c.ordem[0] === "j:ze" && c.ordem.at(-1) === "m:Vulto" && c.jogadores.every((j) => j.total !== null), c.ordem.join());
    await t.tela(390, 844); await clicar("Monstros e jogadores", ".mais").catch(() => t.js(`document.querySelector(".mais").click()`)); await pausa(400);
    await t.fotografar("iniciativa_celular");
  },
  async concentra() { // conjurou, apanhou, faltou o teste: a Mesa lembra
    await t.tela(1366, 768);
    await comecar(BARDA);
    await clicar("Magias", ".abas button");
    await daMagia("Bênção", ".botoes button");
    const marca = async () => (await t.estado()).combate.jogadores.find((j) => j.nome.startsWith("Barda")).concentra;
    certo("ao conjurar, a marca aparece em quem conjurou", (await texto(".lado-ator .termina")).includes("Bênção") && await t.aVista(".lado-ator .termina"), await texto(".lado-ator"));
    certo("e na faixa", (await texto(".faixa .vez")).includes("concentra: Bênção"), await texto(".faixa .vez"));
    await t.fotografar("concentra");
    await mandar("jogador_dano", { personagem: "Barda de Nome Comprido", partes: [{ quanto: "24", tipo: "fogo" }] });
    await mandar("combate_vez", { para: LOBOS }); await t.recarregar(); await mirar("Barda de Nome Comprido");
    certo("depois do dano, o alvo mostra a CD certa, à vista", (await texto(".lado-alvo .concentra")).includes("CD 12") && await t.aVista(".lado-alvo .concentra button"), await texto(".lado-alvo"));
    await t.fotografar("concentra_teste");
    await clicar("Passou", ".concentra button");
    certo("Passou mantém a magia e limpa o teste", (await marca())?.cds.length === 0, JSON.stringify(await marca()));
    await mandar("jogador_dano", { personagem: "Barda de Nome Comprido", partes: [{ quanto: "2", tipo: "" }] }); await t.recarregar(); await mirar("Barda de Nome Comprido");
    await clicar("Rolar", ".concentra button");
    const m = await marca(); certo("Rolar resolve sozinho", m === null || m.cds.length === 0, JSON.stringify(m));
    await t.tela(390, 844); await comecar(BARDA); await clicar("Magias", ".abas button"); await daMagia("Bênção", ".botoes button");
    await mandar("jogador_dano", { personagem: "Barda de Nome Comprido", partes: [{ quanto: "2", tipo: "" }] }); await t.recarregar();
    await t.js(`document.querySelector(".concentra").scrollIntoView({ block: "center" })`); await t.fotografar("concentra_celular");
    certo("no celular cabe na largura", await t.js(`document.documentElement.scrollWidth <= innerWidth && [...document.querySelectorAll(".concentra button")].every((b) => b.getBoundingClientRect().right <= innerWidth)`));
    await clicar("Passou", ".concentra button"); // fica concentrada: as medidas dos ataques, mais abaixo, valem também com a etiqueta
  },
  async area() { // Mãos Flamejantes em 4 alvos: poucos cliques, cada um com o seu teste, e um Desfazer só
    await t.tela(1366, 768);
    await comecar(BARDA);
    await clicar("Magias", ".abas button");
    await daMagia("Mãos Flamejantes", ".botoes button");
    certo("não pergunta em quem: já mostra a lista", (await texto(".atinge")).includes("Marque quem foi atingido"), await texto(".lado-alvo, .palco"));
    await clicar("Rolar os testes de 3 lobos", ".atinge button");
    await clicar("Rolar o teste de Vulto", ".atinge button");
    certo("cada um com o total que tirou", (await t.js(`document.querySelectorAll(".area-alvos .nome b").length`)) === 4, await texto(".atinge"));
    certo("e o Aplicar à vista sem rolar", await t.aVista(".fecha .cheio"));
    await t.fotografar("area");
    await clicar("Aplicar em 4", ".atinge button");
    certo("três cliques ferem os quatro", !(await pvDosLobos()).includes("11"), await pvDosLobos());
    await clicar("Desfazer", ".turno button");
    certo("um Desfazer volta todos", await pvDosLobos() === "11,11,11", await pvDosLobos());
    await t.tela(390, 844);
    await t.js(`document.querySelector(".atinge").scrollIntoView()`);
    await t.fotografar("area");
  },
  async pendente() { // abrir a ficha do alvo e voltar não perde o dano que falta aplicar
    await t.tela(1366, 768);
    await comecar(BARDA);
    await mandar("monstro_editar", { qual: "3 lobos", pv: [1, 11, 11] }); // o 1º cai no golpe, e a tela não pode pular para o 2º
    await clicar("Magias", ".abas button");
    await daMagia("Mãos Flamejantes", ".botoes button");
    await mirar("3 lobos");
    const antes = await texto(".golpe");
    await clicar("Ver ficha", ".lado-alvo button");
    certo("a ficha do alvo abre sem trocar quem age", (await texto(".lado-alvo")).includes("DES 15") && (await texto(".lado-ator h2")).startsWith("Barda"), await texto(".lado-alvo"));
    certo("com o dano ainda à mão", await texto(".golpe") === antes && await t.aVista(".golpe button"), await texto(".golpe"));
    await t.fotografar("ficha_do_alvo");
    await clicar("Fechar ficha", ".lado-alvo button");
    await clicar("Abrir ficha e agir", ".lado-alvo button");
    await mirar("Barda");
    await clicar("Abrir ficha e agir", ".lado-alvo button");
    certo("volta na aba em que estava", await texto(".lado-ator .abas [aria-current=true]") === "Magias");
    await mirar("3 lobos");
    certo("e o dano continua lá", await texto(".golpe") === antes, await texto(".golpe"));
    await clicar("Falhou", '[aria-label="3 lobos (1º)"] button');
    await clicar("Aplicar em 1", ".golpe button");
    certo("dá para aplicar", await pvDosLobos() === "0,11,11", await pvDosLobos());
    await clicar("Visão geral", ".menu button");
    await clicar("Combate", ".menu button");
    certo("quem já recebeu não recebe de novo", (await texto(".golpe")).includes("Feito: dano em 1 alvo"), await texto(".golpe"));
    await clicar("Desfazer", ".turno button");
    certo("desfazer devolve o botão de aplicar", (await texto(".golpe")).includes("Falhou"), await texto(".golpe"));
    await clicar("Próximo turno", ".turno button");
    certo("no turno seguinte o quadro some", !await texto(".golpe"), await texto(".golpe"));
    await comecar(UM);
    await mirar("3 lobos");
    for (let i = 0; i < 5 && !(await texto(".golpe")).includes("Aplicar"); i++) await clicar("", ".golpes button");
    await clicar("Aplicar", ".golpe button");
    certo("um ataque só, aplicado, sai da frente", !await texto(".golpe"));
    await clicar("Desfazer", ".turno button");
    certo("e volta se for desfeito", (await texto(".golpe")).includes("Aplicar") && await pvDosLobos() === "11,11,11", await texto(".golpe"));
  },
  async ataques() { // no notebook e no tablet deitado, o primeiro ataque aparece inteiro sem rolar
    const DRAGAO = "m:dragão vermelho jovem";
    for (const [vez, caso] of [[BARDA, "jogador"], [DRAGAO, "monstro"], [LOBOS, "grupo"], [BARDA, "condicoes"]]) {
      await comecar(vez, "3 lobos, dragão vermelho jovem, Vulto = espectro, vampiro");
      if (caso === "condicoes") { // o aviso do que pesa no ataque também ocupa lugar
        await mandar("jogador_condicao", { personagem: "Barda de Nome Comprido", condicao: "poisoned", nivel: 1 });
        await mandar("monstro_condicao", { qual: "3 lobos", quem: 0, condicao: "prone", nivel: 1 });
        await t.recarregar();
      }
      for (const [largura, altura] of [[1366, 650], [1366, 768], [1024, 768]]) {
        await t.tela(largura, altura);
        certo(`${largura}x${altura}, ${caso}: o primeiro ataque aparece inteiro`, await t.aVista(".golpes button"));
        if (caso === "condicoes") { if (await texto(".lado-alvo h2") !== "3 lobos") await mirar("3 lobos"); certo("mesmo com o aviso das condições", await t.aVista(".golpes button") && await t.aVista(".pesa")); }
        await t.fotografar(`ataques_${caso}`);
      }
    }
    await t.tela(1024, 768);
    for (const [aba, tem] of [["Itens", "#filtro"], ["Conferência", ".md"], ["Ajustes", "#arquivo"]]) {
      await clicar("Mais", ".abas button");
      await clicar(aba, ".abas button");
      certo(`${aba} continua a dois cliques`, await t.js(`!!document.querySelector(".lado-ator ${tem}")`));
    }
    await t.fotografar("mais");
  },

  async cura() { // a cura não mira o inimigo que sobrou do turno anterior
    await t.tela(1366, 768);
    await comecar(BARDA);
    await mandar("jogador_editar", { personagem: "Aventureira Um", pv: 3 });
    await mirar("Vulto");
    await clicar("Magias", ".abas button");
    await daMagia("Curar Ferimentos", ".botoes button");
    const lado = await texto(".lado-alvo");
    certo("nenhum botão cura o inimigo", !lado.includes("Vulto") && !await t.js(`!!document.querySelector(".golpe button")`), lado);
    await t.fotografar("cura_em_quem");
    await clicar("Aventureira Um", ".duelo button");
    const pv = (await t.estado()).combate.jogadores.find((j) => j.nome === "Aventureira Um").pv[0];
    certo("um clique no aliado cura", pv > 3 && (await texto(".duelo")).includes("curado"), `${pv} ${await texto(".duelo")}`);
    await mirar("Vulto");
    certo("um monstro aliado ainda pode ser curado, se for escolhido depois", (await texto(".golpe")).includes("Curar"), await texto(".golpe"));
    await clicar("Dispensar", ".duelo button");
    await mirar("Zé");
    await daMagia("Curar Ferimentos", ".botoes button");
    certo("aliado já escolhido continua escolhido", (await texto(".golpe")).includes("Em Zé"), await texto(".golpe"));
  },

  async numeros() { // na luta, nenhuma aba mostra PV ou espaços diferentes do topo
    await t.tela(1366, 768);
    await comecar(BARDA);
    await mandar("jogador_editar", { personagem: "Barda de Nome Comprido", pv: 7 });
    await mandar("espacos", { personagem: "Barda de Nome Comprido", nivel: 1, restam: 1 });
    await t.recarregar();
    const max = (await t.estado()).combate.jogadores.find((j) => j.nome.startsWith("Barda")).pv[1];
    const confere = async (onde, o_que) => { const lido = await texto(onde); certo(o_que, lido.includes(`PV 7/${max}`) && !lido.includes(`PV ${max}/${max}`) && lido.includes("1º: 1 de 4") && lido.includes("2º: 2 de 2"), lido.slice(0, 400)); };
    await clicar("Ficha", ".lado-ator .abas button");
    await confere(".lado-ator .campos", "aba Ficha de quem age");
    await t.fotografar("numeros");
    await mandar("combate_vez", { para: UM }); await t.recarregar();
    await mirar("Barda"); await clicar("Ver ficha", ".lado-alvo button");
    await confere(".lado-alvo .campos", "ficha do alvo");
    await clicar("Fichas", ".menu button"); await clicar("Barda", ".lista button"); await clicar("Ficha", ".detalhe .abas button");
    await confere(".detalhe .campos", "área Fichas");
    await clicar("Visão geral", ".menu button");
    const linha = await t.js(`[...document.querySelectorAll(".grupo-todo tbody tr")].find((l) => l.innerText.includes("Barda")).innerText.replace(/\\s+/g, " ")`);
    certo("Visão geral", linha.includes(`7/${max}`) && linha.includes("1º: 1 de 4"), linha);
  },

  async celular() { // depois de rolar, o resultado está na tela, e dá para desfazer
    await t.tela(390, 844);
    await comecar(UM);
    await mandar("monstro_editar", { qual: "3 lobos", pv: [200, 200, 200], pv_maximo: 200 });
    await t.recarregar();
    const descer = (onde) => t.js(`document.querySelector("${onde}").scrollIntoView({ block: "center" })`).then(() => pausa(200));
    await mirar("3 lobos");
    certo("mirar não tira a faixa da tela", await t.aVista(".faixa .carta.vez .nome"));
    await t.fotografar("celular_mirou");
    for (let i = 0; i < 6; i++) { await descer(".golpes button"); await clicar("", ".golpes button"); if ((await texto(".golpe")).includes("Aplicar")) break; }
    certo("Acertou ou Errou aparece sem rolar", await t.aVista(".golpe strong"));
    certo("com o Aplicar", await t.aVista(".golpe button"));
    await t.fotografar("celular_rolou");
    await clicar("Aplicar", ".golpe button");
    const ferido = await pvDosLobos();
    certo("existe Desfazer", ferido !== "200,200,200" && await t.aVista(`.turno [title^="Desfazer"]`), ferido);
    await t.fotografar("celular_aplicou");
    await clicar("Desfazer", ".turno button");
    certo("e ele desfaz", await pvDosLobos() === "200,200,200", await pvDosLobos());
    await clicar("Próximo turno", ".turno button"); await pausa(600);
    certo("no turno seguinte, a faixa volta à tela", await t.aVista(".faixa .carta.vez .nome"));
    await comecar(BARDA);
    await clicar("Magias", ".abas button");
    await daMagia("Mãos Flamejantes", ".botoes button");
    certo("sem alvo, os inimigos aparecem ali mesmo", await t.aVista(".duelo .area-alvos .rola"), await texto(".duelo"));
    await t.fotografar("celular_sem_alvo");
    await clicar("Rolar os testes de 3 lobos", ".duelo button");
    certo("um toque rola os três e deixa o Aplicar à vista", await t.aVista(".fecha .cheio"), await texto(".golpe"));
  },

  async digitado() { // o que estava digitado continua lá depois de trocar de área, de alvo ou de quem age
    await t.tela(1366, 768);
    await comecar(UM);
    await mirar("Vulto");
    const sair = async (area) => { await clicar(area === "Sessão" ? "Fichas" : "Sessão", ".menu button"); await clicar(area, ".menu button"); await pausa(500); };
    const confere = async (o_que, campos) => { const veio = {}; for (const id of Object.keys(campos)) veio[id] = await t.valor(id); certo(o_que, JSON.stringify(veio) === JSON.stringify(campos), JSON.stringify(veio)); };
    const encher = async (campos) => { for (const [id, v] of Object.entries(campos)) await t.por(id, v); };
    const luta = { "d-quanto": "9", "d-tipo": "fogo", "d-cond": "blinded", extra: "1d4" };
    await encher(luta);
    await clicar("Vantagem", ".lado-ator .grupo button");
    await sair("Combate");
    await confere("dano, tipo, condição e o que somar", luta);
    certo("a vantagem marcada", await t.js(`[...document.querySelectorAll(".lado-ator .grupo [aria-pressed=true]")].some((b) => b.innerText === "Vantagem")`));
    await mirar("Zé");
    await confere("outro alvo começa limpo", { "d-quanto": "", "d-tipo": "", "d-cond": "" });
    await mirar("Vulto");
    await confere("voltar ao alvo traz o que era dele", { "d-quanto": "9", "d-tipo": "fogo" });
    await clicar("Monstros e jogadores", ".faixa button");
    await encher({ monstros: "4 goblins" });
    await sair("Combate");
    await confere("quem ia entrar na luta", { monstros: "4 goblins" });
    await clicar("Monstros e jogadores", ".faixa button");
    await clicar("Regras", "header button");
    await encher({ busca: "agar" });
    await sair("Combate");
    await confere("a busca do livro", { busca: "agar" });
    await clicar("Fechar", ".registro button");

    await clicar("Monstros", ".menu button"); await pausa(500);
    await encher({ "gr-nome": "Emboscada", "gr-quais": "3 lobos" });
    await sair("Monstros");
    await confere("o grupo pela metade", { "gr-nome": "Emboscada", "gr-quais": "3 lobos" });
    await clicar("Criar monstro");
    await encher({ "g-nome": "Colher Voadora", "g-texto": "pela metade" });
    await sair("Monstros");
    await confere("o monstro pela metade", { "g-nome": "Colher Voadora", "g-texto": "pela metade" });
    await clicar("Cancelar"); await clicar("Criar monstro");
    certo("cancelar joga fora", await t.valor("g-nome") === "" && (await t.valor("g-texto")).includes("**CA:**"), await t.valor("g-nome"));
    await clicar("Cancelar");

    await clicar("Sessão", ".menu button"); await clicar("Nova sessão");
    await encher({ "l-novo": "trazer o mapa", "s-notas": "a ponte caiu" });
    await sair("Sessão");
    await confere("lembrete e anotações", { "l-novo": "trazer o mapa", "s-notas": "a ponte caiu" });
    await pausa(1500);
    const guardado = await t.js(`fetch("/api?rota=sessoes").then((r) => r.json()).then((d) => d.sessoes.at(-1).notas)`);
    certo("e as anotações foram gravadas", guardado === "a ponte caiu", guardado);
    await clicar("Itens", ".detalhe .abas button");
    await encher({ "i-novo": "corda" });
    await sair("Sessão");
    await confere("o item pela metade, na mesma aba", { "i-novo": "corda" });

    await clicar("Combate", ".menu button");
    await clicar("Encerrar", ".fim"); await pausa(300); await clicar("Acabou", ".fim"); await pausa(500);
    await clicar("Montar combate"); await mandar("monstro_adicionar", { quais: "Vulto = espectro" });
    await clicar("Rolar iniciativa", ".preparar button"); await clicar("Começar o combate"); await mandar("combate_vez", { para: UM });
    await t.js(`dispatchEvent(new Event("visibilitychange"))`); await pausa(500);
    await mirar("Vulto");
    await confere("a luta seguinte não herda nada", { "d-quanto": "", "d-tipo": "" });

    await mandar("combate_vez", { para: BARDA }); await t.recarregar();
    await clicar("Magias", ".abas button"); await clicar("Vantagem", ".lado-ator .grupo button");
    await sair("Combate");
    certo("a vantagem da aba Magias", await t.js(`[...document.querySelectorAll(".lado-ator .grupo [aria-pressed=true]")].some((b) => b.innerText === "Vantagem")`), await texto(".lado-ator .abas"));
  },

  async somar() { // o que se soma no dano sai depois de um acerto, a não ser que se mande manter
    await t.tela(1366, 768);
    await comecar(UM);
    await mandar("monstro_editar", { qual: "3 lobos", pv: [900, 900, 900], pv_maximo: 900 });
    await t.recarregar();
    const acertar = async () => { for (let i = 0; i < 6; i++) { await clicar("", ".golpes button"); if (!(await texto(".golpe")).includes("1 natural")) return; } };
    await mirar("Vulto"); await mandar("monstro_editar", { qual: "Vulto", ca: 99 }); await t.recarregar(); await mirar("Vulto");
    await t.por("dano-extra", "3d6");
    certo("o botão diz o que vai somar", (await texto(".golpes button")).includes("+ 3d6"), await texto(".golpes button"));
    for (let i = 0; i < 6; i++) { await t.por("dano-extra", "3d6"); await clicar("", ".golpes button"); if ((await texto(".golpe")).includes("Errou")) break; } // 20 natural acerta até CA 99
    certo("errou: o 3d6 continua para o próximo", await t.valor("dano-extra") === "3d6", await texto(".golpe"));
    await mirar("3 lobos"); await acertar();
    certo("acertou: o 3d6 sai", await t.valor("dano-extra") === "" && !(await texto(".golpes button")).includes("3d6"), await t.valor("dano-extra"));
    await t.por("dano-extra", "2"); await clicar("Manter", ".lado-ator label"); await acertar();
    certo("com Manter, fica", await t.valor("dano-extra") === "2", await t.valor("dano-extra"));
    await t.fotografar("manter");
    for (let i = 0; i < 9; i++) { await clicar("Próximo turno", ".turno button"); if ((await texto(".lado-ator h2")) === "Aventureira Um") break; }
    certo("até no turno seguinte de quem é", await t.valor("dano-extra") === "2" && await texto(".lado-ator h2") === "Aventureira Um", await t.valor("dano-extra"));
    await clicar("Manter", ".lado-ator label"); await acertar();
    certo("sem Manter, sai de novo", await t.valor("dano-extra") === "", await t.valor("dano-extra"));
  },

  async tipo() { // o tipo de dano fica lembrado no turno, e a barra diz por que entrou menos
    await t.tela(1366, 768);
    await comecar(UM);
    await mirar("3 lobos");
    await t.por("d-quanto", "5"); await t.por("d-tipo", "fogo"); await clicar("Dar dano", ".lado-alvo button");
    await clicar("2º", ".alvos button");
    certo("o 2º lobo já vem com fogo", await t.valor("d-tipo") === "fogo", await t.valor("d-tipo"));
    await t.por("d-quanto", "4"); await clicar("Dar dano", ".lado-alvo button");
    certo("e apanha de fogo", (await texto(".placar")).includes("4 de fogo") || await pvDosLobos() === "6,7,11", await texto(".placar"));
    await mirar("Vulto");
    await t.por("d-quanto", "8"); await t.por("d-tipo", "corte"); await clicar("Dar dano", ".lado-alvo button");
    certo("resistência na barra", (await texto(".placar")).includes("8 de corte, metade por resistência"), await texto(".placar"));
    await t.fotografar("por_que");
    await t.por("d-quanto", "8"); await t.por("d-tipo", "veneno"); await clicar("Dar dano", ".lado-alvo button");
    certo("imunidade na barra", (await texto(".placar")).includes("8 de veneno, imune"), await texto(".placar"));
    await t.por("d-quanto", "1"); await t.por("d-tipo", ""); await clicar("Dar dano", ".lado-alvo button");
    certo("sem tipo, avisa que a defesa não contou", (await texto(".placar")).includes("sem tipo"), await texto(".placar"));
    await clicar("Próximo turno", ".turno button");
    if (!await t.valor("d-tipo") && await t.valor("d-tipo") !== "") await mirar("Vulto");
    certo("no turno seguinte, volta para sem tipo", await t.valor("d-tipo") === "", await t.valor("d-tipo"));
  },

  async descricao() { // o mouse em cima do ataque mostra a frase da ficha, sem rolar nada
    const cabe = () => t.js(`(() => { const r = document.querySelector(".descricao").getBoundingClientRect(); return r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight; })()`);
    const tapa = () => t.js(`(() => { const d = document.querySelector(".descricao").getBoundingClientRect(), b = document.querySelector(".golpes button").getBoundingClientRect(); return d.left < b.right && d.right > b.left && d.top < b.bottom && d.bottom > b.top; })()`);
    for (const [largura, altura] of [[1366, 768], [1024, 768], [1920, 1080]]) {
      await t.tela(largura, altura); await t.passar(); await comecar(LOBOS, "3 lobos, dragão vermelho jovem");
      const antes = JSON.stringify((await t.estado()).combate);
      certo("sem o mouse, nada aparece", !await texto(".descricao"));
      await t.passar(".golpes button");
      const dito = await texto(".descricao");
      certo("lobo: alcance, dano e o que acontece se acertar", /alcance/.test(dito) && /2d4/.test(dito) && /CD 11/.test(dito), dito);
      certo("cabe na tela e não tapa o ataque", await cabe() && !await tapa());
      certo("não rolou nada", JSON.stringify((await t.estado()).combate) === antes);
      await t.fotografar("descricao");
      await t.tecla("Escape"); certo("Esc esconde", !await texto(".descricao"));
      await t.passar(); await t.passar(".golpes button"); certo("volta ao passar de novo", !!await texto(".descricao"));
      await t.passar(); certo("some quando o mouse sai", !await texto(".descricao"));
    }
    await t.tela(1366, 768);
    await clicar("Todos", ".lado-ator .grupo button"); await t.js(`document.querySelector(".golpes button").scrollIntoView({ block: "center" })`); await pausa(300); await t.passar(".golpes button");
    certo("aparece também com o ataque travado, sem alvo marcado", /alcance/.test(await texto(".descricao")), await texto(".descricao"));
    await t.passar(); await clicar("1º", '[aria-label="Quem ataca"] button'); await t.passar(".golpes button");
    await clicar("Mordida", ".golpes button"); certo("ao atacar ela sai da frente do resultado", !await texto(".descricao"));
    await t.passar(); await mandar("combate_vez", { para: "m:dragão vermelho jovem" }); await t.recarregar(); await t.passar(".golpes.acoes button");
    certo("sopro também", /CD \d+/.test(await texto(".descricao")) && await cabe(), await texto(".descricao")); await t.fotografar("descricao_sopro");
    await t.passar(); await mandar("combate_vez", { para: BARDA }); await t.recarregar();
    await t.passar(".golpes button", 1); certo("arma do jogador explica a propriedade", /Versátil/.test(await texto(".descricao")) && await cabe(), await texto(".descricao")); await t.fotografar("descricao_jogador");
    await t.passar(); await t.js(`document.querySelector(".abas button").focus()`);
    for (let i = 0; i < 25 && !await t.js(`document.activeElement.matches(".explicado button")`); i++) await t.tecla("Tab");
    certo("pelo teclado também", !!await texto(".descricao"));
  },
  async livro() { // a consulta tem o lugar dela, e as rolagens o delas
    const abas = '.registro [aria-label="Partes do livro"] button', aberta = () => t.js(`[...document.querySelectorAll('${abas}')].find((b) => b.ariaCurrent === "true")?.innerText`);
    const consultar = async (q) => { await t.por("busca", q); await t.js(`document.getElementById("busca").form.requestSubmit()`); await pausa(900); };
    for (const [largura, altura] of [[1366, 768], [1024, 768], [390, 844]]) {
      await t.tela(largura, altura); await comecar(LOBOS);
      await clicar("Mordida", ".golpes button");
      const rolou = await texto(".placar");
      await clicar("Regras", "header button");
      certo("o botão Regras abre na consulta, pronto para digitar", await aberta() === "Consulta" && await t.js(`document.activeElement.id === "busca"`), await aberta());
      certo("a rolagem não aparece na consulta", !(await texto(".registro")).includes("Mordida"), await texto(".registro"));
      await consultar("agarrar");
      certo("a regra aparece", /agarr/i.test(await texto("#resultados")), await texto("#resultados"));
      certo("e não toma o lugar da última rolagem embaixo", await texto(".placar") === rolou, await texto(".placar"));
      await t.fotografar("livro_consulta");
      await clicar("Rolagens", abas);
      const rolagens = await texto(".registro");
      certo("em Rolagens só há rolagens", rolagens.includes("Mordida") && !/agarrar/i.test(rolagens), rolagens);
      await t.fotografar("livro_rolagens");
      await clicar("Histórico", ".registro button"); await pausa(500);
      certo("o histórico também fica sem consultas", (await texto(".registro")).includes("Mordida") && !/agarrar/i.test(await texto(".registro")), await texto(".registro"));
      await clicar("Consulta", abas);
      certo("a regra continua lá ao voltar", /agarr/i.test(await texto("#resultados")));
      await mandar("combate_vez", { para: LOBOS });
      await t.js(`[...document.querySelectorAll(".golpes button")].at(0).click()`); await pausa(800);
      certo("rolar com a regra aberta não a troca", await aberta() === "Consulta" && /agarr/i.test(await texto("#resultados")), await aberta());
      await clicar("Limpar", ".registro button"); await clicar("Rolagens", abas); await clicar("Desta vez", ".registro button");
      certo("limpar a consulta não apaga as rolagens", (await texto("#resultados")).includes("Mordida"), await texto("#resultados"));
      await clicar("Fechar", ".registro button"); await t.js(`document.querySelector(".placar").click()`); await pausa(400);
      certo("o placar abre nas rolagens", await aberta() === "Rolagens", await aberta());
      await clicar("Regras", "header button"); await consultar("zzqqxx");
      certo("consulta sem resultado avisa ali mesmo", !!await texto("#resultados") && await aberta() === "Consulta", await texto("#resultados"));
      await clicar("Fechar", ".registro button");
    }
  },
  async cena() { // quem joga de um lado, os monstros do outro, e dá para mirar um só do grupo
    await comecar(UM, "3 lobos, Vulto = espectro, 6 goblins");
    const meio = (cor) => t.js(`[...document.querySelectorAll(".gente .carta.${cor}")].map((c) => c.getBoundingClientRect().left)`);
    const noite = () => t.js(`!!document.querySelector(".tela.noite")`);
    await t.js(`localStorage.setItem("folha", "noite")`); await t.recarregar(); certo("abre de dia, mesmo com a Luz baixa do visual antigo guardada", !await noite());
    await clicar("Luz baixa", "header button"); await t.recarregar(); certo("a Luz baixa escolhida agora continua depois de recarregar", await noite());
    await clicar("Luz baixa", "header button"); await t.recarregar(); certo("e o dia também", !await noite());
    for (const l of [1024, 1366]) { await t.tela(l, 768); certo(`${l}: o topo cabe em uma linha`, await t.js(`(() => { const y = [...document.querySelectorAll("header>button")].map((b) => b.getBoundingClientRect().top); return Math.max(...y) - Math.min(...y) < 8; })()`)); }
    certo("os lados não se misturam", Math.max(...await meio("heroi")) < Math.min(...await meio("inimigo")), JSON.stringify([await meio("heroi"), await meio("inimigo")]));
    certo("a estrada segue a ordem de jogar", await t.js(`[...document.querySelectorAll(".estrada .marco span")].map((s) => s.textContent).join()`) === await t.js(`[...document.querySelectorAll(".estrada .marco")].map((s) => s.title).join()`) && (await t.estado()).combate.ordem.length === await t.js(`document.querySelectorAll(".estrada li").length`));
    const lobo = (n) => t.js(`document.querySelector('.gente [data-n="${n}"] svg').dispatchEvent(new MouseEvent("click", { bubbles: true }))`).then(() => pausa(300));
    const marcado = () => t.js(`[...document.querySelectorAll(".lado-alvo .alvos button")].findIndex((b) => b.getAttribute("aria-pressed") === "true")`);
    await lobo(1); certo("clicar no segundo lobo mira o segundo", await marcado() === 1, await marcado());
    await lobo(2); certo("clicar em outro troca, sem soltar o alvo", await marcado() === 2, await marcado());
    await lobo(2); certo("clicar de novo no mesmo solta", !await texto(".lado-alvo h2") || (await texto(".lado-alvo h2")).includes("Em quem"), await texto(".lado-alvo h2"));
    certo("grupo grande vira um desenho só", await t.js(`[...document.querySelectorAll(".gente .carta")].find((c) => c.innerText.includes("6 goblins")).querySelectorAll(".quadro svg").length`) === 1);
    await clicar("Vulto", ".estrada .marco"); certo("a estrada também mira", (await texto(".lado-alvo h2")).includes("Vulto"), await texto(".lado-alvo h2"));
    for (const [l, a] of [[1366, 768], [1920, 1080], [390, 844]]) { await t.tela(l, a); await t.fotografar("cena"); }
  },

  async faixa() { // doze na ordem cabem no notebook, com nome legível e a vida de cada um do grupo
    await comecar(BARDA, "3 lobos, Vulto = espectro, dragão vermelho jovem, vampiro, 4 goblins, esqueleto, zumbi, 2 ogros");
    await mandar("monstro_editar", { qual: "4 goblins", pv: [7, 5, 0, 2] }); await t.recarregar();
    const cabem = () => t.js(`(() => { const l = document.querySelector(".faixa .gente").getBoundingClientRect(); return [...document.querySelectorAll(".carta")].filter((c) => { const r = c.getBoundingClientRect(); return r.left >= l.left - 1 && r.right <= l.right + 1; }).length; })()`);
    for (const [largura, altura, quantas] of [[1366, 768, 12], [1366, 650, 12], [1920, 1080, 12], [1024, 768, 8], [390, 844, 2]]) {
      await t.tela(largura, altura); await pausa(500);
      const n = await cabem();
      certo(`${largura}x${altura}: cabem ${quantas} cartas`, n >= quantas, n);
      certo("nome inteiro e com letra de 16 ou mais", await t.js(`[...document.querySelectorAll(".carta .nome")].every((n) => n.scrollHeight <= n.clientHeight + 2 && n.scrollWidth <= n.clientWidth + 1 && parseFloat(getComputedStyle(n).fontSize) >= 16)`));
      if (largura > 860) certo("e o primeiro ataque ainda aparece inteiro", await t.aVista(".golpes button"));
      await t.fotografar("faixa");
    }
    const goblins = await t.js(`[...document.querySelectorAll(".carta")].find((c) => c.innerText.includes("goblins")).innerText.replace(/\\s+/g, " ")`);
    certo("a vida de cada goblin em número", /7 5 0 2/.test(goblins), goblins);
  },
};

for (const nome of so) certo(`existe a parte "${nome}"`, nome in PARTES); // nome errado não pode passar sem testar nada
try {
  for (const [nome, parte] of Object.entries(PARTES)) if (!so.length || so.includes(nome)) {
    console.log(`\n${nome}`);
    await parte().catch((e) => certo(nome, false, e.message));
  }
} finally { t.fechar(); }
process.exit(t.falhas() ? 1 : 0);
