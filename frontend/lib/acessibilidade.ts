import { useSyncExternalStore } from "react";

// Preferências de acessibilidade da pessoa. Ficam só no aparelho (localStorage) e se aplicam a todas as telas.
export type Preferencias = {
  tamanho: number;      // % do tamanho do texto (100 a 150)
  contraste: boolean;   // modo escuro de alto contraste
  tocar: boolean;       // "ouvir o que eu tocar": fala o que a pessoa toca ou foca
  velocidade: number;   // velocidade da voz (0,8 devagar, 1 normal, 1,25 rápido)
};

export const PADRAO: Preferencias = { tamanho: 100, contraste: false, tocar: false, velocidade: 1 };
export const TAMANHOS = [100, 115, 130, 150];
export const VELOCIDADES = [{ v: 0.8, nome: "Devagar" }, { v: 1, nome: "Normal" }, { v: 1.25, nome: "Rápido" }];
const CHAVE = "no-ponto:acessibilidade";

let atual: Preferencias = PADRAO;
let lido = false;
const ouvintes = new Set<() => void>();

function ler(): Preferencias {
  try {
    const guardado = JSON.parse(localStorage.getItem(CHAVE) ?? "null") as Partial<Preferencias> | null;
    if (guardado) return { ...PADRAO, ...guardado };
  } catch { /* sem localStorage (janela privada, bloqueado): usa o padrão */ }
  return PADRAO;
}

export function aplicar(p: Preferencias) {
  const html = document.documentElement;
  html.style.fontSize = `${p.tamanho}%`;
  html.classList.toggle("contraste-alto", p.contraste);
}

function snapshot(): Preferencias {
  if (!lido && typeof window !== "undefined") { atual = ler(); lido = true; }
  return atual;
}

export function mudar(parcial: Partial<Preferencias>) {
  atual = { ...snapshot(), ...parcial };
  try { localStorage.setItem(CHAVE, JSON.stringify(atual)); } catch { /* guardar é só conveniência */ }
  aplicar(atual);
  ouvintes.forEach((o) => o());
}

export function usePreferencias(): Preferencias {
  return useSyncExternalStore(
    (o) => { ouvintes.add(o); return () => { ouvintes.delete(o); }; },
    snapshot,
    () => PADRAO,   // no servidor (e na primeira pintura) vale o padrão, então não há descompasso na hidratação
  );
}
