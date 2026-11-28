import type { ButtonHTMLAttributes } from "react";

export type Variante = "principal" | "secundario" | "destaque" | "perigo" | "link";
export type Tamanho = "p" | "m" | "g";

const VARIANTES: Record<Variante, string> = {
  principal: "border-azul-rio bg-azul-rio text-white hover:border-azul-noite hover:bg-azul-noite",
  secundario: "border-linha bg-white text-azul-noite hover:bg-nevoa",
  destaque: "border-amarelo-sol bg-amarelo-sol text-azul-noite hover:brightness-95",
  perigo: "border-linha bg-white text-critico hover:bg-critico-fundo",
  link: "border-transparent px-1 text-azul-rio underline underline-offset-4 hover:text-azul-noite",
};

// p: ações de apoio (44 px, o alvo mínimo de toque). m: o padrão (48 px). g: a ação principal da tela (56 px).
const TAMANHOS: Record<Tamanho, string> = {
  p: "min-h-11 px-3 py-2 text-sm font-medium",
  m: "min-h-12 px-4 py-2 text-base font-semibold",
  g: "min-h-14 px-6 py-3 text-lg font-semibold",
};

// As classes do botão, para quando o elemento não é um <button> (um link com cara de botão, por exemplo).
export function classeBotao(variante: Variante = "secundario", tamanho: Tamanho = "p", extra = "") {
  return `inline-flex items-center justify-center gap-2 rounded-p border text-center transition-[background-color,border-color,color,transform] duration-150 active:scale-[0.98] motion-reduce:transform-none disabled:cursor-not-allowed disabled:opacity-60 disabled:active:scale-100 ${TAMANHOS[tamanho]} ${VARIANTES[variante]} ${extra}`.trim();
}

type Props = ButtonHTMLAttributes<HTMLButtonElement> & { variante?: Variante; tamanho?: Tamanho };

// O botão do produto: as mesmas cores, alturas e raio em todas as telas (guia visual: principal, secundário e rejeitar).
export function Botao({ variante = "secundario", tamanho = "p", className = "", type = "button", ...resto }: Props) {
  return <button type={type} className={classeBotao(variante, tamanho, className)} {...resto} />;
}
