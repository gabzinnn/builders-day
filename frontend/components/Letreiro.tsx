import type { ReactNode } from "react";

// Letreiro de ônibus: texto amarelo-sol na fonte de dados, com a trama de pontos de LED por cima, sobre azul-noite escuro.
// É a marca visual do No Ponto: o topo das telas e a "frente do ônibus" nos cartões de resultado.
// Decorativo para o leitor de tela quando `aria-hidden`; quem usa garante o texto acessível ao lado (ex.: h2 sr-only).
export const FUNDO_LED = "color-mix(in srgb, var(--azul-noite) 70%, black)";

export function Letreiro({ children, tamanho = "m", className = "", ...resto }: {
  children: ReactNode; tamanho?: "p" | "m" | "g"; className?: string; "aria-hidden"?: boolean;
}) {
  const texto = { p: "text-base sm:text-lg", m: "text-xl sm:text-2xl", g: "text-3xl sm:text-5xl" }[tamanho];
  return (
    <div className={`relative flex items-center overflow-hidden rounded-p ${className}`} style={{ background: FUNDO_LED }} {...resto}>
      <div className={`font-mono font-bold uppercase leading-tight tracking-wide text-amarelo-sol [text-shadow:0_0_12px_color-mix(in_srgb,var(--amarelo-sol)_45%,transparent)] ${texto}`}>{children}</div>
      <span aria-hidden="true" className="pointer-events-none absolute inset-0"
        style={{ backgroundImage: `radial-gradient(circle, transparent ${tamanho === "g" ? 1.5 : 1.1}px, ${FUNDO_LED} ${tamanho === "g" ? 1.9 : 1.4}px)`, backgroundSize: tamanho === "g" ? "4px 4px" : "3px 3px", opacity: 0.8 }} />
    </div>
  );
}
