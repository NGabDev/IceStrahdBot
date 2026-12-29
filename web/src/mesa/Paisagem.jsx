/** A névoa, os morros e o castelo atrás do topo. Só enfeite: as cores vêm do CSS, para a noite trocar tudo. */
const arredonda = (n) => Math.round(n * 10) / 10;
const morro = (y, alto, fase) => {
  let d = `M-20 400V${y}`;
  for (let x = -20; x <= 1400; x += 20) d += `L${x} ${arredonda(y + Math.sin(x / 170 + fase) * alto + Math.sin(x / 61 + fase * 3) * alto * 0.35)}`;
  return `${d}V400Z`;
};
const pinheiros = (y, quantos, alto, semente) => Array.from({ length: quantos }, (_, i) => {
  const x = ((i * 97.3 + semente * 53) % 1400) - 15, a = alto * (0.6 + ((i * 37 + semente) % 10) / 16), l = (f) => arredonda(a * f);
  return `M${arredonda(x)} ${arredonda(y + ((i * 13) % 18) - a)}l${l(0.13)} ${l(0.36)}h${l(-0.05)}l${l(0.11)} ${l(0.32)}h${l(-0.06)}l${l(0.12)} ${l(0.34)}h${l(-0.5)}l${l(0.12)} ${l(-0.34)}h${l(-0.06)}l${l(0.11)} ${l(-0.32)}h${l(-0.05)}z`;
}).join("");
const LONGE = morro(276, 18, 1), MATA = pinheiros(326, 30, 104, 3), PERTO = morro(322, 10, 2.2), CHAO = morro(364, 5, 4);

export default function Paisagem() {
  return (
    <div className="paisagem" aria-hidden="true">
      <svg viewBox="0 0 1366 400" preserveAspectRatio="xMidYMax slice">
        <defs>
          <linearGradient id="p-ceu" x2="0" y2="1"><stop className="ceu-a" /><stop offset=".6" className="ceu-b" /></linearGradient>
          <linearGradient id="p-nevoa" x2="0" y2="1"><stop className="ceu-b" stopOpacity="0" /><stop offset="1" className="ceu-b" /></linearGradient>
        </defs>
        <rect width="1366" height="400" fill="url(#p-ceu)" />
        <circle className="lua" cx="1010" cy="212" r="52" />
        <path className="castelo" transform="translate(0 72)" d="M610 214l18-34 10 12v-58l13-34 13 34v44h14v-86l17-46 17 46v72h16v-34l12-30 12 30v52l22 14 14 40z" />
        <path className="longe" d={LONGE} />
        <rect y="250" width="1366" height="90" fill="url(#p-nevoa)" />
        <path className="mata" d={MATA} />
        <path className="perto" d={PERTO} />
        <rect y="306" width="1366" height="60" fill="url(#p-nevoa)" />
        <path className="chao" d={CHAO} />
      </svg>
    </div>
  );
}
