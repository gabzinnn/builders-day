import { BotaoOuvir } from "@/components/BotaoOuvir";
import type { Aviso, Rota } from "@/lib/api";
import { textoDistancia } from "@/lib/geo";
import { horaRio } from "@/lib/hora";
import { CRITERIOS, falaDaRota, type Criterio } from "@/lib/rotas";
import { AvisosDaOperacao } from "./AvisosDaOperacao";

// Uma opção de rota: pegue tal linha em tal ponto, o ônibus chega em N min, desça aqui, você chega às HH:MM.
export function CartaoRota({ rota, minutosAteEmbarque, vitorias, selecionada, avisos, onVerNoMapa }: {
  rota: Rota; minutosAteEmbarque: number; vitorias: Criterio[]; selecionada: boolean; avisos: Aviso[]; onVerNoMapa: () => void;
}) {
  const primeiro = rota.onibus[0];
  const depois = rota.onibus.slice(1);
  const defasagem = (primeiro.minutos_ate_embarque - minutosAteEmbarque) * 60_000; // quanto o relógio andou desde a consulta
  const chegaDestino = new Date(new Date(primeiro.chega_destino).getTime() + defasagem).toISOString();
  return (
    <li className={`overflow-hidden rounded-cartao border bg-white ${selecionada ? "border-azul-rio" : "border-linha"}`}>
      <div className="flex flex-wrap items-center gap-2 bg-azul-noite px-5 py-3 text-white">
        <span className="rounded-p bg-amarelo-sol px-2 py-1 font-mono text-sm font-semibold text-azul-noite">{rota.servico}</span>
        <span className="font-semibold">rumo a {rota.destino}</span>
        {vitorias.map((v) => (
          <span key={v} className="rounded-full bg-white/15 px-2 py-0.5 text-xs font-semibold">{CRITERIOS.find((c) => c.id === v)?.nome}</span>
        ))}
      </div>
      <div className="p-5">
        <div className={`flex flex-wrap items-end justify-between gap-3 rounded-cartao p-4 ${minutosAteEmbarque <= 3 ? "bg-amarelo-sol" : "bg-azul-claro"}`}>
          <div>
            <p className="text-sm font-semibold text-azul-noite">{minutosAteEmbarque < 1 ? "O ônibus está chegando ao ponto" : "O ônibus chega ao ponto em"}</p>
            <p className="text-5xl font-semibold tabular-nums leading-none text-azul-noite">
              {minutosAteEmbarque < 1 ? "agora" : <>{Math.round(minutosAteEmbarque)}<span className="ml-2 text-xl font-medium text-azul-noite/70">min</span></>}
            </p>
          </div>
          <p className="text-right text-sm text-azul-noite">
            Você chega por volta das <b className="font-mono text-base font-medium">{horaRio(chegaDestino)}</b><br />
            <b>{Math.round(rota.minutos_total)} min</b> porta a porta · <b>{textoDistancia(rota.caminhada_m)}</b> a pé
          </p>
        </div>
        <ol className="mt-4 grid gap-3 text-sm">
          <li><b>1. Ande até o ponto {rota.embarque.nome}</b>, a {textoDistancia(rota.embarque.metros)} de você.</li>
          <li><b>2. Pegue a {rota.servico}</b>: {Math.round(primeiro.minutos_no_onibus)} min no ônibus <span className="font-mono text-cinza-texto">({primeiro.id_veiculo})</span>.</li>
          <li><b>3. Desça em {rota.desembarque.nome}</b>, a {textoDistancia(rota.desembarque.metros)} do seu destino.</li>
        </ol>
        {depois.length > 0 && (
          <p className="mt-3 text-sm text-cinza-texto">
            Se perder, depois vêm: {depois.map((o) => `${Math.max(1, Math.round(o.minutos_ate_embarque - (primeiro.minutos_ate_embarque - minutosAteEmbarque)))} min`).join(" e ")}.
          </p>
        )}
        {avisos.length > 0 && <div className="mt-4"><AvisosDaOperacao servico={rota.servico} avisos={avisos} /></div>}
        <div className="mt-4 flex flex-wrap gap-2">
          <BotaoOuvir texto={falaDaRota(rota, minutosAteEmbarque)} />
          <button type="button" aria-pressed={selecionada} onClick={onVerNoMapa}
            className={`min-h-10 rounded-p border px-4 py-2 text-sm font-medium ${selecionada ? "border-azul-rio bg-azul-claro" : "border-linha bg-white hover:bg-nevoa"}`}>
            {selecionada ? "Mostrando no mapa" : "Ver no mapa"}
          </button>
        </div>
      </div>
    </li>
  );
}
