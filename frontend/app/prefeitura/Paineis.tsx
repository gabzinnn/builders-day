"use client";

import { Download } from "lucide-react";
import { useEffect, useState } from "react";
import { Botao } from "@/components/Botao";
import { EtiquetaStatus, statusDoTipo } from "@/components/EtiquetaStatus";
import { Mensagem } from "@/components/Mensagem";
import { SeloLinha } from "@/components/SeloLinha";
import { admin, type Incidente, type ItemAuditoria, type Kpis, type Ocorrencia, type Recomendacao, type Saude } from "@/lib/api";
import { horaRio } from "@/lib/hora";
import type { TipoEvento } from "@/lib/tipos";
import { BlocoNumero, Grafico } from "./BlocosAdmin";
import { exportarBoletim } from "./Chat";
import { MapaMarcadoresCarregavel } from "./MapaMarcadoresCarregavel";

const falha = (e: unknown) => (e as { mensagem?: string }).mensagem ?? "Não deu para carregar agora. Tente de novo em instantes.";

// Carrega uma consulta do /admin e cuida de carregando, erro e vazio do mesmo jeito em todas as abas.
function useConsulta<T>(buscar: () => Promise<T>, chave = "") {
  const [estado, setEstado] = useState<{ chave: string; dados?: T; erro?: string }>();
  useEffect(() => {
    let vivo = true;
    buscar().then((dados) => vivo && setEstado({ chave, dados })).catch((e) => vivo && setEstado({ chave, erro: falha(e) }));
    return () => { vivo = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [chave]);
  return estado?.chave === chave ? estado : undefined;
}

function Estado({ erro, carregando }: { erro?: string; carregando: boolean }) {
  if (erro) return <Mensagem tom="erro">{erro}</Mensagem>;
  if (carregando) return <p className="animate-pulse text-cinza-texto motion-reduce:animate-none">Carregando…</p>;
  return null;
}

const num = (valor: number | null, rotulo: string, unidade = "") => ({ tipo: "numero" as const, rotulo, valor, unidade, chave: "", verificado: false, variacao_pct: null });

export function VisaoGeral() {
  const c = useConsulta<Kpis>(admin.kpis);
  if (!c?.dados) return <Estado erro={c?.erro} carregando={!c} />;
  const k = c.dados;
  return (
    <div className="grid gap-4">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <BlocoNumero bloco={num(k.precisao_2min_pct, `Previsão dentro de 2 min (${k.precisao_amostra} passagens)`, "%")} />
        <BlocoNumero bloco={num(k.ocorrencias_do_dia, "Ocorrências do dia")} />
        <BlocoNumero bloco={num(k.linhas_afetadas, "Linhas afetadas")} />
        <BlocoNumero bloco={num(k.concordancia_ia_humano_pct, `Concordância IA × humano (meta ${k.meta_concordancia_pct}%)`, "%")} />
      </div>
      <Grafico bloco={{ tipo: "grafico", titulo: "Ocorrências por hora", forma: "barras", unidade: "ocorrências", series: [{ nome: "Hoje", pontos: k.por_hora }],
        alt: "Ocorrências por hora: " + k.por_hora.map((p) => `${p.rotulo}: ${p.valor}`).join(", ") }} />
      <figure className="overflow-hidden rounded-cartao border border-linha bg-white shadow-sm">
        <figcaption className="px-4 py-3 font-semibold">Mapa de ocorrências</figcaption>
        {k.mapa.length ? <MapaMarcadoresCarregavel marcadores={k.mapa} alt={`${k.mapa.length} ocorrências no mapa; a aba Ocorrências lista todas em texto.`} />
          : <p className="px-4 pb-4 text-cinza-texto">Nenhuma ocorrência com local conhecido ainda.</p>}
      </figure>
    </div>
  );
}

const GRAV = { alta: "bg-critico-fundo text-critico", media: "bg-atencao-fundo text-atencao", baixa: "bg-nevoa text-cinza-texto" };

export function Ocorrencias({ linhaInicial = "" }: { linhaInicial?: string }) {
  const [f, setF] = useState({ linha: linhaInicial, tipo: "", gravidade: "", ultimas_horas: "" });
  const filtros = Object.fromEntries(Object.entries(f).filter(([, v]) => v)) as Record<string, string>;
  const c = useConsulta(() => admin.ocorrencias({ ...filtros, ultimas_horas: filtros.ultimas_horas ? Number(filtros.ultimas_horas) : undefined }), JSON.stringify(filtros));
  const campo = "mt-1 block min-h-11 w-full rounded-p border border-linha bg-white px-3 text-base";
  return (
    <div className="grid gap-4">
      <form className="grid gap-3 rounded-cartao border border-linha bg-white shadow-sm p-4 sm:grid-cols-4" onSubmit={(e) => e.preventDefault()} aria-label="Filtrar ocorrências">
        <label className="text-sm font-medium">Linha<input className={`${campo} font-mono`} value={f.linha} maxLength={40} onChange={(e) => setF({ ...f, linha: e.target.value.replace(/[^A-Za-z0-9_-]/g, "") })} placeholder="Todas" /></label>
        <label className="text-sm font-medium">Tipo<select className={campo} value={f.tipo} onChange={(e) => setF({ ...f, tipo: e.target.value })}>
          <option value="">Todos</option><option value="buraco">Buraco de intervalo</option><option value="atraso">Atraso</option><option value="comboio">Comboio</option><option value="desvio">Desvio</option><option value="viagem_nao_realizada">Viagem não saiu</option></select></label>
        <label className="text-sm font-medium">Gravidade mínima<select className={campo} value={f.gravidade} onChange={(e) => setF({ ...f, gravidade: e.target.value })}>
          <option value="">Qualquer</option><option value="media">Média</option><option value="alta">Alta</option></select></label>
        <label className="text-sm font-medium">Período<select className={campo} value={f.ultimas_horas} onChange={(e) => setF({ ...f, ultimas_horas: e.target.value })}>
          <option value="">O dia todo</option><option value="1">Última hora</option><option value="2">Últimas 2 horas</option></select></label>
      </form>
      {!c?.dados ? <Estado erro={c?.erro} carregando={!c} /> : c.dados.ocorrencias.length === 0
        ? <p className="rounded-cartao border border-dashed border-azul-ceu bg-white p-6 text-center text-cinza-texto">Nenhuma ocorrência com esses filtros.</p> : (
        <>
          <p className="text-sm text-cinza-texto"><b className="text-azul-noite">{c.dados.total}</b> ocorrência(s). Toque numa para ver a decisão da IA, do revisor e do humano.</p>
          <ul className="grid gap-2">{c.dados.ocorrencias.map((o) => <ItemOcorrencia key={o.id_evento} o={o} />)}</ul>
        </>
      )}
    </div>
  );
}

function ItemOcorrencia({ o }: { o: Ocorrencia }) {
  const rec = { avisar: "avisar o público", nao_avisar: "não avisar" } as Record<string, string>;
  return (
    <li>
      <details className="rounded-cartao border border-linha bg-white shadow-sm p-4">
        <summary className="flex cursor-pointer flex-wrap items-center gap-2">
          <span className="font-mono text-sm text-cinza-texto">{o.hora}</span><SeloLinha linha={o.linha} />
          <EtiquetaStatus status={statusDoTipo(o.tipo as TipoEvento)} />
          <span className={`rounded-p px-2 py-0.5 text-xs font-semibold ${GRAV[o.gravidade]}`}>gravidade {o.gravidade === "media" ? "média" : o.gravidade}</span>
          <span className="text-sm">{o.ponto}</span>
        </summary>
        <div className="mt-3 grid gap-3 text-sm sm:grid-cols-3">
          <p className="sm:col-span-3">{o.descricao}<br /><span className="text-cinza-texto">Evidência: {o.evidencia} · causa provável: {o.causa_provavel}</span></p>
          <div className="rounded-p bg-nevoa p-3"><p className="font-semibold">IA {o.ia.modelo && <span className="font-mono font-normal">({o.ia.modelo})</span>}</p>
            <p>{o.ia.recomendacao ? `Sugere ${rec[o.ia.recomendacao]}` : o.ia.situacao === "na_fila" ? "Ainda na fila" : "Sem parecer"}{o.ia.confianca !== null && ` · ${Math.round(o.ia.confianca * 100)}%`}</p>
            {o.ia.justificativa && <p className="text-cinza-texto">{o.ia.justificativa}</p>}</div>
          <div className="rounded-p bg-nevoa p-3"><p className="font-semibold">Revisor</p>
            <p>{!o.revisor ? "Não revisou" : o.revisor.concorda === null ? "Não respondeu" : o.revisor.concorda ? "Concorda" : "Discorda"}</p>
            {o.revisor?.argumento && <p className="text-cinza-texto">{o.revisor.argumento}</p>}</div>
          <div className="rounded-p bg-nevoa p-3"><p className="font-semibold">Humano</p>
            <p>{o.humano ? `${o.humano.decisao} por ${o.humano.operador} às ${horaRio(o.humano.decidido_em)}` : "Pendente"}</p>
            {o.humano?.texto_final && <p className="text-cinza-texto">“{o.humano.texto_final}”</p>}</div>
        </div>
      </details>
    </li>
  );
}

export function Incidentes() {
  const c = useConsulta(admin.incidentes);
  if (!c?.dados) return <Estado erro={c?.erro} carregando={!c} />;
  const lista: Incidente[] = c.dados.incidentes;
  if (!lista.length) return <p className="text-cinza-texto">Nenhuma ocorrência para agrupar ainda.</p>;
  return (
    <ul className="grid gap-3">
      {lista.map((i, n) => (
        <li key={n} className="rounded-cartao border border-linha bg-white shadow-sm p-4">
          <p className="font-semibold">{i.causa_provavel}</p>
          <p className="text-sm">{i.regiao} · <b>{i.ocorrencias}</b> ocorrência(s) entre {i.inicio} e {i.fim} · gravidade {i.gravidade === "media" ? "média" : i.gravidade}</p>
          <p className="mt-2 flex flex-wrap gap-1">{i.linhas.map((l) => <SeloLinha key={l} linha={l} />)}</p>
        </li>
      ))}
    </ul>
  );
}

const ROTULO_ACAO = { reforco: "Reforço", desvio: "Desvio", aviso: "Aviso" };

export function Recomendacoes() {
  const c = useConsulta(admin.recomendacoes);
  if (!c?.dados) return <Estado erro={c?.erro} carregando={!c} />;
  const lista: Recomendacao[] = c.dados.recomendacoes;
  if (!lista.length) return <p className="text-cinza-texto">Sem recomendação: nenhuma linha passou dos limites hoje.</p>;
  return (
    <ul className="grid gap-3">
      {lista.map((r, n) => (
        <li key={n} className="rounded-cartao border border-linha bg-white shadow-sm p-4">
          <p className="flex flex-wrap items-center gap-2"><span className="rounded-p bg-amarelo-sol px-2 py-0.5 text-xs font-semibold text-azul-noite">{ROTULO_ACAO[r.acao]}</span><b>{r.titulo}</b></p>
          <p className="mt-1 text-sm">{r.justificativa}</p>
          <p className="mt-1 text-xs text-cinza-texto">Fontes: ocorrências <span className="font-mono">{r.fontes.join(", ")}</span></p>
        </li>
      ))}
    </ul>
  );
}

export function Auditoria() {
  const c = useConsulta(admin.auditoria);
  if (!c?.dados) return <Estado erro={c?.erro} carregando={!c} />;
  const lista: ItemAuditoria[] = c.dados.trilha;
  if (!lista.length) return <p className="text-cinza-texto">Ainda não há decisões nem perguntas registradas.</p>;
  return (
    <div className="overflow-x-auto rounded-cartao border border-linha bg-white shadow-sm">
      <table className="w-full text-left text-sm">
        <caption className="px-4 py-3 text-left font-semibold">Trilha de decisões e respostas do chat</caption>
        <thead className="bg-nevoa"><tr><th scope="col" className="px-4 py-2">Quando</th><th scope="col" className="px-4 py-2">Tipo</th><th scope="col" className="px-4 py-2">O quê</th><th scope="col" className="px-4 py-2">Quem</th></tr></thead>
        <tbody>{lista.map((i) => (
          <tr key={`${i.tipo}-${i.id}`} className="border-t border-linha">
            <td className="px-4 py-2 font-mono">{i.quando ? horaRio(i.quando) : "—"}</td>
            <td className="px-4 py-2">{i.tipo === "chat" ? `Chat${i.verificado === false ? " (não verificado)" : ""}` : "Decisão"}</td>
            <td className="px-4 py-2">{i.resumo}</td><td className="px-4 py-2">{i.quem || "—"}</td>
          </tr>))}</tbody>
      </table>
    </div>
  );
}

export function SaudeDados() {
  const c = useConsulta<Saude>(admin.saude);
  if (!c?.dados) return <Estado erro={c?.erro} carregando={!c} />;
  const s = c.dados, q = s.aovivo.qualidade_ultimo_minuto;
  const atraso = s.aovivo.atraso_do_gps_s;
  return (
    <div className="grid gap-4">
      {s.aovivo.erro && <Mensagem tom="atencao" titulo="A API de GPS da SMTR falhou na última tentativa.">{s.aovivo.erro}</Mensagem>}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-3">
        <BlocoNumero bloco={num(atraso === null ? null : Math.round(atraso / 60), "Frescor do GPS ao vivo", "min atrás")} />
        <BlocoNumero bloco={num(s.aovivo.veiculos ?? null, "Ônibus no ao vivo")} />
        <BlocoNumero bloco={num(s.aovivo.falhas_24h, "Falhas da API em 24 h")} />
        <BlocoNumero bloco={num(q.duplicados ?? null, "Registros duplicados (último minuto)")} />
        <BlocoNumero bloco={num(q.sem_shape_id ?? null, "Registros sem shape_id")} />
        <BlocoNumero bloco={num(q.linhas_sem_shape_id ?? null, "Linhas com registro sem shape_id")} />
      </div>
      <p className="text-sm text-cinza-texto">Modo padrão da API: <b className="text-azul-noite">{s.modo_padrao === "aovivo" ? "ao vivo" : "replay"}</b> · modos ligados: {s.modos.join(", ") || "—"} · replay em {horaRio(s.replay_horario)} (horário simulado). Sem shape_id, o traçado é deduzido pela linha e pelo sentido.</p>
    </div>
  );
}

export function Boletim() {
  const c = useConsulta(admin.boletim);
  const [erro, setErro] = useState<string>();
  if (!c?.dados) return <Estado erro={c?.erro} carregando={!c} />;
  return (
    <div className="grid gap-3">
      <pre className="whitespace-pre-wrap rounded-cartao border border-linha bg-white shadow-sm p-5 font-sans text-base leading-relaxed">{c.dados.texto}</pre>
      <p className="text-sm text-cinza-texto">Os números do texto saem do registro do No Ponto no momento da consulta.</p>
      <Botao variante="principal" className="justify-self-start" onClick={() => exportarBoletim().catch(() => setErro("Não deu para exportar agora."))}><Download size={16} strokeWidth={1.5} aria-hidden="true" /> Exportar o boletim (.txt)</Botao>
      {erro && <Mensagem tom="erro" compacta>{erro}</Mensagem>}
    </div>
  );
}
