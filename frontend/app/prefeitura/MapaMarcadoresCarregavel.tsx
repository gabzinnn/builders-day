"use client";

import dynamic from "next/dynamic";
import { Carregando } from "@/components/Girando";

// Leaflet precisa do navegador, então não renderiza no servidor.
export const MapaMarcadoresCarregavel = dynamic(() => import("./MapaMarcadores"), {
  ssr: false,
  loading: () => <div className="grid h-72 place-items-center bg-azul-claro text-cinza-texto sm:h-96"><Carregando>Carregando o mapa</Carregando></div>,
});
