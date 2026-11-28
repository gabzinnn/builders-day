import { CircleCheck, Clock, MapPin, Megaphone, TrafficCone, TriangleAlert, Wrench } from "lucide-react";
import { Botao } from "@/components/Botao";
import { BotaoOuvir } from "@/components/BotaoOuvir";
import { Letreiro } from "@/components/Letreiro";
import { Ticket } from "@/components/Ticket";
import type { Aviso, Rota, StatusOnibus } from "@/lib/api";
import { minutosAPe, textoDistancia } from "@/lib/geo";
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
  const urgente = minutosAteEmbarque <= 3;
  // Trajeto com paradas: a linha passa pelo centro de cada bolinha e liga uma parada à próxima (a última não tem linha para baixo).
  const passo = `relative pl-7 before:absolute before:left-0 before:top-1 before:z-10 before:size-3.5 before:rounded-full before:border-[3px] before:border-azul-rio after:absolute after:left-[6px] after:top-3 after:-bottom-3 after:w-0.5 after:bg-azul-rio/40 last:after:hidden ${selecionada ? "before:bg-amarelo-sol" : "before:bg-white"}`;
  // Sem caixa: o tempo em número grande à esquerda, a "frente do ônibus" (letreiro) e a viagem como uma linha de pontos.
  // Entre uma opção e outra, só o tracejado da rua. A escolhida no mapa ganha a faixa amarela na lateral.
  return (
    <Ticket as="li" destaque={selecionada}
      topo={
        <div className="grid gap-4 sm:grid-cols-[minmax(9rem,auto)_1fr] sm:gap-8">
          <div>
            <p className="text-sm text-cinza-texto">{minutosAteEmbarque < 1 ? "O ônibus está chegando" : "Ônibus no ponto em"}</p>
            <p className={`font-mono text-5xl font-bold tabular-nums leading-none ${urgente && !selecionada ? "text-vermelho-carioca" : "text-azul-noite"}`}>
              {minutosAteEmbarque < 1 ? "já" : <>{Math.round(minutosAteEmbarque)}<span className="ml-1 text-xl font-medium text-cinza-texto">min</span></>}
            </p>
            {/* Uma informação por linha, sem quebrar no meio ("710 / m a pé"); a coluna cresce até o texto caber. */}
            <p className="mt-2 grid text-sm text-cinza-texto [&>span]:whitespace-nowrap">
              <span>chega às <b className="font-mono text-azul-noite">{horaRio(chegaDestino)}</b></span>
              <span>{Math.round(rota.minutos_total)} min no total</span>
              {rota.atraso_operacao_min ? <span className="font-medium text-critico">inclui ~{rota.atraso_operacao_min} min de atraso informado</span> : null}
              <span>{textoDistancia(rota.caminhada_m)} a pé (~{minutosAPe(rota.caminhada_m)} min)</span>
            </p>
          </div>
          <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-2">
          <span className="sr-only">Linha {a.servico}{b ? ` e depois linha ${b.servico}` : ""}, rumo a {rota.destino}</span>
          <Letreiro aria-hidden className="px-3 py-1.5">
            <span className="mr-3">{a.servico}{b && <> › {b.servico}</>}</span>{rota.destino}
          </Letreiro>
          <span className="text-sm font-medium text-cinza-texto">{b ? "1 troca" : "direto"}</span>
          {vitorias.map((v) => (
            <span key={v} className={`rounded-full px-2 py-0.5 text-xs font-semibold ${selecionada ? "bg-azul-noite text-amarelo-sol" : "bg-amarelo-sol text-azul-noite"}`}>{CRITERIOS.find((c) => c.id === v)?.nome}</span>
          ))}
        </div>
          </div>
        </div>
      }
      rodape={
        <>
        <ol className="grid gap-3 text-sm">
          <li className={passo}>Ande até o ponto <b>{a.embarque.nome}</b>, a {textoDistancia(a.embarque.metros)}.</li>
          <li className={passo}>Pegue a <b>{a.servico}</b>: {Math.round(primeiro.minutos_no_onibus)} min no ônibus <span className="text-cinza-texto">({primeiro.estimado ? `estimado, um a cada ~${primeiro.intervalo_min} min` : primeiro.id_veiculo})</span>{b && <>, até <b>{a.desembarque.nome}</b></>}.<Status s={primeiro.status} /></li>
          {b ? (
            <>
              <li className={passo}>
                Troque de ônibus: {caminhaTroca > 0 ? <>ande {textoDistancia(caminhaTroca)} até <b>{b.embarque.nome}</b> e espere</> : <>no mesmo ponto, espere</>} a {b.servico}
                {(rota.troca?.espera_min ?? 0) >= 1 && <> (cerca de {Math.round(rota.troca!.espera_min)} min)</>}.
              </li>
              <li className={passo}>Pegue a <b>{b.servico}</b>: {Math.round(b.onibus[0].minutos_no_onibus)} min no ônibus <span className="text-cinza-texto">({b.onibus[0].estimado ? `estimado, um a cada ~${b.onibus[0].intervalo_min} min` : b.onibus[0].id_veiculo})</span>.<Status s={b.onibus[0].status} /></li>
              <li className={passo}>Desça em <b>{b.desembarque.nome}</b>, a {textoDistancia(b.desembarque.metros)} do destino.</li>
            </>
          ) : (
            <li className={passo}>Desça em <b>{a.desembarque.nome}</b>, a {textoDistancia(a.desembarque.metros)} do destino.</li>
          )}
        </ol>
        {depois.length > 0 && !b && (
          <p className="mt-3 text-sm text-cinza-texto">
            Se perder, depois vêm em {depois.map((o) => `${Math.max(1, Math.round(o.minutos_ate_embarque - (primeiro.minutos_ate_embarque - minutosAteEmbarque)))} min`).join(" e ")}.
          </p>
        )}
        {rota.pernas.map((p) => (avisos[p.servico]?.length ? <div key={p.servico} className="mt-4"><AvisosDaOperacao servico={p.servico} avisos={avisos[p.servico]} /></div> : null))}
        <div className="mt-4 flex flex-wrap gap-2">
          <BotaoOuvir texto={falaDaRota(rota, minutosAteEmbarque)} />
          <Botao aria-pressed={selecionada} onClick={onVerNoMapa} className={selecionada ? "!bg-azul-noite !text-white !border-azul-noite" : ""}>
            <MapPin size={16} strokeWidth={1.5} aria-hidden="true" /> {selecionada ? "Mostrando no mapa" : "Ver no mapa"}
          </Botao>
        </div>
        </>
      } />
  );
}

// Status do ônibus, interpretado no backend (trânsito x possível problema no veículo x aviso da operação). É leitura, não fato.
const ESTILO: Record<StatusOnibus["codigo"], [typeof Clock, string]> = {
  no_horario: [CircleCheck, "bg-no-horario-fundo text-no-horario"],
  transito: [TrafficCone, "bg-atencao-fundo text-atencao"],
  problema_veiculo: [Wrench, "bg-critico-fundo text-critico"],
  saiu_tarde: [Clock, "bg-atencao-fundo text-atencao"],
  relato: [Megaphone, "bg-critico-fundo text-critico"],
  evitar: [TriangleAlert, "bg-critico-fundo text-critico font-semibold"],
};
function Status({ s }: { s?: StatusOnibus }) {
  if (!s) return null;
  const [Icone, cor] = ESTILO[s.codigo] ?? ESTILO.no_horario;
  return (
    <span className={`mt-1 flex w-fit items-start gap-1.5 rounded-p px-2 py-1 text-xs font-medium ${cor}`}>
      <Icone size={14} strokeWidth={1.75} aria-hidden="true" className="mt-px shrink-0" /> {s.texto}
    </span>
  );
}
