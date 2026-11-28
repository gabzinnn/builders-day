"use client";

import "leaflet/dist/leaflet.css";
import { CircleMarker, MapContainer, Marker, Polyline, TileLayer, Tooltip } from "react-leaflet";
import type { Rota } from "@/lib/api";
import { ATRIBUICAO, cor, Enquadrar, pinoOnibus, TILES } from "./mapa";

type Lugar = { nome: string; lat: number; lng: number };

// A rota inteira: você, o ponto de embarque, o trecho de ônibus, o ponto de desembarque e o destino, com os ônibus a caminho.
// O mapa nunca é a única informação: o cartão da rota diz tudo isso em texto.
export default function MapaRotas({ origem, destino, rota }: { origem: Lugar; destino: Lugar; rota: Rota }) {
  const e = rota.embarque, d = rota.desembarque;
  const foco: [number, number][] = [[origem.lat, origem.lng], [destino.lat, destino.lng], ...rota.onibus.flatMap((o): [number, number][] => (o.lat !== undefined && o.lng !== undefined ? [[o.lat, o.lng]] : []))];
  const bolinha = (centro: [number, number], raio: number, preenchimento: string, borda: string, dica: string, fixa = false) => (
    <CircleMarker center={centro} radius={raio} pathOptions={{ color: cor(borda), weight: 3, fillColor: cor(preenchimento), fillOpacity: 1 }}
      eventHandlers={{ add: (e) => e.target.getElement()?.setAttribute("tabindex", "-1") }}>
      <Tooltip permanent={fixa} direction="top" offset={[0, -8]}>{dica}</Tooltip>
    </CircleMarker>
  );
  return (
    <MapContainer center={[origem.lat, origem.lng]} zoom={14} scrollWheelZoom={false} className="h-72 w-full sm:h-96" aria-label="Mapa da rota, de onde você está até o destino">
      <TileLayer attribution={ATRIBUICAO} url={TILES} />
      <Enquadrar pontos={foco} />
      <Polyline positions={rota.trecho} pathOptions={{ color: cor("--azul-ceu"), weight: 6, opacity: 0.95, interactive: false }} />
      <Polyline positions={[[origem.lat, origem.lng], [e.lat, e.lng]]} pathOptions={{ color: cor("--azul-noite"), weight: 3, dashArray: "2 8", interactive: false }} />
      <Polyline positions={[[d.lat, d.lng], [destino.lat, destino.lng]]} pathOptions={{ color: cor("--azul-noite"), weight: 3, dashArray: "2 8", interactive: false }} />
      {bolinha([origem.lat, origem.lng], 9, "--amarelo-sol", "--azul-noite", "Você está aqui")}
      {bolinha([e.lat, e.lng], 8, "--azul-rio", "--branco", `Embarque: ${e.nome}`)}
      {bolinha([d.lat, d.lng], 8, "--azul-noite", "--branco", `Desembarque: ${d.nome}`)}
      {bolinha([destino.lat, destino.lng], 10, "--vermelho-carioca", "--branco", "Seu destino", true)}
      {rota.onibus.map((o) => o.lat !== undefined && o.lng !== undefined && (
        <Marker key={o.id_veiculo} position={[o.lat, o.lng]} icon={pinoOnibus} keyboard title={`Ônibus ${o.id_veiculo}, chega ao seu ponto em ${Math.max(1, Math.round(o.minutos_ate_embarque))} minutos`}>
          <Tooltip direction="top" offset={[0, -14]}>{`${Math.round(o.minutos_ate_embarque)} min até o seu ponto`}</Tooltip>
        </Marker>
      ))}
    </MapContainer>
  );
}
