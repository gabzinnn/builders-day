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
    <li className="surge border-b-2 border-dashed border-azul-rio/25 py-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h3 className="flex min-w-0 flex-wrap items-center gap-2 font-semibold">
          <span className="sr-only">{item.proximo ? `Linha ${item.proximo.servico}, ` : ""}{item.nome}</span>
          <Letreiro aria-hidden tamanho="p" className="px-3 py-1.5">{item.proximo && <span className="mr-3">{item.proximo.servico}</span>}{item.nome}</Letreiro>
          <span className="text-sm font-medium text-cinza-texto">{item.hoje ? `Hoje às ${item.hora_planejada}` : "Não é dia deste trajeto"}</span>
        </h3>
        <BotaoOuvir texto={[...(item.problemas ?? []), item.frase].join(" ")} />
      </div>
      <div className="mt-5">
        {item.problemas && item.problemas.length > 0 && (
          <Mensagem tom="atencao" role="status" className="mb-4" titulo="Atenção no seu trajeto">
            <ul className="list-disc pl-5">{item.problemas.map((p) => <li key={p}>{p}</li>)}</ul>
          </Mensagem>
        )}
        {sair !== null && item.proximo ? (
          <div className="grid gap-3 sm:grid-cols-[auto_1fr] sm:items-end sm:gap-10">
            <div>
              <p className={`text-sm font-semibold ${urgente ? "text-vermelho-carioca" : "text-cinza-texto"}`}>{sair === 0 ? "Hora de sair" : "Saia de casa em"}</p>
              <p className="font-mono text-6xl font-bold tabular-nums leading-none text-azul-noite">
                {sair === 0 ? "agora" : <>{sair}<span className="ml-2 text-xl font-medium text-cinza-texto">min</span></>}
              </p>
            </div>
            <p className="text-sm text-cinza-texto">
              {item.sair_as && <>Saia às <b className="font-mono text-base font-medium">{item.sair_as}</b><br /></>}
              A {item.proximo.servico} passa no ponto às <b className="font-mono text-base font-medium">{item.proximo.chegada}</b>
              {item.troca && <><br />Chega à troca às <b className="font-mono text-base font-medium">{item.troca.chega_na_troca}</b> e o {item.troca.servico} passa em {item.troca.ponto} às <b className="font-mono text-base font-medium">{item.troca.chegada}</b> ({item.troca.folga_min} min de folga)</>}
            </p>
          </div>
        ) : (
          <p className="text-azul-noite">{item.frase}</p>
        )}
        {item.troca && item.troca.sairia_antes_min > 0 && (
          <p className="mt-3 border-l-2 border-amarelo-sol py-1 pl-3 text-sm">Não adianta sair mais cedo: o ônibus anterior só te deixaria <b>{item.troca.sairia_antes_min} min a mais</b> esperando o {item.troca.servico} na troca.</p>
        )}
        {item.alternativas && item.alternativas.length > 0 && (
          <div className="mt-4">
            <h4 className="text-sm font-semibold">Outras opções agora</h4>
            <ul className="mt-2 grid gap-2">
              {item.alternativas.map((a, i) => (
                <li key={i} className="flex flex-wrap items-center gap-2 border-l-2 border-amarelo-sol py-1 pl-3 text-sm">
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
