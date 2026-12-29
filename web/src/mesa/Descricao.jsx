import { useEffect, useId, useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Botao, Texto } from "./comum.jsx";

const FOLGA = 8;

/** Ao lado do ataque; sem espaço ali, embaixo ou em cima. */
function encostar(q, b) {
  const { width, height } = q.getBoundingClientRect(), cabeAoLado = b.right + FOLGA + width <= innerWidth - FOLGA;
  const alto = cabeAoLado ? b.top : b.bottom + FOLGA + height <= innerHeight - FOLGA ? b.bottom + FOLGA : b.top - FOLGA - height;
  q.style.left = `${Math.max(FOLGA, cabeAoLado ? b.right + FOLGA : Math.min(b.left, innerWidth - FOLGA - width))}px`;
  q.style.top = `${Math.max(FOLGA, Math.min(alto, innerHeight - FOLGA - height))}px`;
}

/** Botão que, com o mouse ou o foco do teclado em cima, mostra o que o ataque faz. Não rola nada, e um clique tira da frente do resultado. */
export default function BotaoExplicado({ titulo, texto, acao, ...resto }) {
  const [aberta, setAberta] = useState(false), aqui = useRef(null), quadro = useRef(null), relogio = useRef(0), id = useId();
  const fechar = () => { clearTimeout(relogio.current); setAberta(false); };
  const abrir = (espera) => { clearTimeout(relogio.current); relogio.current = setTimeout(() => setAberta(true), espera); };
  useEffect(() => () => clearTimeout(relogio.current), []);
  useLayoutEffect(() => {
    if (!aberta) return;
    const seguir = () => encostar(quadro.current, aqui.current.getBoundingClientRect()); // o foco do teclado rola a tela: ela vai junto
    seguir();
    const esc = (e) => { if (e.key === "Escape") { e.stopPropagation(); fechar(); } }; // o primeiro Esc é da descrição, e não do Livro
    addEventListener("keydown", esc, true); addEventListener("scroll", seguir, true); addEventListener("resize", seguir);
    return () => { removeEventListener("keydown", esc, true); removeEventListener("scroll", seguir, true); removeEventListener("resize", seguir); };
  }, [aberta, texto]);
  if (!texto) return <Botao acao={acao} {...resto} />;
  return (
    <div className="explicado" ref={aqui} onPointerEnter={(e) => e.pointerType !== "touch" && abrir(150)} onPointerLeave={fechar}
      onFocus={(e) => e.target.matches(":focus-visible") && abrir(0)} onBlur={fechar}>
      <Botao {...resto} aria-describedby={aberta ? id : undefined} acao={() => { fechar(); return acao(); }} />
      {aberta && createPortal(<div className="descricao md" role="tooltip" id={id} ref={quadro}><h4>{titulo}</h4><Texto>{texto}</Texto></div>, document.body)}
    </div>
  );
}
