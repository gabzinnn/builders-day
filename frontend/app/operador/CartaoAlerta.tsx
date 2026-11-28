"use client";

import { Check, FlaskConical, Pencil, TriangleAlert, X } from "lucide-react";
import { useState } from "react";
import { EtiquetaStatus, statusDoTipo } from "@/components/EtiquetaStatus";
import { horaRio } from "@/lib/hora";
import type { Alerta, Decisao } from "@/lib/tipos";
import { Investigacao } from "./Investigacao";

const base = "inline-flex min-h-10 items-center gap-2 rounded-p border px-4 py-2 text-sm font-medium disabled:opacity-50";
const botao = `${base} border-linha bg-white text-azul-noite hover:bg-nevoa`;
const botaoPrimario = `${base} border-azul-rio bg-azul-rio text-white hover:bg-azul-noite`;
const botaoRejeitar = `${base} border-linha bg-white text-critico hover:bg-nevoa`;
const LIMITE_TEXTO = 280; // o backend recusa mais que isso

const NIVEL = { nenhum: "sem aviso ao público", alerta_generico: "alerta genérico", aviso_ativo: "aviso ativo a quem é afetado" };
const ACAO = { segurar_veiculo: "segurar um veículo", verificar_veiculo: "verificar um veículo", nenhuma: "nenhuma ação na operação" };
const TEXTO_DECISAO = { aceitou: "Aceito", rejeitou: "Rejeitado", ajustou: "Ajustado" };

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

