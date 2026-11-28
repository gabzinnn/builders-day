"use client";

import { BadgeCheck, CircleAlert, MessageSquareText, PlayCircle, Send, Square } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Botao } from "@/components/Botao";
import { BotaoOuvir } from "@/components/BotaoOuvir";
import { Mensagem } from "@/components/Mensagem";
import { admin, type RespostaChat } from "@/lib/api";
import { horaRio } from "@/lib/hora";
import { BlocosAdmin } from "./BlocosAdmin";

// As 6 perguntas da vitrine (as mesmas do backend, que responde a elas direto, sem passar pela IA).
const PRONTAS = [
  "Quais linhas mais atrasaram hoje e em qual trecho?",
  "Compare hoje com os 3 últimos sábados.",
  "Onde a previsão errou mais e por quê?",
  "Quais ocorrências foram detectadas nas últimas 2 horas e o que a IA decidiu?",
  "Gere o boletim do dia para a imprensa.",
  "Que linhas deveriam ganhar reforço amanhã?",
];

export async function exportarBoletim() {
  const b = await admin.boletim();
  const url = URL.createObjectURL(new Blob([b.texto], { type: "text/plain;charset=utf-8" }));
  const a = document.createElement("a");
  a.href = url; a.download = "boletim-no-ponto.txt"; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// "Pergunte aos dados": conclusão no topo, depois gráfico ou mapa, tabela e "Como cheguei nisso".
export function Chat() {
  const [respostas, setRespostas] = useState<RespostaChat[]>([]);
  const [texto, setTexto] = useState("");
  const [enviando, setEnviando] = useState<string>();
  const [erro, setErro] = useState<string>();
  const [demo, setDemo] = useState(false);
  const pararDemo = useRef(false);
  const fim = useRef<HTMLDivElement>(null);

  useEffect(() => { fim.current?.scrollIntoView({ block: "nearest" }); }, [respostas, enviando]);

  async function perguntar(p: string) {
    setErro(undefined); setEnviando(p);
    try { const r = await admin.perguntar(p); setRespostas((rs) => [...rs, r]); return true; }
    catch (e) { setErro((e as { mensagem?: string }).mensagem ?? "Não deu para responder agora. Tente de novo."); return false; }
    finally { setEnviando(undefined); }
  }

  async function rodarDemo() {
    setDemo(true); pararDemo.current = false; setRespostas([]);
    for (const p of PRONTAS) {
      if (pararDemo.current || !(await perguntar(p))) break;
      await new Promise((ok) => setTimeout(ok, 1200));   // dá tempo de ler entre uma e outra
    }
    setDemo(false);
  }

  return (
    <section aria-labelledby="titulo-chat" className="grid gap-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 id="titulo-chat" className="flex items-center gap-2 text-xl font-semibold"><MessageSquareText size={22} strokeWidth={1.5} aria-hidden="true" className="text-azul-rio" /> Pergunte aos dados</h2>
        {demo
          ? <Botao onClick={() => { pararDemo.current = true; }}><Square size={16} strokeWidth={1.5} aria-hidden="true" /> Parar a demo</Botao>
          : <Botao variante="destaque" onClick={rodarDemo} disabled={!!enviando}><PlayCircle size={18} strokeWidth={1.5} aria-hidden="true" /> Ver demo guiada</Botao>}
      </div>
      <p className="max-w-prose text-sm text-cinza-texto">As respostas saem dos dados do registro, nunca de um número escrito pela IA. Cada número é recalculado e ganha o selo <b className="text-no-horario">verificado</b>.</p>

      <ul className="grid gap-2 sm:grid-cols-2">
        {PRONTAS.map((p) => (
          <li key={p}><button type="button" disabled={!!enviando} onClick={() => perguntar(p)}
            className="min-h-12 w-full rounded-cartao bg-white px-4 py-3 text-left text-sm font-medium shadow-sm transition-colors hover:bg-azul-claro disabled:opacity-60">“{p}”</button></li>
        ))}
      </ul>

      <ol className="grid gap-6" aria-live="polite">
        {respostas.map((r) => (
          <li key={r.id} className="grid gap-4 border-t-4 border-azul-rio pt-5">
            <p className="justify-self-end rounded-cartao bg-azul-claro px-3 py-2 text-sm"><span className="sr-only">Você perguntou: </span>{r.pergunta}</p>
            <div className="flex flex-wrap items-start justify-between gap-3">
              <p className="max-w-prose text-lg font-semibold">{r.conclusao}</p>
              <BotaoOuvir texto={r.conclusao} />
            </div>
            <p className="flex flex-wrap items-center gap-2 text-xs text-cinza-texto">
              <span className="rounded-full bg-white px-2 py-0.5 font-semibold text-azul-noite">{r.modo === "replay" ? "Replay · horário simulado" : "Ao vivo"} {horaRio(r.horario_dos_dados)}</span>
              {r.verificado
                ? <span className="inline-flex items-center gap-1 font-semibold text-no-horario"><BadgeCheck size={14} strokeWidth={1.5} aria-hidden="true" /> números verificados</span>
                : <span className="inline-flex items-center gap-1 font-semibold text-atencao"><CircleAlert size={14} strokeWidth={1.5} aria-hidden="true" /> algum número não bateu na verificação</span>}
            </p>
            <BlocosAdmin blocos={r.blocos} onExportar={() => exportarBoletim().catch(() => setErro("Não deu para exportar o boletim agora."))} />
            {r.consultas.length > 0 && (
              <details className="border-l-2 border-azul-rio/30 py-1 pl-4 text-sm">
                <summary className="cursor-pointer font-semibold">Como cheguei nisso ({r.consultas.length} {r.consultas.length === 1 ? "consulta" : "consultas"})</summary>
                <ol className="mt-2 grid gap-2">
                  {r.consultas.map((c, i) => (
                    <li key={i}><span className="font-mono">{c.ferramenta}</span> <span className="text-cinza-texto">{JSON.stringify(c.parametros)}</span><br />{c.resumo}</li>
                  ))}
                </ol>
                <p className="mt-2 text-xs text-cinza-texto">{r.roteamento === "agente" ? `Quem respondeu: a IA${r.modelo_ia ? ` (${r.modelo_ia})` : ""}, pesquisando nos dados com as consultas acima (só leitura); os números foram conferidos no registro` : "Quem escolheu a análise: " + (r.roteamento === "modelo" ? "a IA (só escolhe; não vê dados nem escreve números)" : r.roteamento === "pronta" ? "pergunta pronta" : "busca por palavras")}. Resposta gravada para auditoria.</p>
              </details>
            )}
            {r.sugestoes.length > 0 && (
              <div className="flex flex-wrap gap-2">
                <span className="text-sm text-cinza-texto">Pergunte também:</span>
                {r.sugestoes.map((s) => <Botao key={s} variante="link" disabled={!!enviando} onClick={() => perguntar(s)} className="min-h-0 text-sm">{s}</Botao>)}
              </div>
            )}
          </li>
        ))}
      </ol>
      {enviando && <p className="animate-pulse text-cinza-texto motion-reduce:animate-none">Consultando os dados: “{enviando}”…</p>}
      {erro && <Mensagem tom="erro">{erro}</Mensagem>}
      <div ref={fim} />

      <form onSubmit={(e) => { e.preventDefault(); if (texto.trim().length >= 3) { void perguntar(texto.trim()); setTexto(""); } }} className="grid gap-2 sm:grid-cols-[1fr_auto]">
        <label className="sr-only" htmlFor="pergunta-prefeitura">Sua pergunta</label>
        <input id="pergunta-prefeitura" value={texto} onChange={(e) => setTexto(e.target.value)} maxLength={500} placeholder="Ex.: quais linhas tiveram mais buraco de intervalo?"
          className="min-h-12 rounded-p border border-linha bg-white px-3 text-base" />
        <Botao type="submit" variante="principal" tamanho="m" disabled={!!enviando || texto.trim().length < 3}><Send size={18} strokeWidth={1.5} aria-hidden="true" /> Perguntar</Botao>
      </form>
    </section>
  );
}
