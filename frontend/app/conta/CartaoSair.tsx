import { BotaoOuvir } from "@/components/BotaoOuvir";
import { Mensagem } from "@/components/Mensagem";
import { Letreiro } from "@/components/Letreiro";
import { SeloLinha } from "@/components/SeloLinha";
import type { QuandoSair } from "@/lib/api";

// "Saia em N min": o mesmo cartão grande da previsão, para cada trajeto da agenda.
export function CartaoSair({ item }: { item: QuandoSair }) {
  const sair = item.sair_em_min ?? null;
  const urgente = sair !== null && sair <= 3;
  return (
    <li className="overflow-hidden rounded-cartao bg-white shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-3 bg-azul-noite px-5 py-3 text-white">
        <h3 className="flex min-w-0 flex-wrap items-center gap-2 font-semibold">
          <span className="sr-only">{item.proximo ? `Linha ${item.proximo.servico}, ` : ""}{item.nome}</span>
          <Letreiro aria-hidden tamanho="p" className="px-3 py-1.5">{item.proximo && <span className="mr-3">{item.proximo.servico}</span>}{item.nome}</Letreiro>
          <span className="rounded-full bg-white/15 px-2 py-0.5 text-xs font-semibold">{item.hoje ? `Hoje às ${item.hora_planejada}` : "Não é dia deste trajeto"}</span>
        </h3>
        <BotaoOuvir texto={[...(item.problemas ?? []), item.frase].join(" ")} />
      </div>
      <div className="p-5">
        {item.problemas && item.problemas.length > 0 && (
          <Mensagem tom="atencao" role="status" className="mb-4" titulo="Atenção no seu trajeto">
            <ul className="list-disc pl-5">{item.problemas.map((p) => <li key={p}>{p}</li>)}</ul>
          </Mensagem>
        )}
        {sair !== null && item.proximo ? (
          <div className={`flex flex-wrap items-end justify-between gap-3 rounded-cartao p-4 ${urgente ? "bg-amarelo-sol" : "bg-azul-claro"}`}>
            <div>
              <p className="text-sm font-semibold text-azul-noite">{sair === 0 ? "Hora de sair" : "Saia de casa em"}</p>
              <p className="text-5xl font-semibold tabular-nums leading-none text-azul-noite">
                {sair === 0 ? "agora" : <>{sair}<span className="ml-2 text-xl font-medium text-azul-noite/70">min</span></>}
              </p>
            </div>
            <p className="text-right text-sm text-azul-noite">
              {item.sair_as && <>Saia às <b className="font-mono text-base font-medium">{item.sair_as}</b><br /></>}
              A {item.proximo.servico} passa no ponto às <b className="font-mono text-base font-medium">{item.proximo.chegada}</b>
            </p>
          </div>
        ) : (
          <p className="rounded-cartao bg-nevoa p-4 text-azul-noite">{item.frase}</p>
        )}
        {item.alternativas && item.alternativas.length > 0 && (
          <div className="mt-4">
            <h4 className="text-sm font-semibold">Outras opções agora</h4>
            <ul className="mt-2 grid gap-2">
              {item.alternativas.map((a, i) => (
                <li key={i} className="flex flex-wrap items-center gap-2 rounded-p border border-linha bg-nevoa p-3 text-sm">
                  {a.linhas.map((l, j) => <span key={j} className="inline-flex items-center gap-1">{j > 0 && <span aria-hidden="true">→</span>}<SeloLinha linha={l} /></span>)}
                  <span>Embarque em <b>{a.embarque}</b> ({a.metros_ate_embarque} m a pé) · ônibus em <b>{a.onibus_em_min} min</b> · chega por volta das <b className="font-mono">{a.chega_as}</b> ({a.minutos_total} min{a.trocas ? `, ${a.trocas} troca` : ""})</span>
                </li>
              ))}
            </ul>
          </div>
        )}
        <p className="mt-3 text-sm text-cinza-texto">
          Ponto: <b className="text-azul-noite">{item.origem}</b>
          {item.depois && item.depois.length > 0 && <> · depois vêm em {item.depois.map((d) => `${d.chega_em_min} min`).join(" e ")}</>}
        </p>
      </div>
    </li>
  );
}
