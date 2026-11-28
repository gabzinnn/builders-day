import type { Passo } from "@/lib/tipos";

// "O que o agente investigou": cada ferramenta que ele usou e o que ela respondeu. É o que mostra que é um agente, não um chat.
export function PassosDoAgente({ passos, titulo = "O que o agente investigou" }: { passos: Passo[]; titulo?: string }) {
  if (passos.length === 0) return null;
  return (
    <details className="rounded-cartao border border-linha bg-white shadow-sm p-4 text-sm">
      <summary className="cursor-pointer font-semibold">{titulo} ({passos.length} {passos.length === 1 ? "passo" : "passos"})</summary>
      <ol className="mt-3 grid gap-2">
        {passos.map((p) => (
          <li key={p.ordem} className="flex gap-3">
            <span aria-hidden="true" className="grid size-6 shrink-0 place-items-center rounded-full bg-azul-claro text-xs font-semibold">{p.ordem}</span>
            <span><span className="font-mono">{p.ferramenta}</span>{p.erro && <b className="text-critico"> (falhou)</b>}<br /><span className="text-cinza-texto">{p.resumo_saida}</span></span>
          </li>
        ))}
      </ol>
    </details>
  );
}
