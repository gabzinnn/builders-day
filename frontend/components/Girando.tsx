// Bolinha girando, pequena, ao lado de um texto de carregamento. Só visual: o texto ao lado é o que o leitor de tela lê.
// Com movimento reduzido no sistema, fica parada.
export function Girando({ className = "" }: { className?: string }) {
  return (
    <span aria-hidden="true"
      className={`inline-block size-3.5 shrink-0 animate-spin rounded-full border-2 border-current border-r-transparent opacity-70 motion-reduce:animate-none ${className}`} />
  );
}

// Linha de carregamento: bolinha + texto curto, sem pulsar.
export function Carregando({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return (
    <p role="status" className={`flex items-center gap-2 text-sm text-cinza-texto ${className}`}>
      <Girando /> {children}
    </p>
  );
}
