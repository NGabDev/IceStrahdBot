// A conversa com o Owlbear: quem abriu, se a janelinha está à vista e o código guardado na sala.
import OBR from "@owlbear-rodeo/sdk";
import { useCallback, useEffect, useState } from "react";
import { acharCodigo } from "./ritmo.js";

const CHAVE = "app.vercel.ice-strahd-bot/sala", DEMORA = 8000;

/** {estado: "fora" | "esperando" | "mudo" | "pronto", mestre, codigo, aberta, ligar}. O papel só muda o que aparece: ele não protege nada. */
export function useOwlbear() {
  const [estado, setEstado] = useState(OBR.isAvailable ? "esperando" : "fora"), [mestre, setMestre] = useState(false);
  const [codigo, setCodigo] = useState(""), [aberta, setAberta] = useState(true);
  useEffect(() => {
    if (!OBR.isAvailable) return;
    const relogio = setTimeout(() => setEstado((e) => (e === "esperando" ? "mudo" : e)), DEMORA);
    OBR.onReady(async () => {
      const ler = (dados) => setCodigo(acharCodigo(dados[CHAVE])); // qualquer um da sala pode ter mexido nisso: só passa o que tem cara de código
      OBR.room.onMetadataChange(ler);
      OBR.player.onChange((p) => setMestre(p.role === "GM"));
      OBR.action.onOpenChange(setAberta);
      try {
        const [papel, dados] = await Promise.all([OBR.player.getRole(), OBR.room.getMetadata()]);
        setMestre(papel === "GM");
        ler(dados);
        setEstado("pronto");
      } catch {
        setEstado("mudo");
      }
      clearTimeout(relogio);
    });
    return () => clearTimeout(relogio);
  }, []);
  const ligar = useCallback((novo) => OBR.room.setMetadata({ [CHAVE]: novo }), []);
  return { estado, mestre, codigo, aberta, ligar };
}
