"use client";
import { Square, Volume2 } from "lucide-react";
import { useEffect, useState } from "react";

type Props = { texto: string };

/** Lê o texto em voz alta (pt-BR) com a voz do navegador. Atalho: tecla O. */
export function BotaoOuvir({ texto }: Props) {
  const [falando, setFalando] = useState(false);

  function ouvir() {
    speechSynthesis.cancel();
    const fala = new SpeechSynthesisUtterance(texto);
    fala.lang = "pt-BR";
    fala.onend = () => setFalando(false);
    setFalando(true);
    speechSynthesis.speak(fala);
  }

  function parar() {
    speechSynthesis.cancel();
    setFalando(false);
  }

  useEffect(() => {
    const atalho = (e: KeyboardEvent) => {
      if (e.key.toLowerCase() !== "o" || (e.target as HTMLElement).closest("input, select, textarea")) return;
      if (falando) parar(); else ouvir();
    };
    window.addEventListener("keydown", atalho);
    return () => window.removeEventListener("keydown", atalho);
  });

  return (
    <button
      type="button"
      onClick={falando ? parar : ouvir}
      aria-keyshortcuts="O"
      className="inline-flex min-h-10 items-center gap-2 rounded-lg bg-azul-rio px-4 py-2 font-medium text-white hover:bg-azul-noite"
    >
      {falando ? <Square size={16} strokeWidth={1.5} aria-hidden="true" /> : <Volume2 size={16} strokeWidth={1.5} aria-hidden="true" />}
      {falando ? "Parar leitura" : "Ouvir"}
    </button>
  );
}
