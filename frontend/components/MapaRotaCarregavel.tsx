"use client";

import dynamic from "next/dynamic";

// Leaflet precisa do navegador, então não renderiza no servidor.
export const MapaRotaCarregavel = dynamic(() => import("./MapaRota"), {
  ssr: false,
  loading: () => <div className="grid h-72 w-full place-items-center rounded-cartao border border-linha bg-azul-claro text-cinza-texto md:h-96">Carregando mapa…</div>,
});
