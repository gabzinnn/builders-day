import type { Sentido } from "@/lib/api";
import { Passo } from "./Passo";

// Dois botões grandes, "rumo a ...", no lugar de uma lista escondida.
export function SeletorSentido({ sentidos, shape, onEscolher }: { sentidos: Sentido[]; shape: string; onEscolher: (shape: string) => void }) {
  return (
    <fieldset className="min-w-0">
      <legend><Passo n={2}>Para onde você vai?</Passo></legend>
      <div className="mt-1 grid gap-2 sm:grid-cols-2">
        {sentidos.map((s) => (
          <label key={s.shape_id} className={`flex min-h-12 min-w-0 cursor-pointer [overflow-wrap:anywhere] items-center gap-3 rounded-p border px-3 py-2 has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-azul-noite ${s.shape_id === shape ? "border-azul-rio bg-azul-claro font-semibold" : "border-linha bg-white hover:bg-nevoa"}`}>
            <input type="radio" name="sentido" className="sr-only" checked={s.shape_id === shape} onChange={() => onEscolher(s.shape_id)} />
            <span aria-hidden="true" className={`grid size-5 shrink-0 place-items-center rounded-full border-2 ${s.shape_id === shape ? "border-azul-rio" : "border-cinza-texto"}`}>
              {s.shape_id === shape && <span className="size-2.5 rounded-full bg-azul-rio" />}
            </span>
            Rumo a {s.destino}
          </label>
        ))}
      </div>
    </fieldset>
  );
}
