"use client";

import { useEffect, useMemo, useState } from "react";
import { buscarAvisos, buscarRotas, type Aviso, type Modo, type Rota } from "@/lib/api";
import type { Lugar } from "@/lib/geocodificar";
import { CRITERIOS, ordenar, vitorias, type Criterio } from "@/lib/rotas";
import { Atualizado } from "@/components/Atualizado";
import { CartaoRota } from "./CartaoRota";
import { MapaRotasCarregavel } from "./MapaRotasCarregavel";

const ATUALIZA_MS = 30_000; // o desafio pede atualização a cada ~30 s
const minutosAte = (iso: string, agora: number) => Math.max(0, (new Date(iso).getTime() - agora) / 60_000);

// Passo 3: as opções de rota entre os dois lugares, com os ônibus que estão chegando.
export function Rotas({ origem, destino, modo, agora, onPorLinha }: {
  origem: Lugar; destino: Lugar; modo: Modo; agora: number | undefined; onPorLinha: () => void;
}) {
  const chave = `${origem.lat},${origem.lng}|${destino.lat},${destino.lng}|${modo}`;
  const [dados, setDados] = useState<{ chave: string; rotas: Rota[] }>();
  const [avisos, setAvisos] = useState<{ chave: string; porLinha: Record<string, Aviso[]> }>();
  const [erro, setErro] = useState<string>();
  const [criterio, setCriterio] = useState<Criterio>("rapida");
  const [escolhida, setEscolhida] = useState<string>();
  const [tick, setTick] = useState(0);                       // botão Atualizar: refaz a consulta agora
  const [atualizadoEm, setAtualizadoEm] = useState<number>();
  const [carregando, setCarregando] = useState(false);

  useEffect(() => {
    const atualiza = () => {
      setCarregando(true);
      return buscarRotas(origem, destino, modo).then((rotas) => { setDados({ chave, rotas }); setErro(undefined); setAtualizadoEm(Date.now()); })
        .catch((e: { mensagem?: string }) => setErro(e.mensagem ?? "Não deu para buscar as rotas agora. Tente de novo daqui a pouco."))
        .finally(() => setCarregando(false));
    };
    atualiza();
    const id = setInterval(atualiza, ATUALIZA_MS);
    return () => clearInterval(id);
  }, [origem, destino, modo, chave, tick]);

  const rotas = dados?.chave === chave ? dados.rotas : undefined;
  const lista = useMemo(() => (rotas ? ordenar(rotas, criterio) : []), [rotas, criterio]);

  // Avisos que a operação aprovou para as linhas das rotas mais prováveis. O detector e a triagem só rodam no replay: no ao vivo não há aviso.
  useEffect(() => {
    if (!rotas || modo !== "replay") return;
    const pernas = ordenar(rotas, "rapida").slice(0, 5).flatMap((r) => r.pernas);
    const unicas = [...new Map(pernas.map((p) => [p.servico, p.embarque.stop_id])).entries()];
    Promise.all(unicas.map(([servico, stop]) => buscarAvisos(servico, stop).then((a) => [servico, a] as const).catch(() => [servico, []] as const)))
      .then((pares) => setAvisos({ chave, porLinha: Object.fromEntries(pares) }));
  }, [rotas, modo, chave]);

  const mapa = lista.find((r) => r.shape_id === escolhida) ?? lista[0];

  if (erro && !rotas) return <p role="alert" className="rounded-cartao bg-critico-fundo p-4 text-critico">{erro}</p>;
  if (!rotas) {
    return (
      <div className="animate-pulse rounded-cartao border border-linha bg-white p-5 motion-reduce:animate-none" aria-live="polite">
        <p className="text-cinza-texto">Procurando os ônibus que levam você até lá…</p>
        <div className="mt-4 h-16 w-40 rounded-p bg-azul-claro" />
      </div>
    );
  }
  if (rotas.length === 0) {
    return (
      <div className="rounded-cartao border border-dashed border-azul-ceu bg-white p-6 text-center">
        <p className="text-lg font-semibold">Não achei ônibus a caminho entre esses dois lugares agora</p>
        <p className="mt-1 text-cinza-texto">Pode ser que as linhas não se encontrem, ou que ainda não haja ônibus no ar por perto. Tente outro destino ou veja os ônibus por linha.</p>
        <button type="button" onClick={onPorLinha} className="mt-4 min-h-12 rounded-p bg-azul-rio px-5 py-2 font-semibold text-white hover:bg-azul-noite">Ver os ônibus por linha</button>
      </div>
    );
  }

  return (
    <section aria-labelledby="titulo-rotas">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 id="titulo-rotas" className="text-lg font-semibold">{rotas.length === 1 ? "1 opção de rota" : `${rotas.length} opções de rota`}</h2>
        <Atualizado quando={atualizadoEm} carregando={carregando} onAtualizar={() => setTick((t) => t + 1)} />
      </div>
      <p className="text-sm text-cinza-texto">Rotas diretas e com uma troca de ônibus, só com ônibus a caminho agora.</p>
      <div role="radiogroup" aria-label="Ordenar as rotas" className="mt-3 inline-flex flex-wrap rounded-p border border-linha bg-white p-0.5 text-sm">
        {CRITERIOS.map((c) => (
          <button key={c.id} type="button" role="radio" aria-checked={criterio === c.id} onClick={() => setCriterio(c.id)}
            className={`min-h-10 rounded-p px-3 ${criterio === c.id ? "bg-azul-claro font-semibold text-azul-noite" : "text-cinza-texto hover:text-azul-noite"}`}>
            {c.nome}
          </button>
        ))}
      </div>

      {mapa && (
        <div className="mt-4 overflow-hidden rounded-cartao border border-linha bg-white">
          <MapaRotasCarregavel origem={origem} destino={destino} rota={mapa} />
        </div>
      )}

      <ul className="mt-4 grid gap-4">
        {lista.map((r) => (
          <CartaoRota key={r.shape_id} rota={r} vitorias={vitorias(rotas, r)} selecionada={r === mapa}
            minutosAteEmbarque={agora !== undefined ? minutosAte(r.onibus[0].chega_embarque, agora) : r.onibus[0].minutos_ate_embarque}
            avisos={avisos?.chave === chave ? avisos.porLinha : {}} onVerNoMapa={() => setEscolhida(r.shape_id)} />
        ))}
      </ul>
    </section>
  );
}
