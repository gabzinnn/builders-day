"use client";

import { IconeEvento } from "@/components/IconeEvento";
import type { Posicao } from "@/lib/geo";

// A localização só é pedida quando a pessoa toca no botão e nunca sai do navegador: não vai para o servidor.
export function BotaoLocalizacao({ onPosicao, aviso, onAviso, dica = "A gente acha o ponto mais perto de você. Sua localização fica só no seu aparelho." }: {
  onPosicao: (p: Posicao) => void; aviso?: string; onAviso: (texto: string | undefined) => void; dica?: string;
}) {
  function pedir() {
    if (!("geolocation" in navigator)) return onAviso("Este aparelho não consegue achar a sua localização. Escolha o ponto na lista.");
    onAviso("Procurando você…");
    navigator.geolocation.getCurrentPosition(
      (pos) => { onAviso(undefined); onPosicao({ lat: pos.coords.latitude, lng: pos.coords.longitude }); },
      (erro) => onAviso(erro.code === erro.PERMISSION_DENIED
        ? "Sem permissão para usar a localização. Tudo bem: escolha o ponto na lista."
        : "Não deu para achar você agora. Escolha o ponto na lista ou tente de novo."),
      { timeout: 10_000, maximumAge: 60_000 },
    );
  }
  return (
    <div className="sm:col-span-2">
      <button type="button" onClick={pedir} className="inline-flex min-h-12 w-full items-center justify-center gap-2 rounded-p bg-amarelo-sol px-4 py-2 font-semibold text-azul-noite hover:brightness-95 sm:w-auto">
        <IconeEvento nome="ponto" className="size-5 text-azul-noite" /> Usar minha localização
      </button>
      <p className="mt-1 text-xs text-cinza-texto" aria-live="polite">{aviso ?? dica}</p>
    </div>
  );
}
