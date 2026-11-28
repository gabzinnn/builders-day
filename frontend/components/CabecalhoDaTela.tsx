"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";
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
      setAnda(Math.min(1, Math.max(0, window.scrollY / Math.max(1, fim))));
    };
    const aoRolar = () => { if (!quadro) quadro = requestAnimationFrame(mede); };
    window.addEventListener("scroll", aoRolar, { passive: true });
    return () => { window.removeEventListener("scroll", aoRolar); cancelAnimationFrame(quadro); };
  }, []);

  return (
    <div className="relative -mt-8 mb-6 pb-8 pt-8 text-white sm:pt-12">
      <div aria-hidden="true" className="pointer-events-none absolute inset-y-0 left-1/2 w-screen -translate-x-1/2 bg-azul-noite" />
      <div className="relative">
        {selo && <p className="letreiro-acende flex items-center gap-2 text-sm font-medium text-azul-claro [&_svg]:text-amarelo-sol">{selo}</p>}
        <h1 className="sr-only">{titulo}</h1>
        <Letreiro aria-hidden tamanho="g" className="mt-3 min-h-[5.5rem] rounded-cartao px-5 py-4 sm:min-h-32 sm:px-7">
          <p key={i} className="letreiro-linha">{frase}</p>
        </Letreiro>
        {descricao && <p className="letreiro-acende mt-4 max-w-xl text-lg text-azul-claro">{descricao}</p>}
        {children && <div className="letreiro-acende mt-5 flex flex-wrap items-center gap-3">{children}</div>}

        {/* Linha do ônibus: rua tracejada com os pontos de parada e o ônibus andando. Decorativa. */}
        <div ref={linha} aria-hidden="true" className="relative mt-8 h-9">
          <div className="absolute inset-x-0 top-1/2 h-1.5 -translate-y-1/2 rounded-full bg-azul-rio/60" />
          <div className="absolute inset-x-3 top-1/2 h-0.5 -translate-y-1/2" style={{ backgroundImage: "repeating-linear-gradient(90deg, var(--amarelo-sol) 0 12px, transparent 12px 24px)" }} />
          {[0, 25, 50, 75, 100].map((x) => (
            <span key={x} className="absolute top-1/2 size-3.5 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-azul-ceu bg-azul-noite" style={{ left: `${x === 0 ? 0.6 : x === 100 ? 99.4 : x}%` }} />
          ))}
          <span className="absolute top-1/2 grid size-9 -translate-y-1/2 place-items-center rounded-full border-2 border-white bg-vermelho-carioca shadow-lg" style={{ left: `calc(${anda} * (100% - 2.25rem))` }}>
            <IconeEvento nome="veiculo" className="size-5 text-white" />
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
