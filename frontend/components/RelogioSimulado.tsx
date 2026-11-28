import { horaDoRio } from "@/lib/horario";

// Regra do evento: se a tela mostra replay, o horário simulado fica sempre visível.
export function RelogioSimulado({ iso }: { iso: string | null }) {
  return (
    <p className="flex items-center gap-2 text-sm text-cinza-texto" aria-live="polite">
      <span aria-hidden="true" className="size-2 rounded-full bg-vermelho-carioca" />
      Horário simulado <b className="font-mono text-base font-medium text-azul-noite">{iso ? horaDoRio(iso) : "--:--"}</b>
    </p>
  );
}
