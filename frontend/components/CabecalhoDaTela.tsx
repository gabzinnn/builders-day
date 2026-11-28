import type { ReactNode } from "react";

// O topo de cada tela: faixa azul do mar de ponta a ponta, com o sol, o título em branco e a linha de status
// (relógio ao vivo ou horário simulado, seletor de modo, ações). Termina reta, sem a onda nas bordas (pedido do Antonio: visual mais limpo).
// Só o FUNDO se estica até as bordas da janela (camada absoluta, fora do fluxo): o texto fica na coluna da página e a
// faixa não alarga grade nenhuma, então nada sai do lugar. `estreito` ficou por compatibilidade; a coluna vem da página.
export function CabecalhoDaTela({ selo, titulo, descricao, children }: {
  selo?: ReactNode; titulo: ReactNode; descricao?: ReactNode; children?: ReactNode; estreito?: boolean;
}) {
  return (
    <div className="relative -mt-8 mb-4 pb-12 pt-10 text-white sm:pb-16 sm:pt-14">
      <div aria-hidden="true" className="pointer-events-none absolute inset-y-0 left-1/2 w-screen -translate-x-1/2 overflow-hidden bg-gradient-to-b from-azul-rio to-azul-noite">
        <span className="absolute -right-10 -top-10 size-28 rounded-full bg-amarelo-sol sm:-top-16 sm:right-[7%] sm:size-44" />
      </div>
      <div className="relative">
        {selo && <p className="inline-flex items-center gap-2 rounded-full bg-white/15 px-3 py-1 text-sm font-semibold [&_svg]:text-amarelo-sol">{selo}</p>}
        <h1 className="mt-3 max-w-[18ch] text-4xl font-semibold leading-[1.08] tracking-tight sm:text-6xl">{titulo}</h1>
        {descricao && <p className="mt-4 max-w-xl text-lg text-azul-claro">{descricao}</p>}
        {children && <div className="mt-6 flex flex-wrap items-center gap-3">{children}</div>}
      </div>
    </div>
  );
}

// Destaque amarelo-sol numa palavra do título (a cor do "você" no mapa).
export function Destaque({ children }: { children: ReactNode }) {
  return <span className="text-amarelo-sol">{children}</span>;
}
