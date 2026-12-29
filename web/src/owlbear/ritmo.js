// Quando a janelinha pergunta ao servidor, quando para e quando tenta de novo. Sem tela, para dar para testar.
export const RELER = 5000, PARADO = 600; // cinco segundos; dez minutos sem nada mudar
const TENTAR = [5000, 10000, 20000, 60000], PACIENCIA = 15000; // o banco dormindo leva alguns segundos para acordar

/** Daqui a quantos milissegundos reler, ou null para parar. Uma aba esquecida gastaria sozinha o mês do banco grátis. */
export function esperar({ situacao, dados, falhas }, olhando) {
  if (!olhando || situacao === "codigo") return null;
  if (situacao === "falhou") return TENTAR[Math.min(falhas, TENTAR.length) - 1];
  return dados.aberto && dados.mudou_ha <= PARADO ? RELER : null;
}

/** {situacao: "ok", dados}, {situacao: "codigo"} se a sala não existe, ou {situacao: "falhou"} para tudo o que passa sozinho. */
export async function consultar(codigo, buscar = fetch) {
  try {
    const r = await buscar(`/api?sala=${codigo}`, { signal: AbortSignal.timeout(PACIENCIA) });
    if (r.status === 404) return { situacao: "codigo" };
    const dados = r.ok ? await r.json() : null;
    return typeof dados?.aberto === "boolean" ? { situacao: "ok", dados } : { situacao: "falhou" };
  } catch {
    return { situacao: "falhou" };
  }
}

/** O código da sala dentro do que foi colado, mesmo que venha a mensagem inteira do Discord. */
export const acharCodigo = (texto) => (typeof texto === "string" && /(?<![\w.])\d{10}\.[0-9a-f]{64}(?![0-9a-f])/.exec(texto)?.[0]) || "";

export const haQuanto = (s) => (s < 60 ? `há ${s} s` : s < 3600 ? `há ${Math.floor(s / 60)} min` : `há ${Math.floor(s / 3600)} h`);

/** O tamanho da letra pelo nome: o que não quebra em duas linhas também conta. */
export function tamanho(nome) {
  const palavra = Math.max(...nome.split(/[\s-]+/).map((p) => p.length));
  return nome.length <= 9 ? "g1" : nome.length <= 16 && palavra <= 11 ? "g2" : nome.length <= 32 && palavra <= 15 ? "g3" : "g4";
}
