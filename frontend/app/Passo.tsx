// Número do passo no formulário (1 linha, 2 sentido, 3 ponto): deixa claro o que fazer e em que ordem.
export function Passo({ n, children }: { n: number; children: React.ReactNode }) {
  return (
    <span className="flex items-center gap-2 text-sm font-semibold">
      <span aria-hidden="true" className="grid size-7 place-items-center rounded-full bg-amarelo-sol font-mono text-sm font-bold text-azul-noite">{n}</span>
      {children}
    </span>
  );
}
