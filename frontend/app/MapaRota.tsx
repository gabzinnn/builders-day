"use client";

import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { useEffect } from "react";
import { CircleMarker, MapContainer, Marker, Polyline, TileLayer, Tooltip, useMap } from "react-leaflet";
import type { Ponto } from "@/lib/api";

export type OnibusNoMapa = { id_veiculo: string; lat: number; lng: number; minutos: number };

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

export default function MapaRota({ trajeto, pontos, ponto, onibus }: {
  trajeto: [number, number][]; pontos: Ponto[]; ponto: Ponto & { lat: number; lng: number }; onibus: OnibusNoMapa[];
}) {
  const foco: [number, number][] = [[ponto.lat, ponto.lng], ...onibus.map((o): [number, number] => [o.lat, o.lng])];
  return (
    <MapContainer center={[ponto.lat, ponto.lng]} zoom={15} scrollWheelZoom={false} className="h-72 w-full sm:h-96" aria-label="Mapa com o seu ponto e os ônibus a caminho">
      <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>' url="https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png" />
      <Enquadrar pontos={foco} />
      <Polyline positions={trajeto} pathOptions={{ color: cor("--azul-ceu"), weight: 6, opacity: 0.95 }} />
      {pontos.filter((p) => p.lat !== undefined && p.lng !== undefined && p.stop_id !== ponto.stop_id).map((p, i) => (
        <CircleMarker key={`${p.stop_id}-${i}`} center={[p.lat!, p.lng!]} radius={4} pathOptions={{ color: cor("--azul-noite"), weight: 2, fillColor: cor("--branco"), fillOpacity: 1 }}
          eventHandlers={{ add: (e) => e.target.getElement()?.setAttribute("tabindex", "-1") }}>
          <Tooltip>{p.nome}</Tooltip>
        </CircleMarker>
      ))}
      <CircleMarker center={[ponto.lat, ponto.lng]} radius={11} pathOptions={{ color: cor("--branco"), weight: 3, fillColor: cor("--azul-rio"), fillOpacity: 1 }}>
        <Tooltip permanent direction="top" offset={[0, -10]}>Você está aqui: {ponto.nome}</Tooltip>
      </CircleMarker>
      {onibus.map((o) => (
        <Marker key={o.id_veiculo} position={[o.lat, o.lng]} icon={pinoOnibus} keyboard title={`Ônibus ${o.id_veiculo}, ${o.minutos < 1 ? "chegando" : `chega em ${Math.round(o.minutos)} minutos`}`}>
          <Tooltip direction="top" offset={[0, -14]}>{o.minutos < 1 ? "Chegando" : `${Math.round(o.minutos)} min`} · {o.id_veiculo}</Tooltip>
        </Marker>
      ))}
    </MapContainer>
  );
}
