import { horaRioSegundos } from "@/lib/hora";
import type { Modo } from "@/lib/api";

// Regra do evento: a tela sempre diz se é ao vivo ou replay, e no replay o horário simulado fica visível.
export function RelogioSimulado({ ms, modo, aviso, escuro = false }: { ms: number | null | undefined; modo?: Modo; aviso?: string; escuro?: boolean }) {
  const aoVivo = modo === "aovivo";
  return (
    <p className={`inline-flex flex-wrap items-center gap-x-2 text-sm ${escuro ? "text-azul-claro" : "text-cinza-texto"}`}>
      <span aria-hidden="true" className={`size-2 animate-pulse rounded-full motion-reduce:animate-none ${aoVivo ? "bg-no-horario" : "bg-vermelho-carioca"}`} />
      {aoVivo ? "Ao vivo · horário do Rio" : modo === "replay" ? "Replay · horário simulado" : "Horário"}
      <b className={`font-mono text-base font-medium tabular-nums ${escuro ? "text-white" : "text-azul-noite"}`}>
        {ms ? horaRioSegundos(ms) : "--:--:--"}
      </b>
      {aviso && <span role="status" className="font-medium">{aviso}</span>}
    </p>
  );
}
