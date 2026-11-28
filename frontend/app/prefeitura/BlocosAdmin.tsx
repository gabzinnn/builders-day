"use client";

import { BadgeCheck, CircleAlert, Download, ExternalLink, ListChecks } from "lucide-react";
import Link from "next/link";
import { Botao } from "@/components/Botao";
import type { BlocoAdmin } from "@/lib/api";
import { MapaMarcadoresCarregavel } from "./MapaMarcadoresCarregavel";

// Um renderizador por tipo de bloco. O backend valida o schema; aqui só desenhamos. Nada de HTML vindo do modelo.
export function BlocosAdmin({ blocos, onExportar }: { blocos: BlocoAdmin[]; onExportar?: () => void }) {
  const numeros = blocos.filter((b) => b.tipo === "numero");
  const outros = blocos.filter((b) => b.tipo !== "numero");
  return (
    <div className="grid gap-4">
      {numeros.length > 0 && <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">{numeros.map((b, i) => <BlocoNumero key={i} bloco={b} />)}</div>}
      {outros.map((b, i) => {
        switch (b.tipo) {
          case "texto": return b.formato === "boletim"
            ? <pre key={i} className="whitespace-pre-wrap rounded-cartao border border-linha bg-white shadow-sm p-4 font-sans text-base leading-relaxed">{b.texto}</pre>
            : <p key={i} className="max-w-prose">{b.texto}</p>;
          case "grafico": return <Grafico key={i} bloco={b} />;
          case "tabela": return <Tabela key={i} bloco={b} />;
          case "mapa": return (
            <figure key={i} className="overflow-hidden rounded-cartao border border-linha bg-white shadow-sm">
              <figcaption className="px-4 py-3 font-semibold">{b.titulo}</figcaption>
              {b.marcadores.length ? <MapaMarcadoresCarregavel marcadores={b.marcadores} alt={b.alt} /> : <p className="px-4 pb-4 text-cinza-texto">Nenhuma ocorrência com local conhecido.</p>}
            </figure>
          );
          case "fontes": return (
            <div key={i} className="text-sm text-cinza-texto">
              <p className="font-semibold text-azul-noite">Fontes</p>
              <ul className="mt-1 list-disc pl-5">{b.itens.map((f, j) => <li key={j}><b className="font-medium text-azul-noite">{f.nome}</b>{f.detalhe && `: ${f.detalhe}`}</li>)}</ul>
            </div>
          );
          case "acao": return b.acao === "exportar_boletim"
            ? <Botao key={i} variante="principal" onClick={onExportar} className="justify-self-start"><Download size={16} strokeWidth={1.5} aria-hidden="true" /> {b.rotulo}</Botao>
            : <Link key={i} href={b.acao === "abrir_fila" ? "/operador" : `/prefeitura?aba=ocorrencias${b.alvo ? `&linha=${encodeURIComponent(b.alvo)}` : ""}`}
                className="inline-flex min-h-10 items-center gap-2 justify-self-start rounded-p border border-linha bg-white px-3 py-2 text-sm font-medium hover:bg-nevoa">
                {b.acao === "abrir_fila" ? <ListChecks size={16} strokeWidth={1.5} aria-hidden="true" /> : <ExternalLink size={16} strokeWidth={1.5} aria-hidden="true" />} {b.rotulo}
              </Link>;
          default: return null;
        }
      })}
    </div>
  );
}

export function BlocoNumero({ bloco }: { bloco: Extract<BlocoAdmin, { tipo: "numero" }> }) {
  return (
    <div className="rounded-cartao border border-linha bg-white shadow-sm p-4">
      <p className="text-sm text-cinza-texto">{bloco.rotulo}</p>
      <p className="mt-1 font-mono text-3xl font-medium tabular-nums text-azul-noite">
        {bloco.valor === null ? "—" : bloco.valor.toLocaleString("pt-BR", { maximumFractionDigits: 1 })}
        {bloco.unidade && bloco.valor !== null && <span className="ml-1 text-base text-cinza-texto">{bloco.unidade}</span>}
      </p>
      {bloco.variacao_pct !== null && <p className="text-sm text-cinza-texto">{bloco.variacao_pct > 0 ? "+" : ""}{bloco.variacao_pct.toLocaleString("pt-BR")}% vs. hora anterior</p>}
      {bloco.valor === null && <p className="text-xs text-cinza-texto">Sem dado suficiente ainda.</p>}
      {bloco.chave && (bloco.verificado
        ? <p className="mt-1 inline-flex items-center gap-1 text-xs font-semibold text-no-horario"><BadgeCheck size={14} strokeWidth={1.5} aria-hidden="true" /> verificado</p>
        : <p className="mt-1 inline-flex items-center gap-1 text-xs font-semibold text-atencao"><CircleAlert size={14} strokeWidth={1.5} aria-hidden="true" /> não verificado</p>)}
    </div>
  );
}

const CORES = ["var(--azul-rio)", "var(--amarelo-sol)", "var(--azul-noite)", "var(--vermelho-carioca)"];

export function Grafico({ bloco }: { bloco: Extract<BlocoAdmin, { tipo: "grafico" }> }) {
  const valores = bloco.series.flatMap((s) => s.pontos.map((p) => p.valor ?? 0));
  const max = Math.max(1, ...valores);
  const vazio = bloco.series.every((s) => s.pontos.every((p) => p.valor === null));
  return (
    <figure className="rounded-cartao border border-linha bg-white shadow-sm p-4">
      <figcaption className="font-semibold">{bloco.titulo}{bloco.unidade && <span className="font-normal text-cinza-texto"> ({bloco.unidade})</span>}</figcaption>
      {vazio ? <p className="mt-2 text-cinza-texto">Sem dados para desenhar este gráfico.</p> : bloco.forma === "barras" ? (
        <ul className="mt-3 grid gap-2" aria-label={bloco.alt}>
          {bloco.series[0].pontos.map((p) => (
            <li key={p.rotulo} className="grid grid-cols-[4.5rem_1fr_3rem] items-center gap-2 text-sm">
              <span className="truncate font-mono">{p.rotulo}</span>
              <span aria-hidden="true" className="h-4 rounded-full bg-azul-claro"><span className="block h-4 rounded-full bg-azul-rio" style={{ width: `${(100 * (p.valor ?? 0)) / max}%` }} /></span>
              <span className="text-right font-mono tabular-nums">{p.valor === null ? "—" : p.valor.toLocaleString("pt-BR")}</span>
            </li>
          ))}
        </ul>
      ) : (
        <div className="mt-3">
          <svg viewBox="0 0 320 120" className="h-40 w-full" role="img" aria-label={bloco.alt} preserveAspectRatio="none">
            {bloco.series.map((s, i) => {
              const n = Math.max(1, s.pontos.length - 1);
              const pts = s.pontos.map((p, j) => (p.valor === null ? null : `${(j / n) * 300 + 10},${110 - (p.valor / max) * 100}`)).filter(Boolean);
              return pts.length ? <polyline key={s.nome} points={pts.join(" ")} fill="none" stroke={CORES[i % CORES.length]} strokeWidth={3} vectorEffect="non-scaling-stroke" /> : null;
            })}
          </svg>
          <p className="flex justify-between text-xs text-cinza-texto" aria-hidden="true">{bloco.series[0]?.pontos.map((p) => <span key={p.rotulo}>{p.rotulo}</span>)}</p>
        </div>
      )}
      <ul className="mt-2 flex flex-wrap gap-3 text-xs text-cinza-texto">
        {bloco.series.map((s, i) => (
          <li key={s.nome} className="inline-flex items-center gap-1"><span aria-hidden="true" className="inline-block size-3 rounded-full" style={{ background: CORES[i % CORES.length] }} />{s.nome}</li>
        ))}
      </ul>
      <p className="sr-only">{bloco.alt}</p>
    </figure>
  );
}

export function Tabela({ bloco }: { bloco: Extract<BlocoAdmin, { tipo: "tabela" }> }) {
  if (!bloco.linhas.length) return <p className="text-cinza-texto">{bloco.titulo}: nada para mostrar.</p>;
  return (
    <div className="overflow-x-auto rounded-cartao border border-linha bg-white shadow-sm">
      <table className="w-full text-left text-sm">
        <caption className="px-4 py-3 text-left font-semibold">{bloco.titulo}</caption>
        <thead className="bg-nevoa"><tr>{bloco.colunas.map((c) => <th key={c} scope="col" className="px-4 py-2 font-semibold">{c}</th>)}</tr></thead>
        <tbody>
          {bloco.linhas.map((l, i) => (
            <tr key={i} className="border-t border-linha">
              {l.map((c, j) => <td key={j} className={`px-4 py-2 ${typeof c === "number" ? "font-mono tabular-nums" : ""}`}>{c === null ? "—" : typeof c === "number" ? c.toLocaleString("pt-BR") : c}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
