"use client";

import { ChevronRight, Footprints } from "lucide-react";
import { useEffect, useState } from "react";
import { buscarLinhasPerto, buscarRotas, type LinhaPerto, type Modo, type Rota } from "@/lib/api";
import type { Lugar } from "@/lib/geocodificar";
import { minutosAPe, textoDistancia } from "@/lib/geo";
import { SeloLinha } from "@/components/SeloLinha";

export type Alvo = { servico: string; shape_id: string; stop_id: string };
type Opcao = { chave: string; linhas: string[]; alvo: Alvo; titulo: string; detalhe: string };

// "Por linha" a partir da origem e do destino: primeiro as rotas que chegam lá (a primeira linha de cada uma),
// depois as linhas que só aproximam. A tela abre a linha no ponto de embarque certo, em vez de uma linha qualquer.
export function LinhasSugeridas({ origem, destino, modo, onEscolher }: {
  origem: Lugar; destino: Lugar; modo: Modo; onEscolher: (a: Alvo, automatico: boolean) => void;
}) {
  const [opcoes, setOpcoes] = useState<Opcao[]>();

  useEffect(() => {
    let vivo = true;
    Promise.all([buscarRotas(origem, destino, modo).then((r) => r.rotas).catch(() => [] as Rota[]), buscarLinhasPerto(origem, destino, modo).catch(() => [] as LinhaPerto[])])
      .then(([rotas, perto]) => {
        if (!vivo) return;
        const vistas = new Set<string>();
        const lista: Opcao[] = [];
        for (const r of [...rotas].sort((a, b) => a.minutos_total - b.minutos_total)) {
          if (vistas.has(r.servico)) continue;
          vistas.add(r.servico);
          const [a, b] = r.pernas;
          lista.push({
            chave: `r-${r.servico}`, linhas: r.pernas.map((p) => p.servico),
            alvo: { servico: a.servico, shape_id: a.shape_id, stop_id: a.embarque.stop_id },
            titulo: b ? `Pegue o ${a.servico} e troque para o ${b.servico} em ${a.desembarque.nome}` : `Chega lá direto, rumo a ${a.destino}`,
            detalhe: `Embarque em ${a.embarque.nome} (${textoDistancia(a.embarque.metros)}, ~${minutosAPe(a.embarque.metros)} min a pé) · ~${Math.round(r.minutos_total)} min no total`,
          });
        }
        for (const l of perto) {
          if (vistas.has(l.servico)) continue;
          vistas.add(l.servico);
          lista.push({
            chave: `p-${l.servico}`, linhas: [l.servico], alvo: { servico: l.servico, shape_id: l.shape_id, stop_id: l.embarque.stop_id },
            titulo: `Te deixa a ${textoDistancia(l.desembarque.metros)} do destino (~${Math.round(l.desembarque.minutos_a_pe)} min a pé)`,
            detalhe: `Embarque em ${l.embarque.nome}, desça em ${l.desembarque.nome}${l.onibus_no_ar ? "" : " · nenhum ônibus no ar agora"}`,
          });
        }
        setOpcoes(lista.slice(0, 6));
        if (lista[0]) onEscolher(lista[0].alvo, true);
      });
    return () => { vivo = false; };
    // onEscolher muda a cada render da tela; só refaz quando a viagem muda
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [origem, destino, modo]);

  return (
    <section aria-labelledby="titulo-sugeridas" className="mt-4">
      <h2 id="titulo-sugeridas" className="font-semibold">Linhas para ir até {destino.nome}</h2>
      <p className="text-sm text-cinza-texto">Pela sua origem ({origem.nome}). Caminhada estimada em linha reta: a rua de verdade pode ser um pouco mais longa.</p>
      {opcoes === undefined && <p className="mt-3 animate-pulse text-sm text-cinza-texto motion-reduce:animate-none" aria-live="polite">Procurando as linhas que levam você até lá…</p>}
      {opcoes?.length === 0 && <p className="mt-3 text-sm text-cinza-texto">Nenhuma linha que passa perto de você chega perto desse destino agora. Escolha a linha abaixo.</p>}
      <ul className="mt-3 grid gap-2">
        {opcoes?.map((o) => (
          <li key={o.chave}>
            <button type="button" onClick={() => onEscolher(o.alvo, false)}
              className="group flex w-full items-center gap-3 rounded-cartao bg-white px-4 py-3 text-left shadow-sm transition-colors hover:bg-azul-claro">
              <span className="flex shrink-0 items-center gap-1">{o.linhas.map((l, i) => <span key={l} className="flex items-center gap-1">{i > 0 && <ChevronRight size={14} aria-hidden="true" />}<SeloLinha linha={l} /></span>)}</span>
              <span className="min-w-0 flex-1">
                <b className="block text-sm">{o.titulo}</b>
                <span className="flex items-start gap-1 text-xs text-cinza-texto"><Footprints size={14} strokeWidth={1.5} aria-hidden="true" className="mt-0.5 shrink-0" />{o.detalhe}</span>
              </span>
              <ChevronRight size={18} strokeWidth={1.5} aria-hidden="true" className="shrink-0 text-azul-rio" />
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
