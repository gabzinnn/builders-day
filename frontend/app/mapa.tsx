"use client";

import L from "leaflet";
import { useEffect } from "react";
import { useMap } from "react-leaflet";

// Peças comuns dos mapas (rota de uma linha e rotas de A para B): fundo, cor dos tokens, pino do ônibus e enquadramento.
// Fundo do mapa: CARTO Voyager exige chave (sem ela os tiles vêm escritos "API KEY REQUIRED").
// A chave é de navegador e fica na variável NEXT_PUBLIC_CARTO_KEY da Vercel, fora do Git. Sem chave (local), usa o OpenStreetMap.
const CARTO_KEY = process.env.NEXT_PUBLIC_CARTO_KEY;
export const TILES = CARTO_KEY
  ? `https://basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png?key=${CARTO_KEY}`
  : "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
export const ATRIBUICAO = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' + (CARTO_KEY ? ' &copy; <a href="https://carto.com/attributions">CARTO</a>' : "");

// Lê a cor do token da identidade (o SVG do Leaflet não aceita var() nos atributos).
export const cor = (token: string) => getComputedStyle(document.documentElement).getPropertyValue(token).trim();

export const pinoOnibus = L.divIcon({
  className: "",
  html: '<div style="display:grid;place-items:center;width:32px;height:32px;border-radius:9999px;background:var(--vermelho-carioca);border:3px solid var(--branco);box-shadow:0 1px 4px rgb(11 53 88 / .4);color:var(--branco)"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="15" rx="3"/><path d="M5 11h14M8 21v-3M16 21v-3"/></svg></div>',
  iconSize: [32, 32],
  iconAnchor: [16, 16],
});

// Enquadra o ponto do passageiro e os ônibus que vêm aí, sem afastar o zoom para o trajeto inteiro.
export function Enquadrar({ pontos }: { pontos: [number, number][] }) {
  const mapa = useMap();
  useEffect(() => {
    if (pontos.length > 1) mapa.fitBounds(L.latLngBounds(pontos), { padding: [48, 48], maxZoom: 16 });
    else if (pontos.length === 1) mapa.setView(pontos[0], 16);
  }, [mapa, pontos]);
  return null;
}
