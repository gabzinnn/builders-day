"use client";

import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { useEffect } from "react";
import { CircleMarker, MapContainer, Marker, Polyline, TileLayer, Tooltip, useMap } from "react-leaflet";
import type { Linha, PrevisaoOnibus } from "@/lib/tipos";

// Lê a cor do token da identidade (Leaflet não aceita var() nos atributos do SVG).
const cor = (token: string) => getComputedStyle(document.documentElement).getPropertyValue(token).trim();

const pinoOnibus = L.divIcon({
  className: "",
  html: '<div class="pino-onibus"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="5" y="3" width="14" height="15" rx="3"/><path d="M5 11h14M8 21v-3M16 21v-3"/></svg></div>',
  iconSize: [28, 28],
  iconAnchor: [14, 14],
});

function Enquadrar({ pontos }: { pontos: [number, number][] }) {
  const mapa = useMap();
  useEffect(() => {
    if (pontos.length > 1) mapa.fitBounds(L.latLngBounds(pontos), { padding: [24, 24] });
  }, [mapa, pontos]);
  return null;
}

// O mapa nunca é a única informação: o que ele mostra também aparece em texto na página.
export default function MapaRota({ linha, stopId, onibus }: { linha: Linha; stopId: string; onibus: PrevisaoOnibus[] }) {
  return (
    <MapContainer center={linha.trajeto[0]} zoom={13} scrollWheelZoom={false} className="h-72 w-full rounded-cartao border border-linha md:h-96" aria-label={`Mapa da linha ${linha.servico}`}>
      <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' url="https://tile.openstreetmap.org/{z}/{x}/{y}.png" />
      <Enquadrar pontos={linha.trajeto} />
      <Polyline positions={linha.trajeto} pathOptions={{ color: cor("--azul-ceu"), weight: 6, opacity: 1 }} />
      {linha.pontos.map((p) => (
        <CircleMarker key={p.stop_id} center={[p.lat, p.lng]} radius={p.stop_id === stopId ? 9 : 5} pathOptions={p.stop_id === stopId ? { color: cor("--azul-noite"), weight: 3, fillColor: cor("--azul-rio"), fillOpacity: 1 } : { color: cor("--azul-noite"), weight: 2, fillColor: cor("--branco"), fillOpacity: 1 }}>
          <Tooltip>{p.stop_id === stopId ? `Seu ponto: ${p.nome}` : p.nome}</Tooltip>
        </CircleMarker>
      ))}
      {onibus.map((o) => (
        <Marker key={o.id_veiculo} position={[o.lat, o.lng]} icon={pinoOnibus}>
          <Tooltip>{`Ônibus ${o.id_veiculo}`}</Tooltip>
        </Marker>
      ))}
    </MapContainer>
  );
}
