// A API manda UTC (termina em Z). Converte para a hora do Rio só na hora de mostrar.
const fmt = new Intl.DateTimeFormat("pt-BR", { timeZone: "America/Sao_Paulo", timeStyle: "short" });

export function horaDoRio(iso: string): string {
  return fmt.format(new Date(iso));
}

export function minutosAte(chegadaIso: string, agoraIso: string): number {
  return Math.max(0, Math.round((new Date(chegadaIso).getTime() - new Date(agoraIso).getTime()) / 60_000));
}

export function falarMinutos(m: number): string {
  if (m === 0) return "agora";
  return m === 1 ? "em 1 minuto" : `em ${m} minutos`;
}
