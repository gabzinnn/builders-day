import { BotaoOuvir } from "@/components/BotaoOuvir";
import { Letreiro } from "@/components/Letreiro";
import { Ticket } from "@/components/Ticket";
import { horaRio } from "@/lib/hora";
import { RotaOndas } from "./RotaOndas";

export type Proximo = { id_veiculo: string; chegada_prevista: string; minutos: number };

const frase = (m: number) => (m < 1 ? "Chegando!" : m <= 3 ? "Já já chega" : "A caminho");

// O mais importante da tela: quando o próximo ônibus chega, grande e fácil de ler de longe.
export function CartaoProximo({ servico, destino, ponto, proximos, fala }: {
  servico: string; destino: string; ponto: string; proximos: Proximo[]; fala: string;
}) {
  const [primeiro, ...depois] = proximos;
  return (
    <Ticket as="section" rotulo="titulo-proximo"
      topo={
        <>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 id="titulo-proximo" className="min-w-0">
          <span className="sr-only">Linha {servico} rumo a {destino}</span>
          <Letreiro aria-hidden className="px-3 py-2"><span className="mr-3">{servico}</span>{destino}</Letreiro>
        </h2>
        <BotaoOuvir texto={fala} />
      </div>
          <div className="mt-6" aria-live="polite">
            {primeiro ? (
            <div className="grid gap-4 sm:grid-cols-[auto_1fr] sm:items-end sm:gap-10">
              <div>
                <p className={`inline-flex items-center gap-2 text-sm font-semibold ${primeiro.minutos <= 3 ? "text-vermelho-carioca" : "text-no-horario"}`}>
                  <span aria-hidden="true" className={`size-2 rounded-full ${primeiro.minutos <= 3 ? "animate-pulse bg-vermelho-carioca motion-reduce:animate-none" : "bg-no-horario"}`} />{frase(primeiro.minutos)}
                </p>
                <p className="mt-1 font-mono text-7xl font-bold tabular-nums leading-none text-azul-noite sm:text-8xl">
                  {primeiro.minutos < 1 ? "já" : <>{Math.round(primeiro.minutos)}<span className="ml-2 text-2xl font-medium text-cinza-texto">min</span></>}
                </p>
              </div>
              <p className="text-sm text-cinza-texto">
                No ponto <b className="text-azul-noite">{ponto}</b><br />
                chega às <b className="font-mono text-base text-azul-noite">{horaRio(primeiro.chegada_prevista)}</b>, veículo <span className="font-mono">{primeiro.id_veiculo}</span>
              </p>
            </div>
            ) : (
          <div className="py-4">
            <p className="text-lg font-semibold">Nenhum ônibus da {servico} vem aí nos próximos 30 min</p>
            <p className="mt-1 text-cinza-texto">Tenta outro sentido, outra linha ou volta daqui a pouco.</p>
          </div>
            )}
          </div>
        </>
      }
      rodape={primeiro ? <>
            <div className="-mt-6"><RotaOndas minutos={primeiro.minutos} /></div>
            {depois.length > 0 && (
              <p className="mt-5 text-sm text-cinza-texto">
                Depois vêm: {depois.slice(0, 4).map((c, i) => (
                  <span key={c.id_veiculo}>{i > 0 && ", "}<b className="font-mono tabular-nums text-azul-noite">{Math.max(1, Math.round(c.minutos))} min</b> ({horaRio(c.chegada_prevista)})</span>
                ))}.
              </p>
            )}
      </> : undefined} />
  );
}
