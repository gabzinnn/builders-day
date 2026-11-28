// Horário chega em UTC; mostra na hora do Rio.
export const horaRio = (iso: string) =>
  new Intl.DateTimeFormat("pt-BR", { timeZone: "America/Sao_Paulo", timeStyle: "short" }).format(new Date(iso));
