"use client";

import type { Lugar } from "@/lib/geocodificar";
import { BuscaEndereco } from "./BuscaEndereco";
import { Escolhido } from "./Escolhido";
import { Parada } from "./Parada";

// Passo 2: para onde a pessoa quer ir (um endereço).
export function Destino({ local, onLocal }: { local?: Lugar; onLocal: (l: Lugar | undefined) => void }) {
  if (local) return <Escolhido n={2} titulo="Você vai para" nome={local.nome} onTrocar={() => onLocal(undefined)} ultima />;
  return (
    <Parada n={2} id="titulo-destino" titulo="Para onde você quer ir?" ultima>
      <BuscaEndereco rotulo="Digite o endereço de destino" placeholder="Ex.: Praça Tiradentes, Centro" onEscolher={onLocal} />
    </Parada>
  );
}
