"use client";

import { MapPin } from "lucide-react";
import { useEffect, useState } from "react";
import { buscarPontosProximos } from "@/lib/api";
import type { Lugar } from "@/lib/geocodificar";
import { BuscaEndereco } from "./BuscaEndereco";
import { Escolhido } from "./Escolhido";
import { Parada } from "./Parada";

// Passo 2: para onde a pessoa quer ir (um endereço).
// Se o endereço é uma área grande (Ilha do Fundão, um bairro), mostra os lugares com ponto de ônibus lá dentro para deixar exato.
export function Destino({ local, onLocal }: { local?: Lugar; onLocal: (l: Lugar | undefined) => void }) {
  const [lugares, setLugares] = useState<{ de: Lugar; lista: Lugar[] }>();

  useEffect(() => {
    if (!local?.raioArea) return;
    let vivo = true;
    buscarPontosProximos(local, local.raioArea, 20).then((pontos) => {
      if (!vivo) return;
      const vistos = new Set<string>();
      const lista: Lugar[] = [];
      for (const p of pontos) {
        const nome = p.nome.split("::")[0].trim();
        if (vistos.has(nome.toLowerCase())) continue;
        vistos.add(nome.toLowerCase());
        lista.push({ nome, lat: p.lat, lng: p.lng });
      }
      setLugares({ de: local, lista: lista.slice(0, 10) });
    }).catch(() => {});
    return () => { vivo = false; };
  }, [local]);

  if (local) {
    const lista = lugares?.de === local ? lugares.lista : [];
    return (
      <>
        <Escolhido n={2} titulo="Você vai para" nome={local.nome} onTrocar={() => onLocal(undefined)} ultima={lista.length === 0} />
        {lista.length > 1 && (
          <section aria-labelledby="titulo-dentro" className="-mt-2 ml-12">
            <h3 id="titulo-dentro" className="text-sm font-medium">É uma área grande. Quer chegar perto de algum destes lugares?</h3>
            <ul className="mt-2 flex flex-wrap gap-2">
              {lista.map((l) => (
                <li key={l.nome}>
                  <button type="button" onClick={() => onLocal({ ...l, nome: `${l.nome} (${local.nome.split(",")[0]})` })}
                    className="flex min-h-10 items-center gap-1.5 rounded-full border border-linha bg-white px-3 text-sm hover:bg-azul-claro">
                    <MapPin size={14} strokeWidth={1.5} aria-hidden="true" /> {l.nome}
                  </button>
                </li>
              ))}
            </ul>
          </section>
        )}
      </>
    );
  }
  return (
    <Parada n={2} id="titulo-destino" titulo="Para onde você quer ir?" ultima>
      <BuscaEndereco rotulo="Digite o endereço de destino" placeholder="Ex.: Praça Tiradentes, Centro" onEscolher={onLocal} />
    </Parada>
  );
}
