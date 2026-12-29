import { useCallback, useEffect, useRef, useState } from "react";
import { Botao, ComCerteza, pedir, useMesa } from "./comum.jsx";

/** Um texto para levar embora. Se o navegador não deixar copiar, ele fica selecionado para o Ctrl+C. */
function Copiar({ id, rotulo, texto }) {
  const campo = useRef(null), [dito, setDito] = useState("");
  useEffect(() => setDito(""), [texto]);
  const copiar = async () => {
    try { await navigator.clipboard.writeText(texto); setDito("Copiado"); }
    catch { campo.current.select(); setDito("Aperte Ctrl+C"); }
  };
  return (
    <div className="copiar">
      <label htmlFor={id}>{rotulo}</label>
      <div className="junto"><input id={id} ref={campo} readOnly value={texto} onFocus={(e) => e.target.select()} /><button type="button" className="cheio" onClick={copiar}>Copiar</button></div>
      <p role="status" className="salvo">{dito}</p>
    </div>
  );
}

/** Instalar a janelinha "Ordem do combate" no Owlbear, e o código que liga a sala dele a esta mesa. */
export default function Owlbear() {
  const { fazer, erro } = useMesa(), [sala, setSala] = useState(null);
  const reler = useCallback(() => pedir("owlbear").then(setSala, erro), [erro]);
  useEffect(() => { reler(); }, [reler]);
  const codigo = async (trocar) => { if (await fazer("owlbear", { trocar }, { quieto: true })) await reler(); };
  return (
    <>
      <p>Uma janelinha dentro do Owlbear mostra a todos <b>de quem é a vez</b>, quem vem depois e a rodada. Só nomes: vida, CA, condições, anotações e o que o monstro é de verdade nunca aparecem lá.</p>
      <h3>Instalar, uma vez só</h3>
      <ol className="passos">
        <li>No Owlbear, abra o seu perfil, escolha <b>Add Extension</b> e cole este link.<Copiar id="o-link" rotulo="Link da extensão" texto={`${location.origin}/owlbear/manifest.json`} /></li>
        <li>Entre na sala, abra o menu das extensões e ligue <b>Ordem do combate</b>.</li>
        <li>Abra a janelinha e cole o código da sala. Só você cola; os jogadores não precisam de nada.
          {!sala ? <p role="status">Procurando o código…</p> : sala.codigo ? <><Copiar id="o-codigo" rotulo={`Código da sala, vale até ${sala.ate}`} texto={sala.codigo} />
            <ComCerteza pergunta="Trocar? O de agora para de valer" acao={() => codigo(true)}>Trocar código</ComCerteza></>
            : <div className="botoes"><Botao className="cheio" acao={() => codigo(false)}>Fazer o código</Botao></div>}</li>
      </ol>
      <h3>Bom saber</h3>
      <p className="dica">A ordem aparece lá assim que você rola a iniciativa, mesmo com as rolagens em <b>Só aqui</b>. Monstro que entra no meio da luta também aparece na hora. Para esconder o que ele é, use um disfarce: <b>Vulto = vampiro</b> mostra só "Vulto".</p>
      <p className="dica">Trocou o código? A janelinha para até você colar o novo nela.</p>
    </>
  );
}
