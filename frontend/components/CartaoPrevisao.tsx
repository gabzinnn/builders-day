import { horaDoRio, minutosAte } from "@/lib/horario";
import type { PrevisaoOnibus } from "@/lib/tipos";
import { EtiquetaStatus } from "./EtiquetaStatus";

export function CartaoPrevisao({ onibus, agora, destaque }: { onibus: PrevisaoOnibus; agora: string; destaque?: boolean }) {
  const min = minutosAte(onibus.chegada_prevista, agora);
  return (
    <li className="flex items-center justify-between gap-3 border-t border-linha py-4 first:border-t-0">
      <div>
        <EtiquetaStatus status={onibus.status} />
        <p className="mt-1 text-sm text-cinza-texto">
          <span className="font-mono">{onibus.id_veiculo}</span> · a {onibus.a_quantos_pontos} {onibus.a_quantos_pontos === 1 ? "ponto" : "pontos"} · chega às {horaDoRio(onibus.chegada_prevista)}
        </p>
      </div>
      <strong className={`whitespace-nowrap font-medium tabular-nums ${destaque ? "text-4xl" : "text-2xl"}`}>
        {min === 0 ? "agora" : `${min} min`}
      </strong>
    </li>
  );
}
