import type { ReactNode } from "react";
import calcadao from "../identidade/elementos/calcadao.svg";

// O topo de cada tela: faixa azul do mar de ponta a ponta, com o sol, o título em branco e a linha de status
// (relógio ao vivo ou horário simulado, seletor de modo, ações). A onda do calçadão faz a passagem para a página.
// Sem caixa: a faixa ocupa a largura toda. `estreito` alinha o conteúdo com as telas de coluna única (passageiro, conta).
export function CabecalhoDaTela({ selo, titulo, descricao, children, estreito = false }: {
  selo?: ReactNode; titulo: ReactNode; descricao?: ReactNode; children?: ReactNode; estreito?: boolean;
}) {
  return (
    <div className="relative left-1/2 -mt-8 mb-2 w-screen -translate-x-1/2 overflow-hidden bg-gradient-to-b from-azul-rio to-azul-noite text-white">
      <span aria-hidden="true" className="pointer-events-none absolute -right-10 -top-10 size-28 rounded-full bg-amarelo-sol sm:right-[8%] sm:top-8 sm:size-36" />
      <div className={`relative mx-auto px-4 pb-16 pt-10 sm:pb-20 sm:pt-14 ${estreito ? "max-w-[calc(48rem+2rem)]" : "max-w-[1040px]"}`}>
        {selo && <p className="inline-flex items-center gap-2 rounded-full bg-white/15 px-3 py-1 text-sm font-semibold [&_svg]:text-amarelo-sol">{selo}</p>}
        <h1 className="mt-3 max-w-[18ch] text-4xl font-semibold leading-[1.08] tracking-tight sm:text-6xl">{titulo}</h1>
        {descricao && <p className="mt-4 max-w-xl text-lg text-azul-claro">{descricao}</p>}
        {children && <div className="mt-6 flex flex-wrap items-center gap-3">{children}</div>}
      </div>
      <div aria-hidden="true" className="absolute inset-x-0 bottom-0 h-6 bg-repeat-x" style={{ backgroundImage: `url(${calcadao.src})` }} />
    </div>
  );
}

// Destaque amarelo-sol embaixo de uma palavra do título (a cor do "você" no mapa).
export function Destaque({ children }: { children: ReactNode }) {
  return <span className="text-amarelo-sol">{children}</span>;
}
