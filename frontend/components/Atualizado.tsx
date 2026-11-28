"use client";

import { RefreshCw } from "lucide-react";
import { useEffect, useState } from "react";

// "Atualizado agora / há 20 s / há 3 min" (relógio real, não o simulado) e o botão para atualizar na hora.
function haQuanto(ms: number): { texto: string; velho: boolean } {
  const s = Math.max(0, Math.round(ms / 1000));
  if (s < 10) return { texto: "agora", velho: false };
  if (s < 60) return { texto: `há ${s} s`, velho: false };
  const min = Math.floor(s / 60);
  return { texto: `há ${min} min`, velho: min >= 2 }; // passou de 2 min sem atualizar: o dado já pode ter mudado
}

export function Atualizado({ quando, carregando = false, onAtualizar }: { quando: number | undefined; carregando?: boolean; onAtualizar: () => void }) {
  const [agora, setAgora] = useState<number>();
  useEffect(() => {
    const id = setInterval(() => setAgora(Date.now()), 5_000);
    return () => clearInterval(id);
  }, []);

  // Logo depois de atualizar, o "agora" guardado ainda é velho: vale o maior dos dois, e o texto volta a "agora".
  const { texto, velho } = quando !== undefined ? haQuanto(Math.max(0, (agora ?? quando) - quando)) : { texto: "", velho: false };
  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm">
      {texto && <p className={velho ? "font-medium text-atencao" : "text-cinza-texto"}>Atualizado {texto}</p>}
      <button type="button" onClick={onAtualizar} disabled={carregando}
        className="inline-flex min-h-10 items-center gap-2 rounded-p border border-linha bg-white px-3 py-2 font-medium text-azul-noite hover:bg-nevoa disabled:opacity-60">
        <RefreshCw size={16} strokeWidth={1.5} aria-hidden="true" className={carregando ? "animate-spin motion-reduce:animate-none" : ""} />
        {carregando ? "Atualizando…" : "Atualizar"}
      </button>
      <span role="status" className="sr-only">{carregando ? "Atualizando…" : quando !== undefined ? "Atualizado." : ""}</span>
    </div>
  );
}
