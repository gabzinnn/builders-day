"use client";

import { useState } from "react";
import type { Lugar } from "@/lib/geocodificar";
import { BotaoLocalizacao } from "./BotaoLocalizacao";
import { BuscaEndereco } from "./BuscaEndereco";
import { Escolhido } from "./Escolhido";
import { Passo } from "./Passo";

// Passo 1: onde a pessoa está. Três jeitos: localização do aparelho, endereço, ou já saber a linha.
export function Origem({ local, onLocal, onPorLinha }: { local?: Lugar; onLocal: (l: Lugar | undefined) => void; onPorLinha: () => void }) {
  const [aviso, setAviso] = useState<string>();
  if (local) return <Escolhido n={1} titulo="Você está em" nome={local.nome} onTrocar={() => onLocal(undefined)} />;
  return (
    <section aria-labelledby="titulo-origem" className="rounded-cartao border border-linha bg-white p-5">
      <h2 id="titulo-origem"><Passo n={1}>Onde você está?</Passo></h2>
      <div className="mt-3 grid gap-4">
        <BotaoLocalizacao onPosicao={(p) => onLocal({ nome: "Sua localização", lat: p.lat, lng: p.lng })} aviso={aviso} onAviso={setAviso} />
        <BuscaEndereco rotulo="Ou digite o endereço onde você está" placeholder="Ex.: Rua Dias da Cruz, Méier" onEscolher={onLocal} />
        <button type="button" onClick={onPorLinha} className="min-h-10 justify-self-start rounded-p px-1 text-left text-sm font-semibold text-azul-rio underline underline-offset-4">
          Já sei a minha linha
        </button>
      </div>
    </section>
  );
}
