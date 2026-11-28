// O número da linha, como no guia visual: fonte de dados, fundo azul-rio. Sobre fundo escuro, amarelo-sol para não sumir.
export function SeloLinha({ linha, sobre = "claro", className = "" }: { linha: string; sobre?: "claro" | "escuro"; className?: string }) {
  const cor = sobre === "escuro" ? "bg-amarelo-sol text-azul-noite" : "bg-azul-rio text-white";
  return <span className={`inline-block rounded-p px-2 py-1 font-mono text-sm font-medium leading-5 ${cor} ${className}`}>{linha}</span>;
}
