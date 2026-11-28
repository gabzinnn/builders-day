import type { Ponto } from "./api";

export type Posicao = { lat: number; lng: number };

// Distância em metros entre dois pontos da Terra (fórmula de haversine).
export function distanciaMetros(a: Posicao, b: Posicao): number {
  const rad = (g: number) => (g * Math.PI) / 180;
  const h = Math.sin(rad(b.lat - a.lat) / 2) ** 2 + Math.cos(rad(a.lat)) * Math.cos(rad(b.lat)) * Math.sin(rad(b.lng - a.lng) / 2) ** 2;
  return 2 * 6_371_000 * Math.asin(Math.sqrt(h));
}

// O ponto da lista mais perto da pessoa. Ignora ponto sem coordenadas.
export function pontoMaisPerto(pontos: Ponto[], voce: Posicao): { ponto: Ponto; metros: number } | undefined {
  let melhor: { ponto: Ponto; metros: number } | undefined;
  for (const p of pontos) {
    if (p.lat === undefined || p.lng === undefined) continue;
    const metros = distanciaMetros(voce, { lat: p.lat, lng: p.lng });
    if (!melhor || metros < melhor.metros) melhor = { ponto: p, metros };
  }
  return melhor;
}

export const textoDistancia = (m: number) => (m < 1000 ? `${Math.round(m / 10) * 10} m` : `${(m / 1000).toFixed(1).replace(".", ",")} km`);

// Minutos a pé em linha reta a 1,2 m/s (o mesmo do backend). É estimativa: a rua de verdade costuma ser mais longa.
export const minutosAPe = (m: number) => Math.max(1, Math.round(m / 1.2 / 60));
