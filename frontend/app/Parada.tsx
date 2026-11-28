import type { ReactNode } from "react";

// Um passo do formulário desenhado como parada de ônibus: a bolinha amarela é a parada e a linha tracejada liga
// esta parada à próxima, como o mapa de uma linha. Sem caixa em volta: a linha é que organiza a tela.
// `ultima` não desenha a linha para baixo.
export function Parada({ n, titulo, id, ultima = false, children }: { n: number; titulo: ReactNode; id?: string; ultima?: boolean; children?: ReactNode }) {
  return (
    <section aria-labelledby={id} className="surge relative pb-8 pl-12">
      {!ultima && <span aria-hidden="true" className="absolute -bottom-4 left-[15px] top-9 border-l-2 border-dashed border-azul-rio/50" />}
      <span aria-hidden="true" className="absolute left-0 top-0 grid size-8 place-items-center rounded-full bg-amarelo-sol font-mono text-sm font-bold text-azul-noite ring-4 ring-nevoa">{n}</span>
      <h2 id={id} className="pt-1 text-lg font-semibold">{titulo}</h2>
      {children && <div className="mt-3">{children}</div>}
    </section>
  );
}
