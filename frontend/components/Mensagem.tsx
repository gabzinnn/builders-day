import { CircleAlert, CircleCheck, Info, TriangleAlert } from "lucide-react";
import type { ReactNode } from "react";

export type Tom = "erro" | "atencao" | "sucesso" | "info";

const TONS: Record<Tom, { classe: string; Icone: typeof Info }> = {
  erro: { classe: "border-critico/30 bg-critico-fundo text-critico", Icone: CircleAlert },
  atencao: { classe: "border-atencao/40 bg-atencao-fundo text-atencao", Icone: TriangleAlert },
  sucesso: { classe: "border-no-horario/30 bg-no-horario-fundo text-no-horario", Icone: CircleCheck },
  info: { classe: "border-azul-ceu/60 bg-azul-claro text-azul-noite", Icone: Info },
};

// Recado na tela (erro, atenção, deu certo, informação). Cor nunca sozinha: sempre ícone e texto.
// O erro é anunciado na hora pelo leitor de tela (role="alert"); os outros só quando quem chama pede (role="status").
export function Mensagem({ tom, titulo, children, compacta = false, role, className = "" }: {
  tom: Tom; titulo?: ReactNode; children?: ReactNode; compacta?: boolean; role?: "alert" | "status"; className?: string;
}) {
  const { classe, Icone } = TONS[tom];
  return (
    <div role={role ?? (tom === "erro" ? "alert" : undefined)}
      className={`flex gap-3 rounded-cartao border ${compacta ? "p-3 text-sm" : "p-4"} ${classe} ${className}`}>
      <Icone size={compacta ? 18 : 20} strokeWidth={1.5} aria-hidden="true" className="mt-0.5 shrink-0" />
      <div className="min-w-0">
        {titulo && <p className="font-semibold">{titulo}</p>}
        {children && <div className={titulo ? "mt-1" : ""}>{children}</div>}
      </div>
    </div>
  );
}
