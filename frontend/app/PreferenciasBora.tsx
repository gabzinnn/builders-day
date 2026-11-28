"use client";

import { SlidersHorizontal, Trash2 } from "lucide-react";
import { useState } from "react";
import { lerLinhas } from "@/lib/bora";
import type { PreferenciasBora } from "@/lib/tipos";

const campo = "mt-1 block min-h-12 w-full rounded-p border border-linha bg-white px-3 py-2 text-azul-noite";

// O que o Bora deve levar em conta. Fica só neste aparelho (localStorage); o servidor recebe junto com cada pergunta e não guarda.
export function PreferenciasDoBora({ prefs, onMudar, onApagar }: { prefs: PreferenciasBora; onMudar: (p: PreferenciasBora) => void; onApagar: () => void }) {
  const [linhas, setLinhas] = useState(prefs.evitar_linhas.join(", "));
  const [ignoradas, setIgnoradas] = useState<string[]>([]);

  function mudarLinhas(texto: string) {
    setLinhas(texto);
    const { linhas: validas, invalidas } = lerLinhas(texto);
    setIgnoradas(invalidas);
    onMudar({ ...prefs, evitar_linhas: validas });
  }

  return (
    <details className="rounded-cartao border border-linha bg-white p-4">
      <summary className="flex cursor-pointer items-center gap-2 font-semibold">
        <SlidersHorizontal size={18} strokeWidth={1.5} aria-hidden="true" /> Minhas preferências
      </summary>
      <div className="mt-3 grid gap-4">
        <label className="text-sm font-medium">
          Linhas que eu quero evitar
          <input className={campo} value={linhas} onChange={(e) => mudarLinhas(e.target.value)} placeholder="Ex.: 383, 100" autoComplete="off" />
          <span className="mt-1 block text-xs font-normal text-cinza-texto">Separe por vírgula. Até 10 linhas.</span>
          {ignoradas.length > 0 && <span role="status" className="mt-1 block text-xs font-normal text-atencao">Ignorei: {ignoradas.join(", ")} (use só letras e números).</span>}
        </label>
        <label className="text-sm font-medium">
          Caminhada máxima: <span className="font-mono">{prefs.caminhada_max_m} m</span>
          <input type="range" min={100} max={1500} step={50} value={prefs.caminhada_max_m} onChange={(e) => onMudar({ ...prefs, caminhada_max_m: Number(e.target.value) })}
            aria-valuetext={`${prefs.caminhada_max_m} metros`} className="mt-2 block h-8 w-full accent-azul-rio" />
        </label>
        <fieldset>
          <legend className="text-sm font-medium">O que importa mais</legend>
          <div role="radiogroup" aria-label="O que importa mais" className="mt-1 grid gap-2 sm:grid-cols-2">
            {([["mais_rapido", "Chegar mais rápido"], ["menos_caminhada", "Caminhar menos"]] as const).map(([valor, nome]) => (
              <button key={valor} type="button" role="radio" aria-checked={prefs.prioridade === valor} onClick={() => onMudar({ ...prefs, prioridade: valor })}
                className={`min-h-11 rounded-p border px-3 py-2 text-sm font-medium ${prefs.prioridade === valor ? "border-azul-rio bg-azul-claro font-semibold text-azul-noite" : "border-linha bg-white text-azul-noite hover:bg-nevoa"}`}>
                {nome}
              </button>
            ))}
          </div>
        </fieldset>
        <button type="button" onClick={onApagar} className="inline-flex min-h-11 items-center justify-center gap-2 justify-self-start rounded-p border border-linha bg-white px-4 py-2 text-sm font-medium text-critico hover:bg-nevoa">
          <Trash2 size={16} strokeWidth={1.5} aria-hidden="true" /> Apagar meus dados
        </button>
        <p className="text-xs text-cinza-texto">Isso apaga as preferências guardadas neste aparelho, a conversa na tela e a localização, se você tiver tocado em usá-la.</p>
      </div>
    </details>
  );
}
