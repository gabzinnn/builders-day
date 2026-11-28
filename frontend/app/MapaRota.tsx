"use client";

import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { useEffect } from "react";
import { CircleMarker, MapContainer, Marker, Polyline, TileLayer, Tooltip, useMap } from "react-leaflet";
import type { Ponto } from "@/lib/api";
import type { Posicao } from "@/lib/geo";

export type OnibusNoMapa = { id_veiculo: string; lat: number; lng: number; minutos: number };

// Fundo do mapa: CARTO Voyager exige chave (sem ela os tiles vêm escritos "API KEY REQUIRED").
// A chave é de navegador e fica na variável NEXT_PUBLIC_CARTO_KEY da Vercel, fora do Git. Sem chave (local), usa o OpenStreetMap.
const CARTO_KEY = process.env.NEXT_PUBLIC_CARTO_KEY;
const TILES = CARTO_KEY
  ? `https://basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png?key=${CARTO_KEY}`
  : "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const ATRIBUICAO = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' + (CARTO_KEY ? ' &copy; <a href="https://carto.com/attributions">CARTO</a>' : "");

// Lê a cor do token da identidade (o SVG do Leaflet não aceita var() nos atributos).
const cor = (token: string) => getComputedStyle(document.documentElement).getPropertyValue(token).trim();

const pinoOnibus = L.divIcon({
  className: "",
  html: '<div style="display:grid;place-items:center;width:32px;height:32px;border-radius:9999px;background:var(--vermelho-carioca);border:3px solid var(--branco);box-shadow:0 1px 4px rgb(11 53 88 / .4);color:var(--branco)"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="15" rx="3"/><path d="M5 11h14M8 21v-3M16 21v-3"/></svg></div>',
  iconSize: [32, 32],
  iconAnchor: [16, 16],
});

// Enquadra o ponto do passageiro e os ônibus que vêm aí, sem afastar o zoom para o trajeto inteiro.
function Enquadrar({ pontos }: { pontos: [number, number][] }) {
  const mapa = useMap();
  useEffect(() => {
    if (pontos.length > 1) mapa.fitBounds(L.latLngBounds(pontos), { padding: [48, 48], maxZoom: 16 });
    else if (pontos.length === 1) mapa.setView(pontos[0], 16);
  }, [mapa, pontos]);
  return null;
}

export default function MapaRota({ trajeto, pontos, ponto, onibus, voce }: {
  trajeto: [number, number][]; pontos: Ponto[]; ponto: Ponto & { lat: number; lng: number }; onibus: OnibusNoMapa[]; voce?: Posicao;
}) {
  const foco: [number, number][] = [[ponto.lat, ponto.lng], ...onibus.map((o): [number, number] => [o.lat, o.lng]), ...(voce ? [[voce.lat, voce.lng] as [number, number]] : [])];
  return (
    <MapContainer center={[ponto.lat, ponto.lng]} zoom={15} scrollWheelZoom={false} className="h-72 w-full sm:h-96" aria-label="Mapa com o seu ponto e os ônibus a caminho">
      <TileLayer attribution={ATRIBUICAO} url={TILES} />
      <Enquadrar pontos={foco} />
      <Polyline positions={trajeto} pathOptions={{ color: cor("--azul-ceu"), weight: 6, opacity: 0.95 }} />
      {pontos.filter((p) => p.lat !== undefined && p.lng !== undefined && p.stop_id !== ponto.stop_id).map((p, i) => (
        <CircleMarker key={`${p.stop_id}-${i}`} center={[p.lat!, p.lng!]} radius={4} pathOptions={{ color: cor("--azul-noite"), weight: 2, fillColor: cor("--branco"), fillOpacity: 1 }}
          eventHandlers={{ add: (e) => e.target.getElement()?.setAttribute("tabindex", "-1") }}>
          <Tooltip>{p.nome}</Tooltip>
        </CircleMarker>
      ))}
      <CircleMarker center={[ponto.lat, ponto.lng]} radius={11} pathOptions={{ color: cor("--branco"), weight: 3, fillColor: cor("--azul-rio"), fillOpacity: 1 }}>
        <Tooltip permanent direction="top" offset={[0, -10]}>Seu ponto: {ponto.nome}</Tooltip>
      </CircleMarker>
      {voce && (
        <>
          <Polyline positions={[[voce.lat, voce.lng], [ponto.lat, ponto.lng]]} pathOptions={{ color: cor("--azul-noite"), weight: 3, dashArray: "2 8", opacity: 0.9 }} />
          <CircleMarker center={[voce.lat, voce.lng]} radius={9} pathOptions={{ color: cor("--azul-noite"), weight: 3, fillColor: cor("--amarelo-sol"), fillOpacity: 1 }}>
            <Tooltip direction="top" offset={[0, -8]}>Você</Tooltip>
          </CircleMarker>
        </>
      )}
      {onibus.map((o) => (
        <Marker key={o.id_veiculo} position={[o.lat, o.lng]} icon={pinoOnibus} keyboard title={`Ônibus ${o.id_veiculo}, ${o.minutos < 1 ? "chegando" : `chega em ${Math.round(o.minutos)} minutos`}`}>
          <Tooltip direction="top" offset={[0, -14]}>{o.minutos < 1 ? "Chegando" : `${Math.round(o.minutos)} min`} · {o.id_veiculo}</Tooltip>
        </Marker>
      ))}
    </MapContainer>
  );
}