export function CartaoAlerta({ alerta, onDecidir }: { alerta: Alerta; onDecidir: (d: Decisao, texto: string) => Promise<void> }) {
  const { triagem, decisao } = alerta;
  const [editando, setEditando] = useState(false);
  const [texto, setTexto] = useState(triagem?.texto_sugerido ?? "");
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<string | null>(null);

  async function decidir(d: Decisao, t: string) {
    setEnviando(true); setErro(null);
    try {
      await onDecidir(d, t);
      setEditando(false);
    } catch (e) {
      setErro((e as { mensagem?: string }).mensagem ?? "Não foi possível registrar a decisão.");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <li className={`rounded-cartao border bg-white p-5 sm:p-6 ${alerta.precisa_olho_humano && !decisao ? "border-atencao" : "border-linha"}`}>
      <div className="flex flex-wrap items-center gap-2">
        <span className="rounded-p bg-azul-rio px-2 py-1 font-mono text-sm font-medium text-white">{alerta.servico}</span>
        <EtiquetaStatus status={statusDoTipo(alerta.tipo)} />
        {alerta.caos && (
          <span className="inline-flex items-center gap-1 rounded-p bg-azul-claro px-2 py-1 text-sm font-semibold text-azul-noite">
            <FlaskConical size={16} strokeWidth={1.5} aria-hidden="true" /> Provocado pelo modo caos
          </span>
        )}
        <span className="text-sm text-cinza-texto">{horaRio(alerta.detectado_em)}{alerta.id_veiculo && <> · <span className="font-mono">{alerta.id_veiculo}</span></>}</span>
        {alerta.precisa_olho_humano && !decisao && (
          <span className="ml-auto inline-flex items-center gap-1 rounded-p bg-atencao-fundo px-2 py-1 text-sm font-semibold text-atencao">
            <TriangleAlert size={16} strokeWidth={1.5} aria-hidden="true" /> Precisa do seu olhar
          </span>
        )}
      </div>
      <p className="mt-3 font-medium">{alerta.descricao}</p>
      <p className="mt-1 text-sm text-cinza-texto">Evidência: {alerta.evidencia}</p>
      <p className="mt-1 text-xs text-cinza-texto">Detectado por <span className="font-mono">{alerta.modelo_detector}</span>, confiança {Math.round(alerta.confianca * 100)}%. Um evento é um candidato, não um fato.</p>

      <div className="mt-4 rounded-cartao bg-nevoa p-4">
        {triagem ? (
          <>
            <p className="text-sm text-cinza-texto">Triagem por <span className="font-mono">{triagem.modelo_triagem}</span> sugere: <b className="text-azul-noite">{triagem.recomendacao === "avisar" ? "avisar o público" : "não avisar"}</b></p>
            <Barra valor={triagem.confianca_triagem} rotulo="Confiança da triagem" />
            <p className="text-sm text-cinza-texto">{triagem.justificativa}</p>
            <p className="mt-1 text-sm text-cinza-texto">Comunicação: {NIVEL[triagem.nivel_comunicacao]}. Operação: {ACAO[triagem.acao_operacional]}.</p>
            <p className="mt-3 text-sm font-medium">Texto sugerido ao público</p>
            {editando ? (
              <>
                <textarea value={texto} onChange={(e) => setTexto(e.target.value)} maxLength={LIMITE_TEXTO} aria-label="Texto ao público" rows={3}
                  className="mt-1 w-full rounded-p border border-linha bg-white p-3 text-base" />
                <p className="text-right text-xs text-cinza-texto">{texto.length}/{LIMITE_TEXTO}</p>
              </>
            ) : (
              <blockquote className="mt-1 rounded-p bg-white p-3">{triagem.texto_sugerido}</blockquote>
            )}
          </>
        ) : (
          <>
            <p className="text-sm font-medium">A triagem ainda não deu um parecer ({alerta.situacao_triagem === "indisponivel" ? "a IA não respondeu" : "texto reprovado"}).</p>
            <p className="mt-1 text-sm text-cinza-texto">Você pode rejeitar, ou escrever o texto ao público você mesmo.</p>
            {editando && (
              <>
                <textarea value={texto} onChange={(e) => setTexto(e.target.value)} maxLength={LIMITE_TEXTO} aria-label="Texto ao público" rows={3}
                  className="mt-2 w-full rounded-p border border-linha bg-white p-3 text-base" />
                <p className="text-right text-xs text-cinza-texto">{texto.length}/{LIMITE_TEXTO}</p>
              </>
            )}
          </>
        )}
      </div>

      <Investigacao alerta={alerta} />

      {erro && <p role="alert" className="mt-3 rounded-p bg-critico-fundo p-3 text-sm text-critico">{erro}</p>}

      {decisao ? (
        <div className="mt-4 rounded-cartao bg-no-horario-fundo p-4 text-sm" role="status">
          <p><b>{TEXTO_DECISAO[decisao.decisao_humana]}</b> por {decisao.operador} às {horaRio(decisao.decidido_em)}. Registrado.</p>
          {decisao.decisao_humana !== "rejeitou" && decisao.texto_final && <p className="mt-1">Texto no ar: “{decisao.texto_final}”</p>}
        </div>
      ) : (
        <div className="mt-4 flex flex-wrap gap-2">
          {editando ? (
            <>
              <button type="button" disabled={enviando || !texto.trim()} onClick={() => decidir("ajustou", texto.trim())} className={botaoPrimario}>Salvar ajuste</button>
              <button type="button" disabled={enviando} onClick={() => setEditando(false)} className={botao}>Cancelar</button>
            </>
          ) : (
            <>
              {triagem && <button type="button" disabled={enviando} onClick={() => decidir("aceitou", triagem.texto_sugerido)} className={botaoPrimario}><Check size={16} strokeWidth={1.5} aria-hidden="true" />Aceitar</button>}
              <button type="button" disabled={enviando} onClick={() => setEditando(true)} className={botao}><Pencil size={16} strokeWidth={1.5} aria-hidden="true" />{triagem ? "Ajustar" : "Escrever o texto"}</button>
              <button type="button" disabled={enviando} onClick={() => decidir("rejeitou", "")} className={botaoRejeitar}><X size={16} strokeWidth={1.5} aria-hidden="true" />Rejeitar</button>
            </>
          )}
        </div>
      )}
    </li>
  );
}
