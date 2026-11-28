"use client";

import { Bus, FlaskConical } from "lucide-react";
import { useState } from "react";
import { horaRio } from "@/lib/hora";
import type { CasoCaos } from "@/lib/tipos";

const PADRAO_LINHA = /^[A-Za-z0-9_-]+$/; // o backend recusa qualquer outra coisa

const minutosFalados = (m: number) => { const n = Math.max(1, Math.round(m)); return `${n} ${n === 1 ? "minuto" : "minutos"}`; };

// Modo caos: o operador provoca um buraco no replay e vê o detector, a triagem e o revisor reagirem ao vivo.
export function PainelCaos({ ativos, semReplay, onProvocar }: { ativos: CasoCaos[]; semReplay: boolean; onProvocar: (servico: string) => Promise<CasoCaos> }) {
  const [servico, setServico] = useState("483");   // é a linha que dá buraco mais rápido (~5 min)
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [resultado, setResultado] = useState<CasoCaos | null>(null);
  const valida = PADRAO_LINHA.test(servico.trim());

  async function provocar(e: React.FormEvent) {
    e.preventDefault();
    if (!valida || enviando) return;
    setEnviando(true); setErro(null); setResultado(null);
    try {
      setResultado(await onProvocar(servico.trim()));
    } catch (falha) {
      setErro((falha as { mensagem?: string }).mensagem ?? "Não foi possível provocar o caos agora. Tente de novo.");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <section aria-labelledby="titulo-caos" className="mt-6 rounded-cartao border border-linha bg-white p-5 sm:p-6">
      <h2 id="titulo-caos" className="flex items-center gap-2 text-lg font-semibold">
        <FlaskConical size={20} strokeWidth={1.5} aria-hidden="true" /> Modo caos
      </h2>
      <p className="mt-1 max-w-prose text-sm text-cinza-texto">
        Provoque um problema no replay para ver o sistema reagir: tiramos os ônibus que estão a caminho de um ponto da linha.
        Só afeta a simulação e é desfeito quando o replay recomeça. Eventos provocados ficam fora das entregas.
      </p>

      {semReplay ? (
        <p role="status" className="mt-4 rounded-p bg-atencao-fundo p-3 text-sm text-atencao">
          O replay não está rodando neste servidor, então não dá para provocar o caos agora. O modo caos só funciona no replay.
        </p>
      ) : (
        <form onSubmit={provocar} className="mt-4 grid gap-3 sm:grid-cols-[10rem_auto] sm:items-end">
          <label className="min-w-0 text-sm font-medium">
            Linha
            <input value={servico} onChange={(e) => setServico(e.target.value)} maxLength={40} required pattern="[A-Za-z0-9_\-]+" inputMode="text" autoComplete="off"
              className="mt-1 block min-h-12 w-full rounded-p border border-linha bg-white px-3 py-2 font-mono text-lg text-azul-noite" />
          </label>
          <button type="submit" disabled={enviando || !valida}
            className="inline-flex min-h-12 items-center justify-center gap-2 justify-self-start rounded-p border border-azul-rio bg-azul-rio px-5 py-2 font-semibold text-white hover:bg-azul-noite disabled:opacity-60">
            <Bus size={18} strokeWidth={1.5} aria-hidden="true" /> {enviando ? "Removendo…" : "Remover ônibus"}
          </button>
        </form>
      )}

      <div aria-live="polite">
        {erro && <p role="alert" className="mt-3 rounded-p bg-critico-fundo p-3 text-sm text-critico">{erro}</p>}
        {resultado && (
          <p className="mt-3 rounded-p bg-no-horario-fundo p-3 text-sm text-no-horario">
            Removemos {resultado.veiculos_removidos.length} {resultado.veiculos_removidos.length === 1 ? "ônibus" : "ônibus"} da linha {resultado.servico} a caminho do ponto <b>{resultado.ponto}</b>.
            O buraco deve aparecer na fila em cerca de {minutosFalados(resultado.buraco_aparece_em_min)} de horário simulado.
          </p>
        )}
      </div>

      <h3 className="mt-5 text-sm font-semibold">Casos ativos {ativos.length > 0 && <span className="font-mono">({ativos.length} de 3)</span>}</h3>
      {ativos.length === 0 ? (
        <p className="mt-1 text-sm text-cinza-texto">Nenhum caso ativo.</p>
      ) : (
        <ul className="mt-2 grid gap-2">
          {ativos.map((c, i) => (
            <li key={`${c.servico}-${c.inicio}-${i}`} className="rounded-p border border-linha bg-nevoa p-3 text-sm">
              <span className="rounded-p bg-azul-rio px-2 py-1 font-mono text-xs font-medium text-white">{c.servico}</span>{" "}
              ponto <b>{c.ponto}</b> · desde {horaRio(c.inicio)} (horário simulado) · pedido por {c.pedido_por} · {c.veiculos_removidos.length} {c.veiculos_removidos.length === 1 ? "ônibus removido" : "ônibus removidos"}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
