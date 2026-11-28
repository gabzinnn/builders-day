import { SeloLinha } from "@/components/SeloLinha";
import type { Dia, Rotina } from "@/lib/api";
import { DIAS } from "./EditorRotina";

// A semana da rotina: cada dia com os trajetos daquele dia, em ordem de horário, como pequenos tickets.
// O dia de hoje fica marcado. No celular, os dias viram uma lista; do tablet em diante, sete colunas.
function hojeNoRio(): Dia {
  const nome = new Intl.DateTimeFormat("en-US", { timeZone: "America/Sao_Paulo", weekday: "short" }).format(new Date());
  return ({ Sun: "dom", Mon: "seg", Tue: "ter", Wed: "qua", Thu: "qui", Fri: "sex", Sat: "sab" } as Record<string, Dia>)[nome] ?? "seg";
}

export function CalendarioSemana({ rotinas, hoje }: { rotinas: Rotina[]; hoje?: Dia }) {
  const dia = hoje ?? hojeNoRio();
  return (
    <section aria-labelledby="titulo-semana" className="surge">
      <h2 id="titulo-semana" className="text-lg font-semibold">Minha semana</h2>
      <p className="text-sm text-cinza-texto">Os ônibus que você pega em cada dia, na ordem do horário.</p>
      <ol className="mt-4 grid gap-2 sm:grid-cols-7">
        {DIAS.map((d) => {
          const doDia = rotinas.filter((r) => r.dias.includes(d.id)).sort((a, b) => a.hora.localeCompare(b.hora));
          const ehHoje = d.id === dia;
          return (
            <li key={d.id} aria-current={ehHoje ? "date" : undefined}
              className={`flex min-h-24 min-w-0 gap-3 rounded-cartao p-3 sm:flex-col ${ehHoje ? "bg-azul-noite text-white" : "bg-white/60"}`}>
              <p className={`w-12 shrink-0 font-mono text-sm font-bold uppercase sm:w-auto ${ehHoje ? "text-amarelo-sol" : "text-cinza-texto"}`}>
                {d.curto}{ehHoje && <span className="sr-only"> (hoje)</span>}
              </p>
              {doDia.length === 0 ? (
                <p className={`text-xs ${ehHoje ? "text-azul-claro" : "text-cinza-texto"}`}>Livre</p>
              ) : (
                <ul className="grid min-w-0 flex-1 gap-2">
                  {doDia.map((r, i) => (
                    <li key={`${r.nome}-${i}`} className={`min-w-0 overflow-hidden border-l-4 px-2 py-1.5 text-xs ${ehHoje ? "border-amarelo-sol bg-white/10" : "border-azul-rio bg-white"}`}>
                      <span className="flex flex-wrap items-center gap-1.5">
                        <b className="font-mono text-sm">{r.hora}</b>
                        {r.linha && <SeloLinha linha={r.linha} sobre={ehHoje ? "escuro" : "claro"} className="!px-1.5 !py-0.5 !text-xs" />}
                      </span>
                      <span className="mt-0.5 block truncate" title={r.nome}>{r.nome}</span>
                    </li>
                  ))}
                </ul>
              )}
            </li>
          );
        })}
      </ol>
    </section>
  );
}
