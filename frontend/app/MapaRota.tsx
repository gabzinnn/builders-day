"use client";

import "leaflet/dist/leaflet.css";
import { CircleMarker, MapContainer, Marker, Polyline, TileLayer, Tooltip } from "react-leaflet";
import type { Ponto } from "@/lib/api";
import type { Posicao } from "@/lib/geo";
import { ATRIBUICAO, cor, Enquadrar, pinoOnibus, TILES } from "./mapa";

export type OnibusNoMapa = { id_veiculo: string; lat: number; lng: number; minutos: number };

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
