"use client";

import { useState } from "react";
import { buscarPontosProximos } from "@/lib/api";
import { enderecoDe, type Lugar } from "@/lib/geocodificar";
import { Botao } from "@/components/Botao";
import { BotaoLocalizacao } from "./BotaoLocalizacao";
import { BuscaEndereco } from "./BuscaEndereco";
import { Escolhido } from "./Escolhido";
import { Parada } from "./Parada";

// Passo 1: onde a pessoa está. Três jeitos: localização do aparelho, endereço, ou já saber a linha.
export function Origem({ local, onLocal, onPorLinha, ultima = false }: { local?: Lugar; onLocal: (l: Lugar | undefined) => void; onPorLinha: () => void; ultima?: boolean }) {
  const [aviso, setAviso] = useState<string>();

  // Mostra o endereço aproximado para a pessoa conferir: primeiro a rua pelo OpenStreetMap (até 6 s); se ele falhar ou
  // demorar, o ponto de ônibus mais perto pelos nossos dados (SMTR), que sempre responde. Só sem nenhum dos dois fica genérico.
  function usarPosicao(p: { lat: number; lng: number }) {
    setAviso("Achamos você. Buscando o endereço…");
    const limite = <T,>(ms: number, pr: Promise<T | undefined>) =>
      Promise.race([pr.catch(() => undefined), new Promise<undefined>((ok) => setTimeout(() => ok(undefined), ms))]);
    limite(6000, enderecoDe(p.lat, p.lng))
      .then(async (e) => {
        if (e) return `Perto de ${e}`;
        const ponto = await limite(6000, buscarPontosProximos(p, 600, 1).then((l) => l[0]));
        return ponto ? `Perto do ponto ${ponto.nome} (${ponto.metros} m)` : "Sua localização";
      })
      .then((nome) => { setAviso(undefined); onLocal({ nome, lat: p.lat, lng: p.lng }); });
  }
  if (local) return <Escolhido n={1} titulo="Você está em" nome={local.nome} onTrocar={() => onLocal(undefined)} ultima={ultima} />;
  return (
    <Parada n={1} id="titulo-origem" titulo="Onde você está?" ultima={ultima}>
      <div className="grid gap-4">
        <BotaoLocalizacao onPosicao={usarPosicao} aviso={aviso} onAviso={setAviso}
          dica="A gente acha o ponto mais perto e mostra o endereço para você conferir. Para achar o endereço, a posição vai ao OpenStreetMap; a gente não guarda nada." />
        <BuscaEndereco rotulo="Ou digite o endereço onde você está" placeholder="Ex.: Rua Dias da Cruz, Méier" onEscolher={onLocal} />
        <Botao variante="link" className="justify-self-start" onClick={onPorLinha}>Já sei a minha linha</Botao>
      </div>
    </Parada>
  );
}
