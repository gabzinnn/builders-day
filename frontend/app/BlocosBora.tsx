"use client";

import { Bus, Clock, Footprints, Route } from "lucide-react";
import type { BlocoBora, EtapaViagem } from "@/lib/tipos";
import { MapaRotasCarregavel } from "./MapaRotasCarregavel";

const min = (m: number) => (m < 1 ? "menos de 1 min" : `${Math.round(m)} min`);

// Os blocos visuais de uma resposta do Bora. Cada número vem do backend (dados reais), nunca do texto da IA.
// Tudo o que está no mapa e nos gráficos também está escrito, para quem usa leitor de tela.
export function BlocosBora({ blocos }: { blocos: BlocoBora[] }) {
  return (
    <div className="mt-3 grid gap-3">
      {blocos.map((b, i) => {
        if (b.tipo === "rota") return <BlocoRota key={i} bloco={b} />;
        if (b.tipo === "comparacao") return <BlocoComparacao key={i} bloco={b} />;
        if (b.tipo === "proximos") return <BlocoProximos key={i} bloco={b} />;
        return <BlocoLinha key={i} bloco={b} />;
      })}
    </div>
  );
}

const COR_ETAPA: Record<EtapaViagem["modo"], string> = { a_pe: "bg-nevoa border-linha", espera: "bg-amarelo-sol/40 border-amarelo-sol", onibus: "bg-azul-rio border-azul-rio" };

function BlocoRota({ bloco }: { bloco: Extract<BlocoBora, { tipo: "rota" }> }) {
  const [ida, volta] = [bloco.a_pe.find((a) => a.rotulo === "até o ponto"), bloco.a_pe.find((a) => a.rotulo === "até o destino")];
  const origem = ida ? { nome: "Saída", lat: ida.de[0], lng: ida.de[1] } : { ...bloco.rota.embarque };
  const destino = volta ? { nome: "Destino", lat: volta.para[0], lng: volta.para[1] } : { ...bloco.rota.desembarque };
  const total = bloco.linha_do_tempo.reduce((s, e) => s + e.minutos, 0) || 1;
  return (
    <section aria-label={`Rota ${bloco.servico}`} className="overflow-hidden rounded-cartao border border-linha bg-white shadow-sm">
      <div className="flex flex-wrap items-baseline justify-between gap-2 p-4">
        <h3 className="flex items-center gap-2 font-semibold"><Route size={18} strokeWidth={1.5} aria-hidden="true" /> {bloco.servico.includes("+") ? `Linhas ${bloco.servico}` : `Linha ${bloco.servico}`}</h3>
        <p className="text-lg font-semibold">{min(bloco.minutos_total)} <span className="text-sm font-normal text-cinza-texto">porta a porta</span></p>
      </div>
      <MapaRotasCarregavel origem={origem} destino={destino} rota={bloco.rota} mostrarOrigemDestino={Boolean(ida && volta)} />
      <div className="p-4">
        <p className="text-sm font-medium">Passo a passo</p>
        <div aria-hidden="true" className="mt-2 flex h-4 overflow-hidden rounded-full border border-linha">
          {bloco.linha_do_tempo.filter((e) => e.minutos > 0).map((e, i) => (
            <div key={i} className={`border-r ${COR_ETAPA[e.modo]}`} style={{ width: `${(100 * e.minutos) / total}%` }} title={`${e.rotulo}: ${min(e.minutos)}`} />
          ))}
        </div>
        <ol className="mt-3 grid gap-2">
          {bloco.linha_do_tempo.filter((e) => e.minutos > 0 || e.modo === "onibus").map((e, i) => (
            <li key={i} className="flex items-center gap-3 text-sm">
              <span className={`grid size-8 shrink-0 place-items-center rounded-full border ${e.modo === "onibus" ? "border-azul-rio bg-azul-rio text-white" : e.modo === "espera" ? "border-amarelo-sol bg-amarelo-sol/40" : "border-linha bg-nevoa"}`}>
                {e.modo === "onibus" ? <Bus size={16} strokeWidth={1.5} aria-hidden="true" /> : e.modo === "espera" ? <Clock size={16} strokeWidth={1.5} aria-hidden="true" /> : <Footprints size={16} strokeWidth={1.5} aria-hidden="true" />}
              </span>
              <span className="flex-1">{e.rotulo}</span>
              <span className="font-medium">{min(e.minutos)}</span>
            </li>
          ))}
        </ol>
        {bloco.a_pe.length > 0 && (
          <p className="mt-3 text-xs text-cinza-texto">
            A pé: {bloco.a_pe.map((a) => `${a.metros} m ${a.rotulo}`).join(" e ")}. Estimativa em linha reta; o caminho pela rua pode ser um pouco maior.
          </p>
        )}
      </div>
    </section>
  );
}

