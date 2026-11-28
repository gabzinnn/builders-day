"use client";

import { Mic, MicOff, Send, Square } from "lucide-react";
import { Girando } from "@/components/Girando";
import { useEffect, useRef, useState } from "react";
import { Botao } from "@/components/Botao";
import { AvatarBora, OnibusBora } from "@/components/OnibusBora";
import { Mensagem } from "@/components/Mensagem";
import { SeloLinha } from "@/components/SeloLinha";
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
  const [lerEmVoz, setLerEmVoz] = useState(false);   // áudio só quando a pessoa pede: o "Ouvir" de cada resposta ou esta opção ligada
  const [ouvindo, setOuvindo] = useState(false);
  const [falando, setFalando] = useState(false);
  const [escolhida, setEscolhida] = useState<string>();
  const pararOuvir = useRef<() => void>(undefined);
  const sequencia = useRef(0);
  const rolagem = useRef<HTMLDivElement>(null);
  const campoRef = useRef<HTMLInputElement>(null);
  const voz = temReconhecimento();

  useEffect(() => () => { pararOuvir.current?.(); pararDeFalar(); }, []);          // sair da tela para o microfone e a voz
  // A janela da conversa rola sozinha até a última fala (só ela, não a página inteira).
  useEffect(() => {
    const el = rolagem.current;
    if (el) el.scrollTo({ top: el.scrollHeight, behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  }, [mensagens, enviando, erro]);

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

  const balaoBora = "min-w-0 flex-1 rounded-cartao rounded-tl-none bg-white p-4 shadow-sm";
  const falaBora = "flex max-w-[96%] items-start gap-2 justify-self-start";   // o onibuszinho ao lado de cada fala do Bora

  return (
    <section aria-labelledby="titulo-bora" className="grid gap-3">
      <div className="flex items-center gap-3">
        <span aria-hidden="true" className="grid size-14 shrink-0 place-items-center rounded-full bg-amarelo-sol shadow-sm ring-4 ring-white"><OnibusBora className="h-7 w-10" /></span>
        <div>
          <h2 id="titulo-bora" className="text-2xl font-semibold">Bora, me leva</h2>
          <p className="text-sm text-cinza-texto">Converse como num chat. O Bora pergunta o que faltar, acha as linhas e confere os minutos.</p>
        </div>
      </div>

      <div className="grid gap-2 sm:grid-cols-2">
        <div className="border-l-4 border-amarelo-sol py-1 pl-5">
          {posicao ? (
            <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
              <p>Usando a sua localização nesta conversa.</p>
              <Botao onClick={() => { setPosicao(undefined); setAvisoLocal(undefined); }}>Deixar de usar</Botao>
            </div>
          ) : (
            <BotaoLocalizacao onPosicao={setPosicao} aviso={avisoLocal} onAviso={setAvisoLocal} dica="Vai junto com a pergunta e não fica guardada. Sem isso, diga de onde sai." />
          )}
        </div>
        <PreferenciasDoBora prefs={prefs} onMudar={(p) => { setPrefs(p); guardarPreferencias(p); }} onApagar={apagarTudo} />
      </div>

      {/* A conversa: uma janela que rola, com a caixa de mensagem fixa embaixo. */}
      <div className="isolate flex h-[min(72vh,44rem)] min-h-[26rem] flex-col overflow-hidden rounded-cartao bg-nevoa shadow-sm ring-1 ring-linha">
        <div ref={rolagem} className="flex-1 overflow-y-auto p-3 sm:p-4">
          <ol aria-label="Conversa com o Bora" className="grid gap-4">
            <li className={falaBora}>
              <AvatarBora />
              <div className={balaoBora}>
              <p className="mb-1 text-xs font-semibold text-cinza-texto" aria-hidden="true">Bora</p>
              <p>Oi! Pra onde você quer ir? Me diz também de onde sai, ou toque em <b>Usar minha localização</b>. Eu pergunto o que faltar.</p>
              {mensagens.length === 0 && (
                <ul className="mt-3 flex flex-wrap gap-2" aria-label="Sugestões para começar">
                  {SUGESTOES.map((s) => (
                    <li key={s}><button type="button" onClick={() => void enviar(s)} disabled={enviando} className="min-h-10 rounded-full border border-azul-rio/40 bg-white px-3 py-1.5 text-left text-sm font-medium text-azul-rio transition-colors hover:bg-azul-claro disabled:opacity-60">{s}</button></li>
                  ))}
                </ul>
              )}
              </div>
            </li>
            {mensagens.map((m) => m.papel === "cidadao" ? (
              <li key={m.id} className="max-w-[85%] justify-self-end rounded-cartao rounded-tr-none bg-azul-rio px-4 py-3 text-white shadow-sm">
                <span className="sr-only">Você disse: </span>{m.texto}
              </li>
            ) : (
              <MensagemBora key={m.id} texto={m.texto} resposta={m.resposta}>
                {m === ultima && (ultimaResposta?.blocos?.length ?? 0) > 0 && <BlocosBora blocos={ultimaResposta!.blocos!} />}
                {m === ultima && rotas.length > 0 && (
                  <div className="mt-3 grid gap-3">
                    {noMapa && !ultimaResposta?.blocos?.some((b) => b.tipo === "rota") && <div className="overflow-hidden rounded-cartao bg-white shadow-sm"><MapaRotasCarregavel origem={noMapa.embarque} destino={noMapa.desembarque} rota={noMapa} mostrarOrigemDestino={false} /></div>}
                    <ul className="grid gap-3 rounded-cartao bg-white px-2 shadow-sm">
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
                      <li key={o.servico} className="border-l-2 border-amarelo-sol py-1 pl-3 text-sm">
                        <SeloLinha linha={o.servico} /> {o.embarque} até {o.desembarque} · ônibus em {Math.round(o.minutos_ate_onibus)} min · {Math.round(o.minutos_total)} min no total
                      </li>
                    ))}
                  </ul>
                )}
              </MensagemBora>
            ))}
            {enviando && (
              <li className={falaBora}>
                <AvatarBora />
                <span className="flex items-center gap-2 rounded-cartao rounded-tl-none bg-white px-4 py-3 text-sm text-cinza-texto shadow-sm"><Girando className="text-azul-rio" /> consultando os ônibus</span>
              </li>
            )}
          </ol>
          {erro && <Mensagem tom="erro" compacta className="mt-4">{erro}</Mensagem>}
        </div>

        <form onSubmit={(e) => { e.preventDefault(); void enviar(texto); }} className="border-t border-linha bg-white p-2 sm:p-3">
          <label className="sr-only" htmlFor="pergunta-bora">Sua mensagem para o Bora</label>
          <div className="flex items-center gap-2">
            <input id="pergunta-bora" ref={campoRef} className={`${campo} flex-1 rounded-full px-4`} value={texto} onChange={(e) => setTexto(e.target.value)} maxLength={MAX_PERGUNTA} autoComplete="off"
              placeholder={ouvindo ? "Pode falar…" : "Escreva sua mensagem…"} />
            {voz && (
              <button type="button" onClick={falarAgora} aria-pressed={ouvindo} disabled={enviando} aria-label={ouvindo ? "Parar de ouvir" : "Falar em vez de escrever"}
                className={`grid size-12 shrink-0 place-items-center rounded-full border transition-colors disabled:opacity-50 ${ouvindo ? "border-critico bg-critico-fundo text-critico" : "border-linha bg-white text-azul-noite hover:bg-nevoa"}`}>
                {ouvindo ? <MicOff size={20} strokeWidth={1.5} aria-hidden="true" /> : <Mic size={20} strokeWidth={1.5} aria-hidden="true" />}
              </button>
            )}
            <button type="submit" disabled={enviando || texto.trim().length < 2} aria-label="Enviar"
              className="grid size-12 shrink-0 place-items-center rounded-full bg-azul-rio text-white transition-colors hover:bg-azul-noite disabled:opacity-50">
              <Send size={20} strokeWidth={1.5} aria-hidden="true" />
            </button>
          </div>
          <div className="mt-2 flex flex-wrap items-center justify-between gap-2 px-1">
            {temSintese() ? (
              <label className="flex items-center gap-2 text-xs font-medium">
                <input type="checkbox" checked={lerEmVoz} onChange={(e) => { setLerEmVoz(e.target.checked); if (!e.target.checked) { pararDeFalar(); setFalando(false); } }} className="size-4 accent-azul-rio" />
                Ler as respostas em voz alta
              </label>
            ) : <span />}
            {falando ? (
              <button type="button" onClick={() => { pararDeFalar(); setFalando(false); }} className="flex items-center gap-1 text-xs font-medium text-azul-rio">
                <Square size={14} strokeWidth={1.5} aria-hidden="true" /> Parar a leitura
              </button>
            ) : <span className="text-xs text-cinza-texto">{texto.length}/{MAX_PERGUNTA}</span>}
          </div>
        </form>
      </div>

      <p className="text-xs text-cinza-texto">O Bora é uma IA e pode errar: confira os minutos nos cartões. A mensagem vai ao nosso servidor e a um modelo de IA; a conversa não fica guardada.{voz && " O áudio é transcrito pelo seu navegador; nada de áudio chega ao nosso servidor."}</p>
      <p role="status" aria-live="polite" className="sr-only">{anuncio}</p>
    </section>
  );
}
