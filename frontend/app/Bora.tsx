"use client";

import { Mic, MicOff, Send, Square } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { type Modo, perguntarAoBora } from "@/lib/api";
import { apagarDadosDoBora, guardarPreferencias, historicoParaEnviar, lerPreferencias, MAX_PERGUNTA, PREFERENCIAS_PADRAO, SUGESTOES } from "@/lib/bora";
import { minutosAte } from "@/lib/rotas";
import type { PreferenciasBora, RespostaBora } from "@/lib/tipos";
import { falarBora, ouvir, pararDeFalar, temReconhecimento, temSintese } from "@/lib/voz";
import { BotaoLocalizacao } from "./BotaoLocalizacao";
import { CartaoRota } from "./CartaoRota";
import { MapaRotasCarregavel } from "./MapaRotasCarregavel";
import { BlocosBora } from "./BlocosBora";
import { MensagemBora } from "./MensagemBora";
import { PreferenciasDoBora } from "./PreferenciasBora";

type Mensagem = { id: number; papel: "cidadao" | "bora"; texto: string; resposta?: RespostaBora };
const campo = "block min-h-12 w-full rounded-p border border-linha bg-white px-3 py-2 text-base text-azul-noite";
const botao = "inline-flex min-h-12 items-center justify-center gap-2 rounded-p border px-4 py-2 font-semibold disabled:opacity-60";