function BlocoComparacao({ bloco }: { bloco: Extract<BlocoBora, { tipo: "comparacao" }> }) {
  const maior = Math.max(...bloco.itens.map((i) => i.valor), 1);
  return (
    <figure className="rounded-cartao border border-linha bg-white shadow-sm p-4">
      <figcaption className="font-semibold">{bloco.titulo}</figcaption>
      <ul className="mt-3 grid gap-2">
        {bloco.itens.map((item, i) => (
          <li key={item.rotulo} className="grid grid-cols-[6rem_1fr_auto] items-center gap-2 text-sm">
            <span className="truncate font-medium" title={item.rotulo}>{item.rotulo}</span>
            <span aria-hidden="true" className="h-5 rounded-p bg-nevoa">
              <span className={`block h-5 rounded-p ${i === 0 ? "bg-azul-rio" : "bg-azul-ceu"}`} style={{ width: `${Math.max(4, (100 * item.valor) / maior)}%` }} />
            </span>
            <span className="tabular-nums">{Math.round(item.valor)} {bloco.unidade}</span>
          </li>
        ))}
      </ul>
    </figure>
  );
}

function BlocoProximos({ bloco }: { bloco: Extract<BlocoBora, { tipo: "proximos" }> }) {
  return (
    <section aria-label={`Próximos ônibus em ${bloco.ponto}`} className="rounded-cartao border border-linha bg-white shadow-sm p-4">
      <h3 className="font-semibold">Próximos ônibus em {bloco.ponto}</h3>
      {bloco.itens.length === 0 ? <p className="mt-2 text-sm text-cinza-texto">Nenhum ônibus previsto nos próximos 30 minutos.</p> : (
        <ul className="mt-3 flex flex-wrap gap-2">
          {bloco.itens.map((i, k) => (
            <li key={k} className="flex items-center gap-2 rounded-p border border-linha px-3 py-2 text-sm">
              <span className="rounded-p bg-azul-rio px-2 py-0.5 font-semibold text-white">{i.linha}</span> {min(i.minutos)}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function BlocoLinha({ bloco }: { bloco: Extract<BlocoBora, { tipo: "linha" }> }) {
  return (
    <section aria-label={`Linha ${bloco.servico}`} className="rounded-cartao border border-linha bg-white shadow-sm p-4">
      <h3 className="flex items-center gap-2 font-semibold"><span className="rounded-p bg-azul-rio px-2 py-0.5 text-white">{bloco.servico}</span> agora</h3>
      <p className="mt-2 text-sm"><b>{bloco.onibus_rodando_agora}</b> ônibus rodando · sentidos: {bloco.sentidos.map((s) => `${s.destino} (${s.pontos} pontos)`).join(" e ")}</p>
      {bloco.avisos.length > 0 && <ul className="mt-2 grid gap-1 text-sm">{bloco.avisos.map((a, i) => <li key={i} className="rounded-p bg-atencao-fundo p-2">{a}</li>)}</ul>}
    </section>
  );
}
