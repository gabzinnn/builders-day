import { FUNDO_LED } from "./Letreiro";

// Marca No Ponto em letreiro de ônibus: a placa do ponto (o símbolo) e "NO PONTO" em LED amarelo-sol sobre azul-noite.
// Desenho em código (SVG e texto), sem imagem: escala bem e combina com o letreiro do topo de cada tela.
export function Marca({ tamanho = "m" }: { tamanho?: "m" | "g" }) {
  const g = tamanho === "g";
  return (
    <span className={`inline-flex items-center gap-2.5 rounded-p ${g ? "px-3.5 py-2" : "px-2.5 py-1.5"}`} style={{ background: FUNDO_LED }}>
      {/* Placa do ponto de ônibus: haste e a placa com o ônibus, em amarelo. */}
      <svg viewBox="0 0 24 24" className={g ? "size-8" : "size-6"} fill="none" aria-hidden="true">
        <rect x="5" y="2.5" width="14" height="11" rx="2.5" fill="var(--amarelo-sol)" />
        <rect x="8.2" y="5" width="7.6" height="5.2" rx="1.2" fill={FUNDO_LED} />
        <path d="M8.2 8h7.6" stroke="var(--amarelo-sol)" strokeWidth="1.1" />
        <path d="M12 13.5V22M8.5 22h7" stroke="var(--amarelo-sol)" strokeWidth="1.8" strokeLinecap="round" />
      </svg>
      <span className={`relative font-mono font-bold uppercase leading-none tracking-[0.14em] text-amarelo-sol [text-shadow:0_0_10px_color-mix(in_srgb,var(--amarelo-sol)_45%,transparent)] ${g ? "text-2xl" : "text-lg"}`}>
        No Ponto
        <span aria-hidden="true" className="pointer-events-none absolute -inset-1" style={{ backgroundImage: `radial-gradient(circle, transparent 1px, ${FUNDO_LED} 1.3px)`, backgroundSize: "3px 3px", opacity: 0.4 }} />
      </span>
    </span>
  );
}
