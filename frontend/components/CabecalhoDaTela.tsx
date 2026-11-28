"use client";

import { Fragment, useEffect, useRef, useState, type ReactNode } from "react";
import { IconeEvento } from "./IconeEvento";
import { Letreiro } from "./Letreiro";

// O topo de cada tela é um letreiro de ônibus: fundo azul-noite, o texto em amarelo-sol na fonte de dados, com a trama
// de pontos de LED por cima. Com `letreiro`, ele alterna mensagens (só dado real, vindo da tela) e cada troca entra rolando,
// como a troca de destino. Embaixo, a linha do ônibus: rua tracejada com os pontos e um ônibus andando.
// O título de verdade (h1) é fixo e é o que o leitor de tela lê; o letreiro é só visual.
// Com movimento reduzido no sistema: o letreiro fica na primeira mensagem. O ônibus anda só quando a página rola.
// Só o FUNDO se estica até as bordas da janela (camada absoluta): o texto fica na coluna da página e nada sai do lugar.

export function CabecalhoDaTela({ selo, titulo, descricao, children, letreiro }: {
  selo?: ReactNode; titulo: string; descricao?: ReactNode; children?: ReactNode; letreiro?: string[]; estreito?: boolean;
}) {
  const frases = [titulo, ...(letreiro ?? []).filter(Boolean)];
  const [i, setI] = useState(0);
  useEffect(() => {
    if (frases.length < 2 || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const id = setInterval(() => setI((x) => x + 1), 4500);
    return () => clearInterval(id);
  }, [frases.length]);
  const frase = frases[i % frases.length];

  // Inclinação 3D da placa com o ponteiro (mouse ou caneta). Desligada com movimento reduzido ou toque.
  const [inclina, setInclina] = useState({ x: 0, y: 0 });
  function inclinar(e: React.PointerEvent<HTMLDivElement>) {
    if (e.pointerType === "touch" || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const r = e.currentTarget.getBoundingClientRect();
    const px = (e.clientX - r.left) / r.width - 0.5, py = (e.clientY - r.top) / r.height - 0.5;
    setInclina({ x: Math.round(-py * 14 * 10) / 10, y: Math.round(px * 10 * 10) / 10 });
  }

  // O ônibus da linha anda conforme a página rola: no topo ele está no primeiro ponto; quando o letreiro sai da tela,
  // ele chega ao fim e para. Parado, não se mexe (nada de animação sozinha). Com movimento reduzido, fica no lugar.
  const linha = useRef<HTMLDivElement>(null);
  const [anda, setAnda] = useState(0);
  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    let quadro = 0;
    const mede = () => {
      quadro = 0;
      const el = linha.current;
      if (!el) return;
      const fim = el.getBoundingClientRect().bottom + window.scrollY;   // a linha sai da tela quando a rolagem passa daqui
      setAnda(Math.min(1, Math.max(0, window.scrollY / Math.max(1, fim * 3))));   // devagar: precisa rolar 3x a altura do topo
    };
    const aoRolar = () => { if (!quadro) quadro = requestAnimationFrame(mede); };
    window.addEventListener("scroll", aoRolar, { passive: true });
    return () => { window.removeEventListener("scroll", aoRolar); cancelAnimationFrame(quadro); };
  }, []);

  return (
    <div className="relative -mt-8 mb-6 pb-24 pt-8 text-white sm:pb-32 sm:pt-12">
      <div aria-hidden="true" className="pointer-events-none absolute inset-y-0 left-1/2 w-screen -translate-x-1/2 overflow-hidden bg-azul-noite">
        {/* Curva do calçadão em camadas: uma onda larga e suave, do azul do mar até a cor da página. Esticada na
            largura toda (sem padrão repetido cortado nas bordas). */}
        <svg viewBox="0 0 1440 120" preserveAspectRatio="none" className="absolute inset-x-0 bottom-0 h-16 w-full sm:h-24">
          <path d="M0 70 C 240 30, 480 30, 720 62 S 1200 104, 1440 58 L1440 120 L0 120 Z" fill="var(--azul-rio)" />
          <path d="M0 86 C 260 52, 520 56, 760 80 S 1220 112, 1440 76 L1440 120 L0 120 Z" fill="var(--azul-ceu)" />
          <path d="M0 100 C 280 74, 560 78, 800 96 S 1240 120, 1440 94 L1440 120 L0 120 Z" fill="var(--azul-claro)" />
          <path d="M0 110 C 300 92, 600 96, 840 108 S 1260 124, 1440 106 L1440 120 L0 120 Z" fill="var(--nevoa)" />
        </svg>
      </div>
      <div className="relative">
        {selo && <p className="letreiro-acende flex items-center gap-2 text-sm font-medium text-azul-claro [&_svg]:text-amarelo-sol">{selo}</p>}
        <h1 className="sr-only">{titulo}</h1>
        {/* Placa 3D: inclina com o ponteiro (perspectiva) e cada letra vira como plaquinha de painel de horários. */}
        <div className="mt-3 [perspective:1000px]" onPointerMove={inclinar} onPointerLeave={() => setInclina({ x: 0, y: 0 })}>
          <div className="rounded-cartao shadow-[0_28px_50px_-18px_color-mix(in_srgb,black_70%,transparent)] transition-transform duration-300 ease-out [transform-style:preserve-3d]"
            style={{ transform: `rotateX(${inclina.x}deg) rotateY(${inclina.y}deg)` }}>
            <Letreiro aria-hidden tamanho="g" className="min-h-[5.5rem] rounded-cartao px-5 py-4 sm:min-h-32 sm:px-7">
              <p key={i} className="[perspective:600px]">
                {frase.split(" ").map((palavra, w, todas) => {
                  const antes = todas.slice(0, w).join(" ").length + (w ? 1 : 0);
                  return (
                    <Fragment key={w}>
                      <span className="inline-block whitespace-nowrap">
                        {[...palavra].map((c, k) => <span key={k} className="vira" style={{ animationDelay: `${(antes + k) * 38}ms` }}>{c}</span>)}
                      </span>
                      {w < todas.length - 1 && " "}
                    </Fragment>
                  );
                })}
              </p>
            </Letreiro>
          </div>
        </div>
        {descricao && <p className="letreiro-acende mt-4 max-w-xl text-lg text-azul-claro">{descricao}</p>}
        {children && <div className="letreiro-acende mt-5 flex flex-wrap items-center gap-3">{children}</div>}

        {/* Linha do ônibus: rua tracejada com os pontos de parada e o ônibus andando. Decorativa. */}
        <div ref={linha} aria-hidden="true" className="relative mt-8 h-6">
          <div className="absolute inset-x-0 top-1/2 h-px -translate-y-1/2 bg-white/20" />
          <div className="absolute inset-x-3 top-1/2 h-0.5 -translate-y-1/2" style={{ backgroundImage: "repeating-linear-gradient(90deg, var(--amarelo-sol) 0 6px, transparent 6px 18px)", opacity: 0.55 }} />
          {[0, 25, 50, 75, 100].map((x) => (
            <span key={x} className="absolute top-1/2 size-2 -translate-x-1/2 -translate-y-1/2 rounded-full bg-azul-ceu/70" style={{ left: `${x === 0 ? 0.6 : x === 100 ? 99.4 : x}%` }} />
          ))}
          <span className="absolute top-1/2 grid size-6 -translate-y-1/2 place-items-center rounded-full bg-vermelho-carioca shadow-[0_0_0_4px_color-mix(in_srgb,var(--vermelho-carioca)_25%,transparent)] transition-[left] duration-700 ease-out motion-reduce:transition-none" style={{ left: `calc(${anda} * (100% - 1.5rem))` }}>
            <IconeEvento nome="veiculo" className="size-3.5 text-white" />
          </span>
        </div>
      </div>
    </div>
  );
}

// Antes pintava uma palavra do título de amarelo. No letreiro o título inteiro já é amarelo: fica só o texto.
export function Destaque({ children }: { children: ReactNode }) {
  return <>{children}</>;
}
