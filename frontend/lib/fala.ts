// Leitura em voz alta do site (speechSynthesis do navegador, pt-BR, sem biblioteca).
// Lê a página na ordem em que ela aparece, um pedaço por vez (vozes cortam textos longos), e marca na tela o que está sendo lido.

export const temVoz = () => typeof window !== "undefined" && "speechSynthesis" in window;

// O que merece ser lido. O pedaço mais externo de cada grupo vale (um cartão de rota é lido de uma vez só).
const SELETOR = "h1,h2,h3,h4,h5,h6,p,li,legend,summary,blockquote,figcaption,[role=status],[role=alert],button,a[href],input,select,textarea,[aria-label][role=img],.leaflet-container";
const NAO_LER = "[data-nao-ler],[aria-hidden=true],.leaflet-control-container,script,style,svg,datalist,option,.sr-only[role=status]";

const limpa = (t: string | null | undefined) => (t ?? "").replace(/\s+/g, " ").trim();

function textoSemRuido(el: HTMLElement): string {
  const copia = el.cloneNode(true) as HTMLElement;
  // Ícone com nome (como a seta "depois" entre duas linhas) vira texto; os decorativos saem.
  copia.querySelectorAll("svg[aria-label]").forEach((n) => n.replaceWith(` ${n.getAttribute("aria-label")} `));
  copia.querySelectorAll(`${NAO_LER},select,input,textarea`).forEach((n) => n.remove());
  const textos: string[] = [];   // junta os trechos com espaço: "horário simulado" + "13:44" não pode virar "simulado13:44"
  const percorre = document.createTreeWalker(copia, NodeFilter.SHOW_TEXT);
  for (let n = percorre.nextNode(); n; n = percorre.nextNode()) textos.push(n.textContent ?? "");
  return limpa(textos.join(" ")).replace(/\s+([,.;:!?)])/g, "$1").replace(/\(\s+/g, "(");
}

// Diz o que é o elemento, como um leitor de tela diria: "Botão: Atualizar", "Campo Linha: 371", "Link: Passageiro".
export function falaDe(el: HTMLElement): string {
  const nome = limpa(el.getAttribute("aria-label") ?? el.getAttribute("title"));
  if (el instanceof HTMLInputElement || el instanceof HTMLSelectElement || el instanceof HTMLTextAreaElement) {
    const rotulo = limpa(el.labels?.[0] ? textoSemRuido(el.labels[0]) : nome || (el as HTMLInputElement).placeholder) || "Campo";
    if (el instanceof HTMLSelectElement) return `Lista ${rotulo}: ${limpa(el.selectedOptions[0]?.textContent) || "nada escolhido"}`;
    if (el instanceof HTMLInputElement && (el.type === "radio" || el.type === "checkbox")) return `${rotulo}: ${el.checked ? "marcado" : "não marcado"}`;
    return `Campo ${rotulo}: ${el.value || "vazio"}`;
  }
  if (el.matches(".leaflet-container")) return nome || "Mapa";
  const texto = nome || textoSemRuido(el);
  if (!texto) return "";
  if (el.matches("button,[role=button],[role=radio]")) {
    const estado = el.getAttribute("aria-checked") === "true" || el.getAttribute("aria-pressed") === "true" ? ", selecionado" : "";
    return `Botão: ${texto}${estado}`;
  }
  if (el.matches("a[href]")) return `Link: ${texto}`;
  if (el.matches("h1,h2,h3,h4,h5,h6")) return `Título: ${texto}`;
  return texto;
}

function visivel(el: HTMLElement): boolean {
  if (el.closest(NAO_LER)) return false;
  const e = getComputedStyle(el);
  return e.display !== "none" && e.visibility !== "hidden" && el.getClientRects().length > 0;
}

// Os pedaços da página, em ordem de leitura: só o elemento mais externo de cada grupo.
export function pedacos(raiz: ParentNode): HTMLElement[] {
  const todos = [...raiz.querySelectorAll<HTMLElement>(SELETOR)].filter(visivel);
  return todos.filter((el) => !todos.some((outro) => outro !== el && outro.contains(el) && !outro.matches(".leaflet-container")))
    .filter((el) => !el.closest(".leaflet-container") || el.matches(".leaflet-container"));
}

// Cancelar uma fala faz o navegador disparar o fim dela como se tivesse acabado: sem este marcador a leitura seguiria
// sozinha para o próximo pedaço. Cada leitura nova (ou parar) troca o número, e as falas antigas deixam de valer.
// O elemento falável mais perto do que a pessoa tocou ou focou (nunca o próprio painel de acessibilidade).
export function elementoFalavel(alvo: EventTarget | null): HTMLElement | null {
  const el = (alvo as HTMLElement | null)?.closest?.(SELETOR) as HTMLElement | null;
  return el && !el.closest(NAO_LER) ? el : null;
}

// Vozes do navegador cortam falas muito longas (o Chrome para em ~15 s): divide em frases e junta até ~220 caracteres.
export function quebra(texto: string, max = 220): string[] {
  const partes: string[] = [];
  let atual = "";
  for (const frase of texto.split(/(?<=[.!?:])\s+/)) {
    if (atual && (atual + " " + frase).length > max) { partes.push(atual); atual = frase; } else atual = atual ? `${atual} ${frase}` : frase;
  }
  if (atual) partes.push(atual);
  return partes;
}

let sessao = 0;
let lendo: HTMLElement | undefined;
const marcar = (el?: HTMLElement) => { lendo?.removeAttribute("data-lendo"); lendo = el; el?.setAttribute("data-lendo", ""); };

export function parar() {
  sessao++;
  if (!temVoz()) return;
  window.speechSynthesis.cancel();
  marcar(undefined);
}
export const pausar = () => temVoz() && window.speechSynthesis.pause();
export const continuar = () => temVoz() && window.speechSynthesis.resume();

function dizer(texto: string, velocidade: number, minha: number, aoFim?: () => void) {
  const fala = new SpeechSynthesisUtterance(texto);
  fala.lang = "pt-BR";
  fala.rate = velocidade;
  const terminou = () => { if (minha === sessao) aoFim?.(); };
  fala.onend = terminou;
  fala.onerror = terminou;
  window.speechSynthesis.speak(fala);
}

// Fala uma frase solta (avisos do próprio leitor, ou o que a pessoa tocou), cortando o que estava falando.
export function falar(texto: string, velocidade: number, destaque?: HTMLElement) {
  if (!temVoz() || !texto) return;
  const minha = ++sessao;
  window.speechSynthesis.cancel();
  marcar(destaque);
  dizer(texto, velocidade, minha, () => marcar(undefined));
}

// Lê a página inteira, um pedaço por vez, rolando a tela até o que está sendo lido.
export function lerPagina(raiz: HTMLElement, velocidade: number, aoTerminar: () => void) {
  if (!temVoz()) return aoTerminar();
  const minha = ++sessao;
  window.speechSynthesis.cancel();
  const fila = pedacos(raiz).flatMap((el) => quebra(falaDe(el)).map((texto) => ({ el, texto })));
  const movimento = window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth";
  let i = 0;
  const proximo = () => {
    if (i >= fila.length) { marcar(undefined); return aoTerminar(); }
    const { el, texto } = fila[i++];
    marcar(el);
    el.scrollIntoView({ block: "center", behavior: movimento });
    dizer(texto, velocidade, minha, proximo);
  };
  proximo();
}
