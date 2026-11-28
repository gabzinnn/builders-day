"use client";

import "leaflet/dist/leaflet.css";
import { CircleMarker, MapContainer, Marker, Polyline, TileLayer, Tooltip } from "react-leaflet";
import type { Rota } from "@/lib/api";
import { ATRIBUICAO, cor, Enquadrar, pinoOnibus, TILES } from "./mapa";

type Lugar = { nome: string; lat: number; lng: number };

// A rota inteira: você, o ponto de embarque, o trecho de ônibus, o ponto de desembarque e o destino, com os ônibus a caminho.
// O mapa nunca é a única informação: o cartão da rota diz tudo isso em texto.
export default function MapaRotas({ origem, destino, rota, mostrarOrigemDestino = true }: { origem: Lugar; destino: Lugar; rota: Rota; mostrarOrigemDestino?: boolean }) {
  const e = rota.embarque, d = rota.desembarque;
  const [a, b] = rota.pernas;
  const onibus = rota.pernas.flatMap((p) => p.onibus);
  const foco: [number, number][] = [...(mostrarOrigemDestino ? [[origem.lat, origem.lng] as [number, number], [destino.lat, destino.lng] as [number, number]] : [[e.lat, e.lng] as [number, number], [d.lat, d.lng] as [number, number]]), ...onibus.flatMap((o): [number, number][] => (o.lat !== undefined && o.lng !== undefined ? [[o.lat, o.lng]] : []))];
  const bolinha = (centro: [number, number], raio: number, preenchimento: string, borda: string, dica: string, fixa = false) => (
    <CircleMarker center={centro} radius={raio} pathOptions={{ color: cor(borda), weight: 3, fillColor: cor(preenchimento), fillOpacity: 1 }}
      eventHandlers={{ add: (e) => e.target.getElement()?.setAttribute("tabindex", "-1") }}>
      <Tooltip permanent={fixa} direction="top" offset={[0, -8]}>{dica}</Tooltip>
    </CircleMarker>
  );
  // Trecho a pé: pelas ruas (linha cheia) quando o backend mandou o caminho do roteador; senão linha reta tracejada,
  // que é só aproximada (não é o caminho real). Ver D-016.
  const aPe = (nome: string, de: [number, number], ate: [number, number]) => {
    const c = rota.caminhos_a_pe?.[nome];
    const real = c && !c.aproximado && c.coords.length >= 2;
    return <Polyline key={nome} positions={real ? c.coords : [de, ate]}
      pathOptions={{ color: cor("--azul-noite"), weight: real ? 4 : 3, opacity: real ? 0.85 : 1, ...(real ? {} : { dashArray: "2 8" }), interactive: false }} />;
  };
  return (
    <MapContainer center={[origem.lat, origem.lng]} zoom={14} scrollWheelZoom={false} className="h-72 w-full sm:h-96" aria-label="Mapa da rota, de onde você está até o destino">
      <TileLayer attribution={ATRIBUICAO} url={TILES} />
      <Enquadrar pontos={foco} />
      {rota.pernas.map((p, i) => <Polyline key={p.shape_id} positions={p.trecho} pathOptions={{ color: cor(i === 0 ? "--azul-ceu" : "--azul-rio"), weight: 6, opacity: 0.95, interactive: false }} />)}
      {b && a.desembarque.stop_id !== b.embarque.stop_id && aPe("troca_1", [a.desembarque.lat, a.desembarque.lng], [b.embarque.lat, b.embarque.lng])}
      {mostrarOrigemDestino && aPe("ate_embarque", [origem.lat, origem.lng], [e.lat, e.lng])}
      {mostrarOrigemDestino && aPe("ate_destino", [d.lat, d.lng], [destino.lat, destino.lng])}
      {mostrarOrigemDestino && bolinha([origem.lat, origem.lng], 9, "--amarelo-sol", "--azul-noite", "Você está aqui")}
      {bolinha([e.lat, e.lng], 8, "--azul-rio", "--branco", `Embarque: ${e.nome}`)}
      {b && bolinha([a.desembarque.lat, a.desembarque.lng], 8, "--amarelo-sol", "--azul-noite", `Troca: desça em ${a.desembarque.nome}`)}
      {b && a.desembarque.stop_id !== b.embarque.stop_id && bolinha([b.embarque.lat, b.embarque.lng], 8, "--azul-rio", "--branco", `Troca: pegue a ${b.servico} em ${b.embarque.nome}`)}
      {bolinha([d.lat, d.lng], 8, "--azul-noite", "--branco", `Desembarque: ${d.nome}`)}
      {mostrarOrigemDestino && bolinha([destino.lat, destino.lng], 10, "--vermelho-carioca", "--branco", "Seu destino", true)}
      {rota.pernas.flatMap((p) => p.onibus.map((o) => ({ ...o, servico: p.servico }))).map((o) => o.lat !== undefined && o.lng !== undefined && (
        <Marker key={o.id_veiculo} position={[o.lat, o.lng]} icon={pinoOnibus} keyboard title={`Ônibus ${o.servico} ${o.id_veiculo}, chega ao ponto de embarque em ${Math.max(1, Math.round(o.minutos_ate_embarque))} minutos`}>
          <Tooltip direction="top" offset={[0, -14]}>{`${o.servico}: ${Math.round(o.minutos_ate_embarque)} min até o ponto`}</Tooltip>
        </Marker>
      ))}
    </MapContainer>
  );
}
