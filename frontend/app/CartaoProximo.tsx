import { BotaoOuvir } from "@/components/BotaoOuvir";
import { Letreiro } from "@/components/Letreiro";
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
    <section aria-labelledby="titulo-proximo" className="surge overflow-hidden rounded-cartao bg-white shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-3 bg-azul-noite px-5 py-4 text-white">
        <h2 id="titulo-proximo" className="min-w-0 flex-1">
          <span className="sr-only">Linha {servico} rumo a {destino}</span>
          <Letreiro aria-hidden className="px-3 py-2"><span className="mr-3">{servico}</span>{destino}</Letreiro>
        </h2>
        <BotaoOuvir texto={fala} />
      </div>
      <div className="p-5" aria-live="polite">
        {primeiro ? (
          <>
            <p className="text-sm text-cinza-texto">Seu ponto: <b className="text-azul-noite">{ponto}</b></p>
            <div className={`mt-3 flex flex-wrap items-end justify-between gap-3 rounded-cartao p-4 ${primeiro.minutos <= 3 ? "bg-amarelo-sol" : "bg-azul-claro"}`}>
              <div>
                <p className={`inline-flex items-center gap-2 rounded-p px-2 py-1 text-sm font-semibold ${primeiro.minutos <= 3 ? "bg-white text-azul-noite" : "bg-no-horario-fundo text-no-horario"}`}>
                  <span aria-hidden="true" className={`size-2 rounded-full ${primeiro.minutos <= 3 ? "animate-pulse bg-vermelho-carioca motion-reduce:animate-none" : "bg-no-horario"}`} />{frase(primeiro.minutos)}
                </p>
                <p className="mt-1 text-6xl font-semibold tabular-nums leading-none text-azul-noite sm:text-7xl">
                  {primeiro.minutos < 1 ? "agora" : <>{Math.round(primeiro.minutos)}<span className="ml-2 text-2xl font-medium text-azul-noite/70">min</span></>}
                </p>
              </div>
              <p className="text-sm text-azul-noite">Chega às <b className="font-mono text-base font-medium">{horaRio(primeiro.chegada_prevista)}</b><br />Veículo <span className="font-mono">{primeiro.id_veiculo}</span></p>
            </div>
            <RotaOndas minutos={primeiro.minutos} />
            {depois.length > 0 && (
              <div className="mt-6">
                <h3 className="text-sm font-semibold">Depois vêm</h3>
                <ul className="mt-2 flex flex-wrap gap-2">
                  {depois.slice(0, 4).map((c) => (
                    <li key={c.id_veiculo} className="rounded-p border border-linha bg-nevoa px-3 py-2 text-sm">
                      <b className="tabular-nums">{Math.max(1, Math.round(c.minutos))} min</b> <span className="text-cinza-texto">· {horaRio(c.chegada_prevista)}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </>
        ) : (
          <div className="py-4 text-center">
            <p className="text-lg font-semibold">Nenhum ônibus da {servico} vem aí nos próximos 30 min</p>
            <p className="mt-1 text-cinza-texto">Tenta outro sentido, outra linha ou volta daqui a pouco.</p>
          </div>
        )}
      </div>
    </section>
  );
}
