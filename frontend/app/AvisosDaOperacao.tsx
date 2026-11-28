import { BotaoOuvir } from "@/components/BotaoOuvir";
import { EtiquetaStatus, statusDoTipo } from "@/components/EtiquetaStatus";
import type { Aviso } from "@/lib/api";
import { horaRio } from "@/lib/hora";
import type { TipoEvento } from "@/lib/tipos";

// Só aparece aviso que uma pessoa da operação aprovou: o passageiro nunca vê texto de IA sem decisão humana.
export function AvisosDaOperacao({ servico, avisos }: { servico: string; avisos: Aviso[] }) {
  return (
    <section aria-labelledby="titulo-avisos" className="grid gap-3">
      <h2 id="titulo-avisos" className="font-semibold">Aviso da operação para a linha {servico}</h2>
      <ul className="grid gap-3">
        {avisos.map((a) => (
          <li key={a.id_evento} className="rounded-cartao border-l-4 border-amarelo-sol bg-atencao-fundo p-4">
            <EtiquetaStatus status={statusDoTipo(a.tipo as TipoEvento)} />
            <p className="mt-2 text-lg font-medium text-azul-noite">{a.texto}</p>
            <p className="mt-1 text-sm text-atencao">
              Confirmado por uma pessoa da operação às {horaRio(a.aprovado_em)}{a.ponto && <> · perto de {a.ponto}</>}
            </p>
            <div className="mt-2"><BotaoOuvir texto={`Aviso da operação para a linha ${servico}. ${a.texto}`} /></div>
          </li>
        ))}
      </ul>
    </section>
  );
}
