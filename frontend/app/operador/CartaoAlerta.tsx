"use client";

import { Check, Pencil, X } from "lucide-react";
import { useState } from "react";
import { EtiquetaStatus } from "@/components/EtiquetaStatus";
import { horaDoRio } from "@/lib/horario";
import type { Alerta, Decisao } from "@/lib/tipos";

const base = "inline-flex min-h-10 items-center gap-2 rounded-p border px-4 py-2 text-sm font-medium focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-azul-noite";
const botao = `${base} border-linha bg-white text-azul-noite hover:bg-nevoa`;
const botaoPrimario = `${base} border-azul-rio bg-azul-rio text-white hover:bg-azul-noite`;
const botaoRejeitar = `${base} border-linha bg-white text-critico hover:bg-nevoa`;

function Barra({ valor, rotulo }: { valor: number; rotulo: string }) {
  const pct = Math.round(valor * 100);
  return (
    <div>
      <p className="text-sm font-medium">{rotulo}: <span className="font-mono">{pct}%</span></p>
      <div role="meter" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} aria-label={rotulo} className="my-2 h-2 overflow-hidden rounded bg-azul-claro">
        <i className="block h-full bg-azul-rio" style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}

export function CartaoAlerta({ alerta, operador, onDecidir }: { alerta: Alerta; operador: string; onDecidir: (d: Decisao, texto: string) => Promise<void> }) {
  const [editando, setEditando] = useState(false);
  const [texto, setTexto] = useState(alerta.triagem.texto_sugerido);
  const [decidido, setDecidido] = useState<{ d: Decisao; texto: string; hora: string } | null>(null);
  const [erro, setErro] = useState<string | null>(null);

  async function decidir(d: Decisao, t: string) {
    try {
      await onDecidir(d, t);
      setDecidido({ d, texto: t, hora: new Date().toISOString() });
      setEditando(false);
    } catch (e) {
      setErro((e as { mensagem?: string }).mensagem ?? "Não foi possível registrar a decisão.");
    }
  }

  const { triagem } = alerta;
  return (
    <li className="rounded-cartao border border-linha bg-white p-6">
      <div className="flex flex-wrap items-center gap-2">
        <span className="rounded-p bg-azul-rio px-2 py-1 font-mono text-sm font-medium text-white">{alerta.servico}</span>
        <EtiquetaStatus status={alerta.tipo} />
        <span className="text-sm text-cinza-texto">{horaDoRio(alerta.detectado_em)}{alerta.id_veiculo && <> · <span className="font-mono">{alerta.id_veiculo}</span></>}</span>
      </div>
      <p className="mt-3 font-medium">{alerta.descricao}</p>
      <p className="mt-1 text-sm text-cinza-texto">Evidência: {alerta.evidencia}</p>
      <p className="mt-1 text-xs text-cinza-texto">Detectado por {alerta.modelo_detector}. Um evento é um candidato, não um fato.</p>

      <div className="mt-4 rounded-cartao bg-nevoa p-4">
        <p className="text-sm text-cinza-texto">Triagem por <span className="font-mono">{triagem.modelo_triagem}</span> sugere: <b className="text-azul-noite">{triagem.recomendacao === "avisar" ? "avisar o público" : "não avisar"}</b></p>
        <Barra valor={triagem.confianca_triagem} rotulo="Confiança da triagem" />
        <p className="text-sm text-cinza-texto">{triagem.justificativa}</p>
        <p className="mt-3 text-sm font-medium">Texto sugerido ao público</p>
        {editando ? (
          <textarea value={texto} onChange={(e) => setTexto(e.target.value)} aria-label="Texto ao público" rows={3} className="mt-1 w-full rounded-p border border-linha bg-white p-3 text-base focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-azul-noite" />
        ) : (
          <blockquote className="mt-1 rounded-p bg-white p-3">{triagem.texto_sugerido}</blockquote>
        )}
      </div>

      {erro && <p role="alert" className="mt-3 rounded-p bg-critico-fundo p-3 text-sm text-critico">{erro}</p>}

      {decidido ? (
        <p className="mt-4 text-sm" role="status">
          <b>{decidido.d === "aceitou" ? "Aceito" : decidido.d === "rejeitou" ? "Rejeitado" : "Ajustado"}</b> por {operador} às {horaDoRio(decidido.hora)}. Registrado.
        </p>
      ) : (
        <div className="mt-4 flex flex-wrap gap-2">
          {editando ? (
            <>
              <button type="button" onClick={() => decidir("ajustou", texto)} className={botaoPrimario}>Salvar ajuste</button>
              <button type="button" onClick={() => setEditando(false)} className={botao}>Cancelar</button>
            </>
          ) : (
            <>
              <button type="button" onClick={() => decidir("aceitou", triagem.texto_sugerido)} className={botaoPrimario}><Check size={16} strokeWidth={1.5} aria-hidden="true" />Aceitar</button>
              <button type="button" onClick={() => setEditando(true)} className={botao}><Pencil size={16} strokeWidth={1.5} aria-hidden="true" />Ajustar</button>
              <button type="button" onClick={() => decidir("rejeitou", "")} className={botaoRejeitar}><X size={16} strokeWidth={1.5} aria-hidden="true" />Rejeitar</button>
            </>
          )}
        </div>
      )}
    </li>
  );
}
