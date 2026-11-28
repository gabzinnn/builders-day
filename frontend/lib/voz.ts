// Voz do Bora: ouvir a pessoa (reconhecimento) e falar a resposta (síntese), ambos do navegador, em pt-BR.
// O áudio nunca passa pelo nosso servidor: só o texto reconhecido é enviado.

type Reconhecimento = {
  lang: string; interimResults: boolean; maxAlternatives: number; continuous: boolean;
  onresult: ((e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onerror: ((e: { error: string }) => void) | null;
  onend: (() => void) | null;
  start(): void; stop(): void; abort(): void;
};

const construtor = (): (new () => Reconhecimento) | undefined => {
  if (typeof window === "undefined") return undefined;
  const w = window as unknown as { SpeechRecognition?: new () => Reconhecimento; webkitSpeechRecognition?: new () => Reconhecimento };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition;
};

export const temReconhecimento = () => !!construtor();
export const temSintese = () => typeof window !== "undefined" && "speechSynthesis" in window;

const MENSAGENS: Record<string, string> = {
  "not-allowed": "Sem permissão para usar o microfone. Escreva a pergunta, ou libere o microfone no navegador.",
  "service-not-allowed": "Sem permissão para usar o microfone. Escreva a pergunta, ou libere o microfone no navegador.",
  "no-speech": "Não ouvi nada. Toque em Falar e tente de novo.",
  "audio-capture": "Não achei um microfone neste aparelho.",
  "network": "Sem conexão para entender a sua voz agora. Escreva a pergunta.",
};

// Começa a ouvir. Devolve uma função para parar. `aoTexto` recebe o que foi entendido; `aoFim` roda quando acaba (com ou sem erro).
export function ouvir(aoTexto: (texto: string) => void, aoErro: (mensagem: string) => void, aoFim: () => void): () => void {
  const Classe = construtor();
  if (!Classe) { aoErro("Este navegador não entende voz. Escreva a pergunta."); aoFim(); return () => {}; }
  const r = new Classe();
  r.lang = "pt-BR"; r.interimResults = false; r.maxAlternatives = 1; r.continuous = false;
  r.onresult = (e) => { const t = e.results[0]?.[0]?.transcript?.trim(); if (t) aoTexto(t); };
  r.onerror = (e) => { if (e.error !== "aborted") aoErro(MENSAGENS[e.error] ?? "Não consegui entender. Escreva a pergunta."); };
  r.onend = aoFim;
  try { r.start(); } catch { aoErro("Não consegui ligar o microfone agora."); aoFim(); }
  return () => { try { r.abort(); } catch { /* já tinha parado */ } };
}

// Cancelar uma fala faz o navegador disparar o fim dela como se tivesse acabado; o marcador evita reagir a falas antigas.
let sessao = 0;

export function falarBora(texto: string, aoFim?: () => void) {
  if (!temSintese() || !texto) return aoFim?.();
  const minha = ++sessao;
  window.speechSynthesis.cancel();
  const fala = new SpeechSynthesisUtterance(texto);
  fala.lang = "pt-BR";
  const terminou = () => { if (minha === sessao) aoFim?.(); };
  fala.onend = terminou;
  fala.onerror = terminou;
  window.speechSynthesis.speak(fala);
}

export function pararDeFalar() {
  sessao++;
  if (temSintese()) window.speechSynthesis.cancel();
}
