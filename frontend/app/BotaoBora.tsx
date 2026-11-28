"use client";

import { OnibusBora } from "@/components/OnibusBora";

// Atalho para o Bora: um onibuszinho fixo no canto de baixo à esquerda (o botão de acessibilidade fica à direita).
// Ao passar o cursor (ou focar pelo teclado), o ônibus "anda": balança, as rodas giram, sai um vento atrás,
// e abre o balão "Fale com a nossa IA". No celular não há cursor: o selo "IA" fica sempre à vista.
// Com movimento reduzido no sistema, nada se mexe; o balão aparece direto.
export function BotaoBora({ onAbrir }: { onAbrir: () => void }) {
  return (
    <button type="button" onClick={onAbrir} aria-label="Fale com a nossa IA: abrir o Bora, o assistente de rotas"
      className="bora-fab group fixed bottom-4 left-4 z-[1900] flex items-center gap-3 rounded-full focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-azul-noite">
      <span className="relative grid size-16 place-items-center rounded-full bg-amarelo-sol shadow-lg ring-4 ring-white transition-transform duration-300 group-hover:scale-105 group-focus-visible:scale-105 motion-reduce:transition-none">
        <span aria-hidden="true" className="bora-vento absolute left-1 top-1/2 flex -translate-y-1/2 flex-col gap-1">
          <span className="block h-0.5 w-3 rounded bg-azul-noite/60" /><span className="block h-0.5 w-2 rounded bg-azul-noite/60" /><span className="block h-0.5 w-3 rounded bg-azul-noite/60" />
        </span>
        <OnibusBora className="bora-onibus h-8 w-12" />
        <span aria-hidden="true" className="absolute -right-1 -top-1 rounded-full bg-azul-noite px-1.5 py-0.5 text-[10px] font-bold leading-none text-white ring-2 ring-white">IA</span>
      </span>
      <span aria-hidden="true"
        className="bora-balao pointer-events-none relative hidden rounded-cartao rounded-bl-none bg-azul-noite px-4 py-2 text-left text-white shadow-lg sm:block">
        <b className="block text-sm">Fale com a nossa IA</b>
        <span className="text-xs text-azul-claro">O Bora acha a sua rota conversando</span>
      </span>
    </button>
  );
}
