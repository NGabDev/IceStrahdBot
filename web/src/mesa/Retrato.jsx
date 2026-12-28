import ICONES from "./icones.js";

const limpo = (t) => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

// mapa: começo da palavra (sem acento) e o desenho. Vale o primeiro que servir.
const CLASSES = [
  ["barbaro", "barbarian"], ["bardo", "lyre"], ["clerigo", "holy-symbol"], ["druida", "oak-leaf"], ["guerreiro", "crossed-swords"], ["monge", "fist"],
  ["paladino", "visored-helm"], ["patrulheiro", "bowman"], ["ladino", "hooded-assassin"], ["feiticeiro", "burning-embers"], ["bruxo", "warlock-hood"], ["mago", "wizard-face"], ["artifice", "gears"],
];
const NOMES = [
  ["lobisomem|homem-", "werewolf"], ["lobo", "direwolf"], ["vampir", "vampire-dracula"], ["esqueleto", "skeleton"], ["espectro|fantasma|aparicao|sombra", "spectre"],
  ["zumbi|carnical", "shambling-zombie"], ["morcego", "bat"], ["rato", "rat"], ["aranha|drider", "masked-spider"], ["cobra|serpente", "snake"], ["urso", "bear-head"], ["corvo", "raven"],
  ["ogro", "ogre"], ["troll", "troll"], ["goblin|hobgoblin|bugbear", "goblin-head"], ["orc", "orc-head"], ["diabrete", "imp"], ["bruxa", "witch-face"], ["gargula", "gargoyle"],
  ["golem|armadura", "rock-golem"], ["javali", "boar"], ["gato|tigre|leao|leoa|pantera", "saber-toothed-cat-head"], ["cavalo|ponei|pesadelo", "horse-head"], ["tubarao", "shark-jaws"],
  ["aguia|falcao|coruja|abutre", "eagle-head"], ["sapo|ra( |$)", "frog"], ["escorpiao", "scorpion"], ["caranguejo", "crab"], ["polvo", "octopus"], ["mumia", "mummy-head"], ["minotauro", "minotaur"],
  ["hidra", "hydra"], ["lagart|kobold", "lizardman"], ["bandido|capanga|bandoleiro", "bandit"], ["cultista|fanatico", "hooded-figure"], ["guarda|cavaleiro|veterano|gladiador", "black-knight-helm"],
];
const TIPOS = [
  ["fera", "paw-print"], ["dragao", "dragon-head"], ["monstruosidade", "spiked-dragon-head"], ["corruptor", "devil-mask"], ["morto-vivo", "grim-reaper"], ["elemental", "fire-wave"],
  ["enxame", "insect-jaws"], ["gigante", "giant"], ["constructo", "rock-golem"], ["planta", "evil-tree"], ["fada", "fairy"], ["celestial", "angel-wings"], ["aberracao", "suckered-tentacle"], ["limo", "slime"], ["humanoide", "cowled"],
];
const NINGUEM = "hooded-figure";
// fim do mapa
const achar = (lista, texto) => lista.find(([p]) => new RegExp(`(^|[^a-z])(${p})`).test(limpo(texto)))?.[1];

/** O desenho de cada um: a classe de quem joga, ou o nome e o tipo da criatura. */
export const desenhoDe = (p) => (p.monstro ? achar(NOMES, `${p.monstro.de} ${p.monstro.pv_maximo ? "" : p.nome}`) ?? achar(TIPOS, p.monstro.tipo) : achar(CLASSES, p.resumo ?? "")) ?? NINGUEM;
export default function Retrato({ de, className = "" }) {
  return <svg className={`retrato ${className}`} viewBox="0 0 512 512" aria-hidden="true"><path d={ICONES[desenhoDe(de)]} /></svg>;
}
