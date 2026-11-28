"use client";

import { Square, Volume2 } from "lucide-react";
import { useState } from "react";

const classes =
  "inline-flex min-h-10 items-center gap-2 rounded-p border border-linha bg-white px-4 py-2 text-sm font-medium text-azul-noite hover:bg-nevoa focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-azul-noite";

// Lê o texto em voz alta (pt-BR) com a API do navegador, sem biblioteca.
export function BotaoOuvir({ texto }: { texto: string }) {
  const [falando, setFalando] = useState(false);
  const disponivel = typeof window !== "undefined" && "speechSynthesis" in window;
  if (!disponivel) return null;

  function ouvir() {
    window.speechSynthesis.cancel();
    const fala = new SpeechSynthesisUtterance(texto);
    fala.lang = "pt-BR";
    fala.onend = () => setFalando(false);
    fala.onerror = () => setFalando(false);
    setFalando(true);
    window.speechSynthesis.speak(fala);
  }

  function parar() {
    window.speechSynthesis.cancel();
    setFalando(false);
  }

  return falando ? (
    <button type="button" onClick={parar} className={classes}>
      <Square size={16} strokeWidth={1.5} aria-hidden="true" /> Parar
    </button>
  ) : (
    <button type="button" onClick={ouvir} className={classes}>
      <Volume2 size={16} strokeWidth={1.5} aria-hidden="true" /> Ouvir
    </button>
  );
}
