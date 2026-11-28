"use client";

import { IconeEvento } from "@/components/IconeEvento";
import { Botao } from "@/components/Botao";
import type { Posicao } from "@/lib/geo";

// A localização só é pedida quando a pessoa toca no botão e nunca sai do navegador: não vai para o servidor.
export function BotaoLocalizacao({ onPosicao, aviso, onAviso, dica }: {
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
      <Botao variante="destaque" tamanho="m" onClick={pedir} className="w-full sm:w-auto">
        <IconeEvento nome="ponto" className="size-5 text-azul-noite" /> Usar minha localização
      </Botao>
      {/* Sem aviso nem dica, o parágrafo fica só para o leitor de tela anunciar o que vier. O que vai para onde está no rodapé. */}
      <p className={aviso ?? dica ? "mt-1 text-xs text-cinza-texto" : "sr-only"} aria-live="polite">{aviso ?? dica}</p>
    </div>
  );
}
