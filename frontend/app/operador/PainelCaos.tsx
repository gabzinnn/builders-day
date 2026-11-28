"use client";

import { Bus, FlaskConical } from "lucide-react";
import { Girando } from "@/components/Girando";
import { useState } from "react";
import { Botao } from "@/components/Botao";
import { Mensagem } from "@/components/Mensagem";
import { SeloLinha } from "@/components/SeloLinha";
import { horaRio } from "@/lib/hora";
import type { CasoCaos } from "@/lib/tipos";

const PADRAO_LINHA = /^[A-Za-z0-9_-]+$/; // o backend recusa qualquer outra coisa

const minutosFalados = (m: number) => { const n = Math.max(1, Math.round(m)); return `${n} ${n === 1 ? "minuto" : "minutos"}`; };

// Modo caos: o operador provoca um buraco no replay e vê o detector, a triagem e o revisor reagirem ao vivo.
export function PainelCaos({ ativos, semReplay, onProvocar }: { ativos: CasoCaos[]; semReplay: boolean; onProvocar: (servico: string, motivo: string) => Promise<CasoCaos> }) {
  const [servico, setServico] = useState("483");   // é a linha que dá buraco mais rápido (~5 min)
  const [motivo, setMotivo] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [resultado, setResultado] = useState<CasoCaos | null>(null);
  const valida = PADRAO_LINHA.test(servico.trim()) && motivo.trim().length >= 3;

  async function provocar(e: React.FormEvent) {
    e.preventDefault();
    if (!valida || enviando) return;
    setEnviando(true); setErro(null); setResultado(null);
    try {
      setResultado(await onProvocar(servico.trim(), motivo.trim()));
    } catch (falha) {
      setErro((falha as { mensagem?: string }).mensagem ?? "Não foi possível provocar o caos agora. Tente de novo.");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <section aria-labelledby="titulo-caos" className="border-l-4 border-amarelo-sol py-2 pl-5">
      <h2 id="titulo-caos" className="flex items-center gap-2 text-lg font-semibold">
        <FlaskConical size={20} strokeWidth={1.5} aria-hidden="true" /> Modo caos
      </h2>
      <p className="mt-1 max-w-prose text-sm text-cinza-texto">
        Tire de circulação os ônibus que estão a caminho de um ponto da linha e diga o motivo. O motivo é interpretado e vai ao
        passageiro, com quanto a linha deve atrasar.
        Só afeta a simulação e é desfeito quando o replay recomeça. Eventos provocados ficam fora das entregas.
      </p>

      {semReplay ? (
        <Mensagem tom="atencao" role="status" compacta className="mt-4">
          O replay não está rodando neste servidor, então não dá para provocar o caos agora. O modo caos só funciona no replay.
        </Mensagem>
      ) : (
        <form onSubmit={provocar} className="mt-4 grid gap-3 sm:grid-cols-[10rem_1fr_auto] sm:items-end">
          <label className="min-w-0 text-sm font-medium">
            Linha
            <input value={servico} onChange={(e) => setServico(e.target.value)} maxLength={40} required pattern="[A-Za-z0-9_\-]+" inputMode="text" autoComplete="off"
              className="mt-1 block min-h-12 w-full rounded-p border border-linha bg-white px-3 py-2 font-mono text-lg text-azul-noite" />
          </label>
          <label className="min-w-0 text-sm font-medium">
            Motivo
            <input value={motivo} onChange={(e) => setMotivo(e.target.value)} maxLength={200} required minLength={3} autoComplete="off"
              placeholder="Ex.: pneu furado na Av. Brasil"
              className="mt-1 block min-h-12 w-full rounded-p border border-linha bg-white px-3 py-2 text-azul-noite placeholder:text-cinza-texto" />
          </label>
          <Botao type="submit" variante="principal" tamanho="m" disabled={enviando || !valida} className="justify-self-start">
            {enviando ? <Girando /> : <Bus size={18} strokeWidth={1.5} aria-hidden="true" />} Remover ônibus
          </Botao>
        </form>
      )}

      <div aria-live="polite">
        {erro && <Mensagem tom="erro" compacta className="mt-3">{erro}</Mensagem>}
        {resultado && (
          <Mensagem tom="sucesso" compacta className="mt-3">
            Removemos {resultado.veiculos_removidos.length} {resultado.veiculos_removidos.length === 1 ? "ônibus" : "ônibus"} da linha {resultado.servico} a caminho do ponto <b>{resultado.ponto}</b>.
            O buraco deve aparecer na fila em cerca de {minutosFalados(resultado.buraco_aparece_em_min)} de horário simulado.
            {resultado.aviso && <span className="mt-2 block">O passageiro vê: “{resultado.aviso}”</span>}
          </Mensagem>
        )}
      </div>

      <h3 className="mt-5 text-sm font-semibold">Casos ativos {ativos.length > 0 && <span className="font-mono">({ativos.length} de 3)</span>}</h3>
      {ativos.length === 0 ? (
        <p className="mt-1 text-sm text-cinza-texto">Nenhum caso ativo.</p>
      ) : (
        <ul className="mt-2 grid gap-2">
          {ativos.map((c, i) => (
            <li key={`${c.servico}-${c.inicio}-${i}`} className="rounded-p border border-linha bg-nevoa p-3 text-sm">
              <SeloLinha linha={c.servico} />{" "}
              ponto <b>{c.ponto}</b> · desde {horaRio(c.inicio)} (horário simulado) · pedido por {c.pedido_por} · {c.veiculos_removidos.length} {c.veiculos_removidos.length === 1 ? "ônibus removido" : "ônibus removidos"}
              {c.motivo && <> · motivo: <b>{c.motivo}</b> ({c.categoria}, cerca de {c.impacto_min} min de atraso)</>}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
