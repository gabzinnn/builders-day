import { ArrowRight, MapPin } from "lucide-react";
import { Botao } from "@/components/Botao";
import { BotaoOuvir } from "@/components/BotaoOuvir";
import { Letreiro } from "@/components/Letreiro";
import { SeloLinha } from "@/components/SeloLinha";
import type { Aviso, Rota } from "@/lib/api";
import { textoDistancia } from "@/lib/geo";
import { horaRio } from "@/lib/hora";
import { CRITERIOS, falaDaRota, type Criterio } from "@/lib/rotas";
import { AvisosDaOperacao } from "./AvisosDaOperacao";

// Uma opção de rota, direta ou com uma troca: pegue tal linha em tal ponto, o ônibus chega em N min, desça aqui, você chega às HH:MM.
export function CartaoRota({ rota, minutosAteEmbarque, vitorias, selecionada, avisos, onVerNoMapa }: {
  rota: Rota; minutosAteEmbarque: number; vitorias: Criterio[]; selecionada: boolean; avisos: Record<string, Aviso[]>; onVerNoMapa: () => void;
}) {
  const [a, b] = rota.pernas;
  const primeiro = a.onibus[0];
  const depois = a.onibus.slice(1);
  const defasagem = (primeiro.minutos_ate_embarque - minutosAteEmbarque) * 60_000; // quanto o relógio andou desde a consulta
  const chegaDestino = new Date(new Date((b ?? a).onibus[0].chega_destino).getTime() + defasagem).toISOString();
  const caminhaTroca = rota.troca?.metros ?? 0;
  return (
    <li className={`overflow-hidden rounded-cartao bg-white shadow-sm ${selecionada ? "ring-2 ring-azul-rio" : ""}`}>
      <div className="flex flex-wrap items-center gap-2 bg-azul-noite px-5 py-3 text-white">
        <SeloLinha linha={a.servico} sobre="escuro" />
        {b && <><ArrowRight size={16} strokeWidth={1.5} aria-label="depois" /><SeloLinha linha={b.servico} sobre="escuro" /></>}
        <Letreiro aria-hidden tamanho="p" className="px-2 py-1">{rota.destino}</Letreiro><span className="sr-only">rumo a {rota.destino}</span>
        <span className="rounded-full bg-white/15 px-2 py-0.5 text-xs font-semibold">{b ? "1 troca" : "Direto"}</span>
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
          <li><b>1. Ande até o ponto {a.embarque.nome}</b>, a {textoDistancia(a.embarque.metros)} de você.</li>
          <li><b>2. Pegue a {a.servico}</b>: {Math.round(primeiro.minutos_no_onibus)} min no ônibus <span className="font-mono text-cinza-texto">({primeiro.estimado ? `estimado, um a cada ~${primeiro.intervalo_min} min` : primeiro.id_veiculo})</span>{b && <>, até <b>{a.desembarque.nome}</b></>}.</li>
          {b ? (
            <>
              <li>
                <b>3. Troque de ônibus.</b> {caminhaTroca > 0 ? <>Ande {textoDistancia(caminhaTroca)} até o ponto <b>{b.embarque.nome}</b> e espere</> : <>No mesmo ponto, espere</>} a linha {b.servico}
                {(rota.troca?.espera_min ?? 0) >= 1 && <> (cerca de {Math.round(rota.troca!.espera_min)} min de espera)</>}.
              </li>
              <li><b>4. Pegue a {b.servico}</b>: {Math.round(b.onibus[0].minutos_no_onibus)} min no ônibus <span className="font-mono text-cinza-texto">({b.onibus[0].estimado ? `estimado, um a cada ~${b.onibus[0].intervalo_min} min` : b.onibus[0].id_veiculo})</span>.</li>
              <li><b>5. Desça em {b.desembarque.nome}</b>, a {textoDistancia(b.desembarque.metros)} do seu destino.</li>
            </>
          ) : (
            <li><b>3. Desça em {a.desembarque.nome}</b>, a {textoDistancia(a.desembarque.metros)} do seu destino.</li>
          )}
        </ol>
        {depois.length > 0 && !b && (
          <p className="mt-3 text-sm text-cinza-texto">
            Se perder, depois vêm: {depois.map((o) => `${Math.max(1, Math.round(o.minutos_ate_embarque - (primeiro.minutos_ate_embarque - minutosAteEmbarque)))} min`).join(" e ")}.
          </p>
        )}
        {rota.pernas.map((p) => (avisos[p.servico]?.length ? <div key={p.servico} className="mt-4"><AvisosDaOperacao servico={p.servico} avisos={avisos[p.servico]} /></div> : null))}
        <div className="mt-4 flex flex-wrap gap-2">
          <BotaoOuvir texto={falaDaRota(rota, minutosAteEmbarque)} />
          <Botao aria-pressed={selecionada} onClick={onVerNoMapa} className={selecionada ? "border-azul-rio bg-azul-claro" : ""}>
            <MapPin size={16} strokeWidth={1.5} aria-hidden="true" /> {selecionada ? "Mostrando no mapa" : "Ver no mapa"}
          </Botao>
        </div>
      </div>
    </li>
  );
}
