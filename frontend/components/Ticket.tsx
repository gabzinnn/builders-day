import type { ReactNode } from "react";

// Ticket de ônibus: a parte de cima e a de baixo separadas por um picote tracejado, com os recortes redondos nas
// laterais (da cor da página). Usado onde a informação é uma "passagem": opção de rota, próximo ônibus, trajeto salvo.
// `destaque` pinta de amarelo-sol (a melhor opção). `rodape` é opcional: sem ele, não há picote.
export function Ticket({ topo, rodape, destaque = false, className = "", as: Tag = "div", rotulo }: {
  topo: ReactNode; rodape?: ReactNode; destaque?: boolean; className?: string; as?: "div" | "li" | "section"; rotulo?: string;
}) {
  const fundo = destaque ? "bg-amarelo-sol" : "bg-white";
  return (
    <Tag aria-labelledby={rotulo} className={`surge relative rounded-cartao text-azul-noite shadow-[0_10px_30px_-18px_color-mix(in_srgb,var(--azul-noite)_60%,transparent)] ${fundo} ${className}`}>
      <div className="p-5 sm:p-6">{topo}</div>
      {rodape && (
        <>
          <div aria-hidden="true" className="relative h-0">
            <span className="absolute -left-3 top-0 size-6 -translate-y-1/2 rounded-full bg-nevoa" />
            <span className={`absolute inset-x-5 top-0 border-t-2 border-dashed ${destaque ? "border-azul-noite/40" : "border-linha"}`} />
            <span className="absolute -right-3 top-0 size-6 -translate-y-1/2 rounded-full bg-nevoa" />
          </div>
          <div className="p-5 sm:p-6">{rodape}</div>
        </>
      )}
    </Tag>
  );
}
