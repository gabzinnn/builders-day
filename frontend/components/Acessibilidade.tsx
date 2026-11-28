"use client";

import { Contrast, Hand, Pause, Play, RotateCcw, Square, Volume2, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { aplicar, mudar, PADRAO, TAMANHOS, usePreferencias, VELOCIDADES } from "@/lib/acessibilidade";
import { continuar, elementoFalavel, falaDe, falar, lerPagina, parar, pausar, temVoz } from "@/lib/fala";

const base = "inline-flex min-h-11 items-center justify-center gap-2 rounded-p border px-3 py-2 text-sm font-medium disabled:opacity-50";
const botao = `${base} border-linha bg-white text-azul-noite hover:bg-nevoa`;
const primario = `${base} border-azul-rio bg-azul-rio text-white hover:bg-azul-noite`;   // não misturar com `botao`: as cores brigam
const ligado = `${base} border-azul-rio bg-azul-claro font-semibold text-azul-noite`;

// Botão de acessibilidade fixo na tela (como nos sites acessíveis): lê a página em voz alta, lê o que a pessoa toca,
// aumenta o texto e liga o alto contraste. Tudo fica guardado só no aparelho. data-nao-ler: o leitor não lê o próprio painel.
export function Acessibilidade() {
  const prefs = usePreferencias();
  const [aberto, setAberto] = useState(false);
  const [lendo, setLendo] = useState(false);
  const [pausado, setPausado] = useState(false);
  const voz = temVoz();
  const ultimoToque = useRef<{ el: HTMLElement; quando: number }>(undefined);

  useEffect(() => { aplicar(prefs); }, [prefs]);                       // aplica o que a pessoa já tinha escolhido
  useEffect(() => () => parar(), []);                                  // sair da página para a leitura

  // "Ouvir o que eu tocar": fala o botão, o link ou o texto que a pessoa toca ou foca (e deixa a ação acontecer normalmente).
  useEffect(() => {
    if (!prefs.tocar) return;
    const falaDoAlvo = (e: Event) => {
      const el = elementoFalavel(e.target);
      if (!el) return;
      const agora = Date.now();
      if (ultimoToque.current?.el === el && agora - ultimoToque.current.quando < 600) return; // foco + clique no mesmo elemento: fala uma vez
      ultimoToque.current = { el, quando: agora };
      falar(falaDe(el), prefs.velocidade, el);
    };
    document.addEventListener("click", falaDoAlvo, true);
    document.addEventListener("focusin", falaDoAlvo);
    return () => { document.removeEventListener("click", falaDoAlvo, true); document.removeEventListener("focusin", falaDoAlvo); };
  }, [prefs.tocar, prefs.velocidade]);

  useEffect(() => {
    if (!aberto && !lendo) return;
    const esc = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      if (lendo) { parar(); setLendo(false); setPausado(false); } else setAberto(false);
    };
    document.addEventListener("keydown", esc);
    return () => document.removeEventListener("keydown", esc);
  }, [aberto, lendo]);

  function alternarLeitura() {
    if (lendo) { parar(); setLendo(false); setPausado(false); return; }
    setLendo(true); setPausado(false);
    lerPagina(document.querySelector("main") ?? document.body, prefs.velocidade, () => { setLendo(false); setPausado(false); });
  }

  function alternarPausa() {
    if (pausado) continuar(); else pausar();
    setPausado(!pausado);
  }

  function alternarTocar() {
    const novo = !prefs.tocar;
    mudar({ tocar: novo });
    falar(novo ? "Ouvir o que eu tocar ligado. Toque em qualquer botão, link ou texto para ouvir." : "Ouvir o que eu tocar desligado.", prefs.velocidade);
  }

  const i = TAMANHOS.indexOf(prefs.tamanho);

  return (
    <div data-nao-ler className="fixed bottom-4 right-4 z-[2000] flex flex-col items-end gap-3">
      {aberto && (
        <div role="dialog" aria-label="Acessibilidade" className="max-h-[75vh] w-[min(22rem,calc(100vw-2rem))] overflow-y-auto rounded-cartao bg-white shadow-sm p-4 text-azul-noite shadow-xl">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-lg font-semibold">Acessibilidade</h2>
            <button type="button" onClick={() => setAberto(false)} aria-label="Fechar acessibilidade" className="grid size-11 place-items-center rounded-p hover:bg-nevoa"><X size={20} strokeWidth={1.5} aria-hidden="true" /></button>
          </div>

          <div className="mt-3 grid gap-2">
            <div className="flex gap-2">
              <button type="button" onClick={alternarLeitura} disabled={!voz} className={`${primario} flex-1`}>
                {lendo ? <Square size={16} strokeWidth={1.5} aria-hidden="true" /> : <Volume2 size={16} strokeWidth={1.5} aria-hidden="true" />}
                {lendo ? "Parar de ouvir" : "Ouvir a página"}
              </button>
              {lendo && (
                <button type="button" onClick={alternarPausa} className={botao}>
                  {pausado ? <Play size={16} strokeWidth={1.5} aria-hidden="true" /> : <Pause size={16} strokeWidth={1.5} aria-hidden="true" />}
                  {pausado ? "Continuar" : "Pausar"}
                </button>
              )}
            </div>
            {!voz && <p className="text-sm text-critico">Este navegador não consegue ler em voz alta.</p>}

            <button type="button" role="switch" aria-checked={prefs.tocar} onClick={alternarTocar} disabled={!voz} className={`${prefs.tocar ? ligado : botao} justify-between`}>
              <span>Ouvir o que eu tocar</span><span aria-hidden="true">{prefs.tocar ? "Ligado" : "Desligado"}</span>
            </button>

            <fieldset>
              <legend className="mt-1 text-sm font-medium">Velocidade da voz</legend>
              <div role="radiogroup" aria-label="Velocidade da voz" className="mt-1 grid grid-cols-3 gap-2">
                {VELOCIDADES.map((v) => (
                  <button key={v.v} type="button" role="radio" aria-checked={prefs.velocidade === v.v} onClick={() => mudar({ velocidade: v.v })} className={prefs.velocidade === v.v ? ligado : botao}>{v.nome}</button>
                ))}
              </div>
            </fieldset>

            <fieldset>
              <legend className="mt-1 text-sm font-medium">Tamanho do texto: {prefs.tamanho}%</legend>
              <div className="mt-1 grid grid-cols-2 gap-2">
                <button type="button" onClick={() => mudar({ tamanho: TAMANHOS[Math.max(0, i - 1)] })} disabled={i <= 0} aria-label="Diminuir o texto" className={botao}><span aria-hidden="true" className="text-xs">A</span>−</button>
                <button type="button" onClick={() => mudar({ tamanho: TAMANHOS[Math.min(TAMANHOS.length - 1, i + 1)] })} disabled={i >= TAMANHOS.length - 1} aria-label="Aumentar o texto" className={botao}><span aria-hidden="true" className="text-lg">A</span>+</button>
              </div>
            </fieldset>

            <button type="button" role="switch" aria-checked={prefs.contraste} onClick={() => mudar({ contraste: !prefs.contraste })} className={`${prefs.contraste ? ligado : botao} justify-between`}>
              <span className="inline-flex items-center gap-2"><Contrast size={16} strokeWidth={1.5} aria-hidden="true" />Alto contraste</span><span aria-hidden="true">{prefs.contraste ? "Ligado" : "Desligado"}</span>
            </button>

            <button type="button" onClick={() => { parar(); setLendo(false); setPausado(false); mudar(PADRAO); }} className={botao}>
              <RotateCcw size={16} strokeWidth={1.5} aria-hidden="true" /> Voltar ao padrão
            </button>
          </div>
          <p className="mt-3 text-xs text-cinza-texto">Quem usa leitor de tela (NVDA, VoiceOver, TalkBack) já tem o próprio leitor. Suas escolhas ficam só neste aparelho.</p>
        </div>
      )}
      <button type="button" onClick={() => setAberto(!aberto)} aria-expanded={aberto} aria-label="Acessibilidade"
        className={`grid size-14 place-items-center rounded-full border-2 border-white bg-azul-rio text-white shadow-lg hover:bg-azul-noite ${lendo ? "ring-4 ring-amarelo-sol" : ""}`}>
        <span aria-hidden="true" className="flex items-end -space-x-1.5">
          <Hand size={22} strokeWidth={1.75} className="-scale-x-100 -rotate-12" />
          <Hand size={22} strokeWidth={1.75} className="rotate-12" />
        </span>
      </button>
    </div>
  );
}
