"use client";

import { Download } from "lucide-react";
import { useState } from "react";
import type { Concordancia } from "@/lib/tipos";

type Arquivo = "eventos.csv" | "decisoes.csv";
const ARQUIVOS: Arquivo[] = ["eventos.csv", "decisoes.csv"];
const pct = (v: number | null) => (v === null ? "—" : `${v.toLocaleString("pt-BR", { maximumFractionDigits: 1 })}%`);

// Barra com a meta marcada: o preenchimento é o valor, o traço é a meta da Prefeitura.
function Barra({ rotulo, valor, meta }: { rotulo: string; valor: number | null; meta?: number }) {
  const v = valor ?? 0;
  return (
    <div>
      <p className="flex flex-wrap items-baseline justify-between gap-x-3 text-sm font-medium">
        <span>{rotulo}</span>
        <span className="font-mono text-xl font-semibold text-azul-noite">{pct(valor)}</span>
      </p>
      <div role="meter" aria-valuenow={v} aria-valuemin={0} aria-valuemax={100} aria-valuetext={valor === null ? "sem dados" : `${pct(valor)}${meta ? `, meta de ${meta}%` : ""}`} aria-label={rotulo}
        className="relative my-2 h-3 overflow-hidden rounded bg-azul-claro">
        <i className={`block h-full ${meta !== undefined && v >= meta ? "bg-no-horario" : "bg-azul-rio"}`} style={{ width: `${Math.min(100, v)}%` }} />
        {meta !== undefined && <i aria-hidden="true" className="absolute inset-y-0 w-0.5 bg-azul-noite" style={{ left: `${meta}%` }} />}
      </div>
      {meta !== undefined && <p className="text-xs text-cinza-texto">Meta da Prefeitura: {meta}%{valor !== null && (valor >= meta ? " (atingida)" : " (ainda não atingida)")}</p>}
    </div>
  );
}

// Entregas e concordância: baixar eventos.csv e decisoes.csv do deploy e ver quanto a operadora concordou com a IA.
export function PainelEntregas({ concordancia, erroConcordancia, onBaixar }: {
  concordancia: Concordancia | null; erroConcordancia: string | null; onBaixar: (arquivo: Arquivo) => Promise<void>;
}) {
  const [baixando, setBaixando] = useState<Arquivo | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [feito, setFeito] = useState<Arquivo | null>(null);

  async function baixar(arquivo: Arquivo) {
    setBaixando(arquivo); setErro(null); setFeito(null);
    try {
      await onBaixar(arquivo);
      setFeito(arquivo);
    } catch (e) {
      setErro((e as { mensagem?: string }).mensagem ?? `Não foi possível baixar o ${arquivo} agora. Tente de novo.`);
    } finally {
      setBaixando(null);
    }
  }

  const c = concordancia;
  return (
    <section aria-labelledby="titulo-entregas" className="rounded-cartao border border-linha bg-white p-5 sm:p-6">
      <h2 id="titulo-entregas" className="text-lg font-semibold">Entregas e concordância</h2>
      <p className="mt-1 max-w-prose text-sm text-cinza-texto">Baixe os arquivos do evento direto do registro do deploy, nas colunas oficiais e sem os casos do modo caos.</p>

      <div className="mt-3 flex flex-wrap gap-2">
        {ARQUIVOS.map((a) => (
          <button key={a} type="button" onClick={() => baixar(a)} disabled={baixando !== null}
            className="inline-flex min-h-11 items-center justify-center gap-2 rounded-p border border-linha bg-white px-4 py-2 text-sm font-semibold text-azul-noite hover:bg-nevoa disabled:opacity-60">
            <Download size={16} strokeWidth={1.5} aria-hidden="true" /> {baixando === a ? `Baixando ${a}…` : `Baixar ${a}`}
          </button>
        ))}
      </div>
      <div aria-live="polite">
        {erro && <p role="alert" className="mt-2 rounded-p bg-critico-fundo p-3 text-sm text-critico">{erro}</p>}
        {feito && <p className="mt-2 text-sm text-no-horario">{feito} baixado.</p>}
      </div>

      <h3 className="mt-5 text-base font-semibold">Concordância IA × operadora</h3>
      {erroConcordancia && <p role="alert" className="mt-2 rounded-p bg-critico-fundo p-3 text-sm text-critico">{erroConcordancia}</p>}
      {!c && !erroConcordancia && <p className="mt-2 text-sm text-cinza-texto">Carregando…</p>}
      {c && c.decisoes === 0 && (
        <p className="mt-2 rounded-cartao border border-dashed border-azul-ceu p-4 text-sm text-cinza-texto">Ainda sem decisões. Quando a operadora aceitar, ajustar ou rejeitar um alerta, a concordância com a IA aparece aqui.</p>
      )}
      {c && c.decisoes > 0 && (
        <div className="mt-3 grid gap-4">
          <Barra rotulo="Concordância estrita (aceitou sem mudar nada)" valor={c.concordancia_estrita_pct} meta={c.meta_prefeitura_pct} />
          <Barra rotulo="Concordância na recomendação (avisar ou não avisar)" valor={c.concordancia_na_recomendacao_pct} />
          <p className="text-sm">
            <b>{c.decisoes}</b> {c.decisoes === 1 ? "decisão" : "decisões"}: aceitou <b>{c.aceitou}</b>, ajustou <b>{c.ajustou}</b>, rejeitou <b>{c.rejeitou}</b>.
            {c.sem_parecer_da_ia > 0 && <span className="text-cinza-texto"> {c.sem_parecer_da_ia} sem parecer da IA ficam fora do percentual.</span>}
          </p>
          <p className="rounded-p bg-nevoa p-3 text-sm">
            O revisor discordou da triagem <b>{c.revisor_discordou}</b> {c.revisor_discordou === 1 ? "vez" : "vezes"}; a operadora deu razão a ele em <b>{c.operadora_deu_razao_ao_revisor}</b>.
          </p>
          {Object.keys(c.por_tipo).length > 0 && (
            <div>
              <p className="text-sm font-semibold">Por tipo de evento</p>
              <ul className="mt-1 grid gap-1 text-sm">
                {Object.entries(c.por_tipo).map(([tipo, v]) => (
                  <li key={tipo} className="flex justify-between gap-3 border-t border-linha py-1 first:border-t-0">
                    <span>{tipo} <span className="text-cinza-texto">({v.decisoes} {v.decisoes === 1 ? "decisão" : "decisões"})</span></span>
                    <span className="font-mono">{pct(v.concordancia_estrita_pct)}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
