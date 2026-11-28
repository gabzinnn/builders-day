import type { ReactNode } from "react";

// O topo de cada tela é um letreiro de ônibus: fundo azul-noite, o título em amarelo-sol na fonte de dados, com a
// trama de pontos de LED por cima, e a linha de status (relógio ao vivo ou horário simulado, seletor, ações) embaixo.
// O título entra rolando uma vez, como a troca de destino (globals.css, .letreiro-linha); sem animação com movimento reduzido.
// Só o FUNDO se estica até as bordas da janela (camada absoluta, fora do fluxo): o texto fica na coluna da página.
export function CabecalhoDaTela({ selo, titulo, descricao, children }: {
  selo?: ReactNode; titulo: ReactNode; descricao?: ReactNode; children?: ReactNode; estreito?: boolean;
}) {
  return (
    <div className="relative -mt-8 mb-6 pb-10 pt-8 text-white sm:pb-12 sm:pt-12">
      <div aria-hidden="true" className="pointer-events-none absolute inset-y-0 left-1/2 w-screen -translate-x-1/2 bg-azul-noite" />
      <div className="relative">
        {selo && <p className="letreiro-acende flex items-center gap-2 text-sm font-medium text-azul-claro [&_svg]:text-amarelo-sol">{selo}</p>}
        <div className="relative mt-3 overflow-hidden rounded-cartao bg-[color-mix(in_srgb,var(--azul-noite)_70%,black)] px-5 py-4 sm:px-7 sm:py-6">
          <h1 className="letreiro-linha font-mono text-3xl font-bold uppercase leading-tight tracking-wide text-amarelo-sol [text-shadow:0_0_14px_color-mix(in_srgb,var(--amarelo-sol)_45%,transparent)] sm:text-5xl">{titulo}</h1>
          {/* Trama de LED: pontinhos escuros por cima das letras, como num letreiro de verdade. */}
          <span aria-hidden="true" className="pointer-events-none absolute inset-0"
            style={{ backgroundImage: "radial-gradient(circle, transparent 1.5px, color-mix(in srgb, var(--azul-noite) 70%, black) 1.9px)", backgroundSize: "4px 4px", opacity: 0.85 }} />
        </div>
        {descricao && <p className="letreiro-acende mt-4 max-w-xl text-lg text-azul-claro">{descricao}</p>}
        {children && <div className="letreiro-acende mt-5 flex flex-wrap items-center gap-3">{children}</div>}
      </div>
    </div>
  );
}

// Antes pintava uma palavra do título de amarelo. No letreiro o título inteiro já é amarelo: fica só o texto.
export function Destaque({ children }: { children: ReactNode }) {
  return <>{children}</>;
}
