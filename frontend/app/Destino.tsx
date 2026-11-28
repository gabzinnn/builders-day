"use client";

import type { Lugar } from "@/lib/geocodificar";
import { BuscaEndereco } from "./BuscaEndereco";
import { Escolhido } from "./Escolhido";
import { Passo } from "./Passo";

// Passo 2: para onde a pessoa quer ir (um endereço).
export function Destino({ local, onLocal }: { local?: Lugar; onLocal: (l: Lugar | undefined) => void }) {
  if (local) return <Escolhido n={2} titulo="Você vai para" nome={local.nome} onTrocar={() => onLocal(undefined)} />;
  return (
    <section aria-labelledby="titulo-destino" className="rounded-cartao border border-linha bg-white shadow-sm p-5">
      <h2 id="titulo-destino"><Passo n={2}>Para onde você quer ir?</Passo></h2>
      <div className="mt-3">
        <BuscaEndereco rotulo="Digite o endereço de destino" placeholder="Ex.: Praça Tiradentes, Centro" onEscolher={onLocal} />
      </div>
    </section>
  );
}
