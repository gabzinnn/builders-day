import { horaRioSegundos } from "@/lib/hora";

// Regra do evento: se a tela mostra replay, o horário simulado fica sempre visível.
export function RelogioSimulado({ ms, escuro = false }: { ms: number | null | undefined; escuro?: boolean }) {
  return (
    <p className={`inline-flex flex-wrap items-center gap-x-2 text-sm ${escuro ? "text-azul-claro" : "text-cinza-texto"}`}>
      <span aria-hidden="true" className="size-2 animate-pulse rounded-full bg-vermelho-carioca motion-reduce:animate-none" />
      Horário simulado
      <b className={`font-mono text-base font-medium tabular-nums ${escuro ? "text-white" : "text-azul-noite"}`}>
        {ms ? horaRioSegundos(ms) : "--:--:--"}
      </b>
    </p>
  );
}
