import type { ReactNode } from "react";

// O topo de cada tela (passageiro, agenda, operador): selo, título grande, explicação e a linha de status
// (relógio ao vivo ou horário simulado, seletor de modo, ações). Sem caixa: o título fala direto com a pessoa.
export function CabecalhoDaTela({ selo, titulo, descricao, children }: { selo?: ReactNode; titulo: ReactNode; descricao?: ReactNode; children?: ReactNode }) {
  return (
    <div className="pt-2">
      {selo && <p className="inline-flex items-center gap-2 text-sm font-semibold text-azul-rio">{selo}</p>}
      <h1 className="mt-2 text-4xl font-semibold leading-[1.1] tracking-tight text-azul-noite sm:text-5xl">{titulo}</h1>
      {descricao && <p className="mt-3 max-w-xl text-lg text-cinza-texto">{descricao}</p>}
      {children && <div className="mt-5 flex flex-wrap items-center gap-3 border-y border-linha py-3">{children}</div>}
    </div>
  );
}

// Destaque amarelo-sol embaixo de uma palavra do título (a cor do "você" no mapa).
export function Destaque({ children }: { children: ReactNode }) {
  return <span className="bg-[linear-gradient(transparent_62%,var(--amarelo-sol)_62%,var(--amarelo-sol)_92%,transparent_92%)] px-0.5">{children}</span>;
}