// O Bora: o agente do cidadão. Conversa por texto ou por voz; cada resposta é lida em voz alta e mostra o que ele consultou.
// A conversa fica só nesta tela (o servidor não guarda); as preferências ficam só neste aparelho.
export function Bora({ modo, agora }: { modo: Modo; agora: number | undefined }) {
  const [mensagens, setMensagens] = useState<Mensagem[]>([]);
  const [texto, setTexto] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState<string>();
  const [prefs, setPrefs] = useState<PreferenciasBora>(lerPreferencias);   // só roda no navegador: esta tela nunca é renderizada no servidor
  const [posicao, setPosicao] = useState<{ lat: number; lng: number }>();
  const [avisoLocal, setAvisoLocal] = useState<string>();
  const [lerEmVoz, setLerEmVoz] = useState(true);
  const [ouvindo, setOuvindo] = useState(false);
  const [falando, setFalando] = useState(false);
  const [escolhida, setEscolhida] = useState<string>();
  const pararOuvir = useRef<() => void>(undefined);
  const sequencia = useRef(0);
  const fim = useRef<HTMLDivElement>(null);
  const campoRef = useRef<HTMLInputElement>(null);
  const voz = temReconhecimento();

  useEffect(() => () => { pararOuvir.current?.(); pararDeFalar(); }, []);          // sair da tela para o microfone e a voz
  useEffect(() => { fim.current?.scrollIntoView({ block: "nearest", behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); }, [mensagens, enviando]);

  async function enviar(pergunta: string) {
    const mensagem = pergunta.trim();
    if (mensagem.length < 2 || enviando) return;
    pararOuvir.current?.(); pararDeFalar(); setFalando(false);
    setErro(undefined); setEnviando(true); setTexto("");
    const historico = historicoParaEnviar(mensagens.map((m) => ({ papel: m.papel, texto: m.texto })));
    setMensagens((m) => [...m, { id: ++sequencia.current, papel: "cidadao", texto: mensagem }]);
    try {
      const r = await perguntarAoBora({ mensagem, historico, preferencias: prefs, posicao, modo });
      setMensagens((m) => [...m, { id: ++sequencia.current, papel: "bora", texto: r.resposta, resposta: r }]);
      setEscolhida(undefined);
      if (lerEmVoz && temSintese()) { setFalando(true); falarBora(r.resposta, () => setFalando(false)); }
      if (r.pergunta_de_volta) campoRef.current?.focus();   // o Bora perguntou algo: o campo já fica pronto para responder
    } catch (e) {
      setErro((e as { mensagem?: string }).mensagem ?? "O Bora não conseguiu responder agora. Tente de novo.");
    } finally {
      setEnviando(false);
    }
  }

  function falarAgora() {
    if (ouvindo) { pararOuvir.current?.(); return; }
    pararDeFalar(); setFalando(false); setErro(undefined); setOuvindo(true);
    pararOuvir.current = ouvir((t) => { setTexto(t); void enviar(t); }, setErro, () => setOuvindo(false));
  }

  function apagarTudo() {
    pararOuvir.current?.(); pararDeFalar(); setFalando(false);
    apagarDadosDoBora(); setPrefs(PREFERENCIAS_PADRAO);
    setMensagens([]); setPosicao(undefined); setAvisoLocal(undefined); setErro(undefined); setTexto("");
  }

  const ultima = [...mensagens].reverse().find((m) => m.papel === "bora");
  const ultimaResposta = ultima?.resposta;
  const rotas = ultimaResposta?.rotas ?? [];
  const noMapa = rotas.find((r) => r.shape_id === escolhida) ?? rotas[0];
  const anuncio = enviando ? "O Bora está pensando." : ultima ? `Bora: ${ultima.texto}` : "";

  return (
    <section aria-labelledby="titulo-bora" className="grid gap-4">
      <div>
        <h2 id="titulo-bora" className="text-2xl font-semibold">Bora, me leva</h2>
        <p className="mt-1 max-w-prose text-cinza-texto">Diga pra onde você vai, por texto ou por voz. O Bora acha as linhas, conta os minutos e confere a resposta antes de falar.</p>
      </div>

      <div className="grid gap-3 rounded-cartao border border-linha bg-white p-4">
        {posicao ? (
          <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
            <p>Usando a sua localização nesta conversa.</p>
            <button type="button" onClick={() => { setPosicao(undefined); setAvisoLocal(undefined); }} className="min-h-10 rounded-p border border-linha bg-white px-3 py-2 font-medium hover:bg-nevoa">Deixar de usar</button>
          </div>
        ) : (
          <BotaoLocalizacao onPosicao={setPosicao} aviso={avisoLocal} onAviso={setAvisoLocal} dica="Só mandamos a sua posição junto com a pergunta, e ela não fica guardada. Sem isso, diga o lugar de partida." />
        )}
        {temSintese() && (
          <label className="flex min-h-10 items-center gap-3 text-sm font-medium">
            <input type="checkbox" checked={lerEmVoz} onChange={(e) => { setLerEmVoz(e.target.checked); if (!e.target.checked) { pararDeFalar(); setFalando(false); } }} className="size-5 accent-azul-rio" />
            Ler as respostas em voz alta
          </label>
        )}
      </div>

      <PreferenciasDoBora prefs={prefs} onMudar={(p) => { setPrefs(p); guardarPreferencias(p); }} onApagar={apagarTudo} />

      {mensagens.length === 0 && (
        <div>
          <p className="text-sm font-semibold">Para começar, toque numa destas:</p>
          <ul className="mt-2 grid gap-2">
            {SUGESTOES.map((s) => (
              <li key={s}><button type="button" onClick={() => void enviar(s)} disabled={enviando} className="min-h-12 w-full rounded-cartao border border-azul-ceu bg-white px-4 py-3 text-left font-medium hover:bg-azul-claro disabled:opacity-60">“{s}”</button></li>
            ))}
          </ul>
        </div>
      )}

      {mensagens.length > 0 && (
        <ol aria-label="Conversa com o Bora" className="grid gap-4">
          {mensagens.map((m) => m.papel === "cidadao" ? (
            <li key={m.id} className="max-w-[90%] justify-self-end rounded-cartao bg-azul-claro p-3">
              <span className="sr-only">Você disse: </span>{m.texto}
            </li>
          ) : (
            <MensagemBora key={m.id} texto={m.texto} resposta={m.resposta}>
              {m === ultima && (ultimaResposta?.blocos?.length ?? 0) > 0 && <BlocosBora blocos={ultimaResposta!.blocos!} />}
              {m === ultima && rotas.length > 0 && (
                <div className="mt-3 grid gap-3">
                  {noMapa && !ultimaResposta?.blocos?.some((b) => b.tipo === "rota") && <div className="overflow-hidden rounded-cartao border border-linha bg-white"><MapaRotasCarregavel origem={noMapa.embarque} destino={noMapa.desembarque} rota={noMapa} mostrarOrigemDestino={false} /></div>}
                  <ul className="grid gap-3">
                    {rotas.map((r) => (
                      <CartaoRota key={r.shape_id} rota={r} vitorias={[]} avisos={{}} selecionada={r === noMapa} onVerNoMapa={() => setEscolhida(r.shape_id)}
                        minutosAteEmbarque={agora !== undefined ? minutosAte(r.onibus[0].chega_embarque, agora) : r.onibus[0].minutos_ate_embarque} />
                    ))}
                  </ul>
                </div>
              )}
              {m === ultima && rotas.length === 0 && (ultimaResposta?.opcoes.length ?? 0) > 0 && (
                <ul className="mt-3 grid gap-2">
                  {ultimaResposta!.opcoes.map((o) => (
                    <li key={o.servico} className="rounded-cartao border border-linha bg-white p-3 text-sm">
                      <b>{o.servico}</b>: {o.embarque} até {o.desembarque} · ônibus em {Math.round(o.minutos_ate_onibus)} min · {Math.round(o.minutos_total)} min no total
                    </li>
                  ))}
                </ul>
              )}
            </MensagemBora>
          ))}
        </ol>
      )}
      {enviando && <p className="animate-pulse text-sm text-cinza-texto motion-reduce:animate-none" aria-hidden="true">O Bora está pensando…</p>}
      {erro && <p role="alert" className="rounded-cartao bg-critico-fundo p-3 text-sm text-critico">{erro}</p>}
      <div ref={fim} />

      <form onSubmit={(e) => { e.preventDefault(); void enviar(texto); }} className="grid gap-2 rounded-cartao border border-linha bg-white p-4">
        <label className="text-sm font-medium" htmlFor="pergunta-bora">Sua pergunta</label>
        <div className="grid gap-2 sm:grid-cols-[1fr_auto_auto]">
          <input id="pergunta-bora" ref={campoRef} className={campo} value={texto} onChange={(e) => setTexto(e.target.value)} maxLength={MAX_PERGUNTA} autoComplete="off"
            placeholder="Ex.: Como chego na Central do Brasil saindo de Madureira?" />
          <button type="submit" disabled={enviando || texto.trim().length < 2} className={`${botao} border-azul-rio bg-azul-rio text-white hover:bg-azul-noite`}>
            <Send size={18} strokeWidth={1.5} aria-hidden="true" /> {enviando ? "Enviando…" : "Enviar"}
          </button>
          {voz && (
            <button type="button" onClick={falarAgora} aria-pressed={ouvindo} disabled={enviando}
              className={`${botao} ${ouvindo ? "border-critico bg-critico-fundo text-critico" : "border-linha bg-white text-azul-noite hover:bg-nevoa"}`}>
              {ouvindo ? <MicOff size={18} strokeWidth={1.5} aria-hidden="true" /> : <Mic size={18} strokeWidth={1.5} aria-hidden="true" />} {ouvindo ? "Ouvindo… toque para parar" : "Falar"}
            </button>
          )}
        </div>
        {falando && (
          <button type="button" onClick={() => { pararDeFalar(); setFalando(false); }} className="inline-flex min-h-10 items-center gap-2 justify-self-start rounded-p border border-linha bg-white px-3 py-2 text-sm font-medium hover:bg-nevoa">
            <Square size={16} strokeWidth={1.5} aria-hidden="true" /> Parar a leitura
          </button>
        )}
        <p className="text-xs text-cinza-texto">{texto.length}/{MAX_PERGUNTA} · O Bora é uma IA e pode errar: confira os minutos nos cartões. A sua pergunta é enviada ao nosso servidor e a um modelo de IA para ser respondida; a conversa não fica guardada.</p>
        {voz && <p className="text-xs text-cinza-texto">O áudio é transcrito pelo seu navegador (em alguns, por um serviço do fabricante). Nada de áudio chega ao nosso servidor.</p>}
      </form>

      <p role="status" aria-live="polite" className="sr-only">{anuncio}</p>
    </section>
  );
}
