"use client";

import { Fragment, useEffect, useRef, useState, type ReactNode } from "react";
import { Letreiro } from "./Letreiro";

// O topo de cada tela é um letreiro de ônibus: fundo azul-noite, o texto em amarelo-sol na fonte de dados, com a trama
// de pontos de LED por cima. Com `letreiro`, ele alterna mensagens (só dado real, vindo da tela) e cada troca entra rolando,
// como a troca de destino.
// O título de verdade (h1) é fixo e é o que o leitor de tela lê; o letreiro é só visual.
// Com movimento reduzido no sistema: o letreiro fica na primeira mensagem.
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

  // Inclinação 3D da placa com o ponteiro (mouse ou caneta). Escreve o ângulo direto no estilo, num quadro de animação,
  // sem re-renderizar o topo. Desligada com movimento reduzido ou toque.
  const placa = useRef<HTMLDivElement>(null);
  const quadro = useRef(0);
  function inclinar(e: React.PointerEvent<HTMLDivElement>) {
    if (e.pointerType === "touch" || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const r = e.currentTarget.getBoundingClientRect();
    const px = (e.clientX - r.left) / r.width - 0.5, py = (e.clientY - r.top) / r.height - 0.5;
    cancelAnimationFrame(quadro.current);
    quadro.current = requestAnimationFrame(() => { if (placa.current) placa.current.style.transform = `rotateX(${(-py * 14).toFixed(1)}deg) rotateY(${(px * 10).toFixed(1)}deg)`; });
  }
  function soltar() { cancelAnimationFrame(quadro.current); if (placa.current) placa.current.style.transform = ""; }


  return (
    <div className="relative -mt-8 mb-4 pb-16 pt-6 text-white sm:pb-20 sm:pt-8">
      <div aria-hidden="true" className="pointer-events-none absolute inset-y-0 left-1/2 w-screen -translate-x-1/2 overflow-hidden bg-azul-noite">
        {/* Curva do calçadão em camadas: uma onda larga e suave, do azul do mar até a cor da página. Esticada na
            largura toda (sem padrão repetido cortado nas bordas). */}
        <svg viewBox="0 0 1440 120" preserveAspectRatio="none" className="absolute inset-x-0 bottom-0 h-12 w-full sm:h-16">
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
        <div className="mt-3 [perspective:1000px]" onPointerMove={inclinar} onPointerLeave={soltar}>
          <div className="rounded-cartao shadow-[0_28px_50px_-18px_color-mix(in_srgb,black_70%,transparent)] transition-transform duration-300 ease-out [transform-style:preserve-3d]"
            ref={placa}>
            <Letreiro aria-hidden tamanho="g" className="min-h-[4.25rem] rounded-cartao px-5 py-3 sm:min-h-24 sm:px-7">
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
        {descricao && <p className="letreiro-acende mt-3 max-w-xl text-base text-azul-claro sm:text-lg">{descricao}</p>}
        {children && <div className="letreiro-acende mt-4 flex flex-wrap items-center gap-3">{children}</div>}

      </div>
    </div>
  );
}

// Antes pintava uma palavra do título de amarelo. No letreiro o título inteiro já é amarelo: fica só o texto.
export function Destaque({ children }: { children: ReactNode }) {
  return <>{children}</>;
}
