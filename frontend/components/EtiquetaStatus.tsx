import type { TipoEvento } from "@/lib/tipos";
import { IconeEvento, type NomeIcone } from "./IconeEvento";

export type Status = "relato-operacao" | "no-horario" | "atraso" | "viagem-nao-saiu" | "mudanca-itinerario" | "comboio" | "buraco-intervalo";

const dados: Record<Status, { texto: string; icone: NomeIcone; cor: string }> = {
  "relato-operacao": { texto: "Relato da operação", icone: "atraso", cor: "bg-critico" },
  "no-horario": { texto: "No horário", icone: "veiculo", cor: "bg-no-horario" },
  atraso: { texto: "Atraso", icone: "atraso", cor: "bg-atencao" },
  "viagem-nao-saiu": { texto: "Viagem não saiu", icone: "viagem-nao-saiu", cor: "bg-critico" },
  "mudanca-itinerario": { texto: "Mudança de itinerário", icone: "mudanca-itinerario", cor: "bg-atencao" },
  comboio: { texto: "Comboio", icone: "comboio", cor: "bg-atencao" },
  "buraco-intervalo": { texto: "Buraco de intervalo", icone: "buraco-intervalo", cor: "bg-atencao" },
};

// Nome do tipo no backend (eventos.csv) para o status da identidade visual.
const doTipo: Record<TipoEvento, Status> = {
  buraco: "buraco-intervalo", comboio: "comboio", atraso: "atraso", desvio: "mudanca-itinerario", viagem_nao_realizada: "viagem-nao-saiu", relato_operacao: "relato-operacao",
};
export const statusDoTipo = (tipo: TipoEvento): Status => doTipo[tipo] ?? "atraso";

// Cor nunca é a única pista: sempre ícone e texto junto do ponto colorido.
export function EtiquetaStatus({ status }: { status: Status }) {
  const { texto, icone, cor } = dados[status];
  return (
    <span className="inline-flex min-h-7 items-center gap-2 rounded-p border border-linha bg-white px-2 py-1 text-sm text-azul-noite">
      <span aria-hidden="true" className={`size-2 rounded-full ${cor}`} />
      <IconeEvento nome={icone} />
      {texto}
    </span>
  );
}
