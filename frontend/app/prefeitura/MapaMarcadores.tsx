"use client";

import "leaflet/dist/leaflet.css";
import { CircleMarker, MapContainer, TileLayer, Tooltip } from "react-leaflet";
import { ATRIBUICAO, cor, Enquadrar, TILES } from "../mapa";

export type Marcador = { lat: number; lng: number; rotulo: string };

// Mapa de ocorrências. Nunca é a única informação: a tabela ao lado diz o mesmo em texto (e o `alt` resume).
export default function MapaMarcadores({ marcadores, alt }: { marcadores: Marcador[]; alt: string }) {
  const centro: [number, number] = marcadores.length ? [marcadores[0].lat, marcadores[0].lng] : [-22.91, -43.2];
  return (
    <div role="img" aria-label={alt}>
      <MapContainer center={centro} zoom={11} scrollWheelZoom={false} className="h-72 w-full sm:h-96">
        <TileLayer attribution={ATRIBUICAO} url={TILES} />
        <Enquadrar pontos={marcadores.map((m): [number, number] => [m.lat, m.lng])} />
        {marcadores.map((m, i) => (
          <CircleMarker key={i} center={[m.lat, m.lng]} radius={7} pathOptions={{ color: cor("--branco"), weight: 2, fillColor: cor("--vermelho-carioca"), fillOpacity: 0.85 }}
            eventHandlers={{ add: (e) => e.target.getElement()?.setAttribute("tabindex", "-1") }}>
            <Tooltip>{m.rotulo}</Tooltip>
          </CircleMarker>
        ))}
      </MapContainer>
    </div>
  );
}
