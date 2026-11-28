import { Eye } from "lucide-react";
import { PassosDoAgente } from "@/components/PassosDoAgente";
import type { Alerta } from "@/lib/tipos";

const pct = (v: number | null | undefined) => `${Math.round((v ?? 0) * 100)}%`;

// O revisor (outro modelo) tenta derrubar a recomendação; a investigação mostra cada ferramenta que o agente usou.
export function Investigacao({ alerta }: { alerta: Alerta }) {
  const { revisao, passos, problemas_guarda: problemas } = alerta;
  const discorda = revisao?.situacao === "ok" && revisao.concorda === false;
  return (
    <div className="mt-4 grid gap-3">
      {problemas.length > 0 && (
        <p role="alert" className="rounded-p bg-critico-fundo p-3 text-sm text-critico">
          A conferência do texto encontrou problemas: {problemas.join("; ")}.
        </p>
      )}
      {revisao && (
        <div className={`rounded-cartao border p-4 text-sm ${discorda ? "border-atencao bg-atencao-fundo" : "border-linha bg-white"}`}>
          <p className="flex items-center gap-2 font-semibold">
            <Eye size={16} strokeWidth={1.5} aria-hidden="true" />
            Revisor (<span className="font-mono">{revisao.modelo_revisor}</span>)
          </p>
          {revisao.situacao === "ok" ? (
            <p className="mt-1">
              <b>{revisao.concorda ? "Concorda" : "Discorda"}</b> da triagem{revisao.forca !== null && !revisao.concorda ? `, com força ${pct(revisao.forca)}` : ""}. {revisao.argumento}
            </p>
          ) : (
            <p className="mt-1 text-cinza-texto">O revisor não respondeu desta vez. A decisão fica só com você.</p>
          )}
        </div>
      )}
      <PassosDoAgente passos={passos} />
    </div>
  );
}
