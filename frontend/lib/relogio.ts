import { useEffect, useState } from "react";

// O backend manda o horário simulado a cada ~30 s. Entre uma resposta e outra, o relógio anda
// sozinho (1 s por segundo), para a contagem regressiva na tela nunca ficar parada.
export function useRelogioSimulado(iso: string | undefined): number | undefined {
  const [agora, setAgora] = useState<number>();
  useEffect(() => {
    if (!iso) return;
    const base = new Date(iso).getTime();
    const t0 = Date.now();
    const calcula = () => setAgora(base + (Date.now() - t0));
    calcula();
    const id = setInterval(calcula, 1000);
    return () => clearInterval(id);
  }, [iso]);
  return agora;
}
