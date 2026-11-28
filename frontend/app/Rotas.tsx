"use client";

import { useEffect, useMemo, useState } from "react";
import { Carregando } from "@/components/Girando";
import { Footprints } from "lucide-react";
import { buscarAvisos, buscarRotas, type Aviso, type Modo, type Rota } from "@/lib/api";
import type { Lugar } from "@/lib/geocodificar";
import { distanciaMetros, minutosAPe, textoDistancia } from "@/lib/geo";
import { CRITERIOS, minutosAte, ordenar, vitorias, type Criterio } from "@/lib/rotas";
import { Atualizado } from "@/components/Atualizado";
import { Botao } from "@/components/Botao";
import { Mensagem } from "@/components/Mensagem";
import { Segmentado } from "@/components/Segmentado";
import { CartaoRota } from "./CartaoRota";
import { MapaRotasCarregavel } from "./MapaRotasCarregavel";

const ATUALIZA_MS = 30_000; // o desafio pede atualização a cada ~30 s

// Passo 3: as opções de rota entre os dois lugares, com os ônibus que estão chegando.
export function Rotas({ origem, destino, modo, agora, onPorLinha }: {
  origem: Lugar; destino: Lugar; modo: Modo; agora: number | undefined; onPorLinha: () => void;
}) {
  const chave = `${origem.lat},${origem.lng}|${destino.lat},${destino.lng}|${modo}`;
  const [dados, setDados] = useState<{ chave: string; rotas: Rota[]; raioAmpliado: boolean }>();
  const [avisos, setAvisos] = useState<{ chave: string; porLinha: Record<string, Aviso[]> }>();
  const [erro, setErro] = useState<string>();
  const [criterio, setCriterio] = useState<Criterio>("rapida");
  const [escolhida, setEscolhida] = useState<string>();
  const [tick, setTick] = useState(0);                       // botão Atualizar: refaz a consulta agora
  const [atualizadoEm, setAtualizadoEm] = useState<number>();
  const [carregando, setCarregando] = useState(false);

  useEffect(() => {
    const atualiza = () => {
      setCarregando(true);
      return buscarRotas(origem, destino, modo).then((r) => { setDados({ chave, ...r }); setErro(undefined); setAtualizadoEm(Date.now()); })
        .catch((e: { mensagem?: string }) => setErro(e.mensagem ?? "Não deu para buscar as rotas agora. Tente de novo daqui a pouco."))
        .finally(() => setCarregando(false));
    };
    atualiza();
    const id = setInterval(atualiza, ATUALIZA_MS);
    return () => clearInterval(id);
  }, [origem, destino, modo, chave, tick]);

  const rotas = dados?.chave === chave ? dados.rotas : undefined;
  // Ir a pé: estimativa em linha reta, só quando é perto (até 2,5 km). Aparece junto das rotas ou no lugar delas.
  const reta = distanciaMetros(origem, destino);
  const aPe = reta <= 2500 && (
    <p className="mt-3 flex items-start gap-2 rounded-p bg-nevoa p-3 text-sm text-azul-noite">
      <Footprints size={18} strokeWidth={1.5} aria-hidden="true" className="mt-0.5 shrink-0" />
      <span>A pé: <b>~{minutosAPe(reta * 1.3)} min</b> ({textoDistancia(reta * 1.3)}). Estimativa pela distância em linha reta com 30% a mais pelas ruas.</span>
    </p>
  );
  const lista = useMemo(() => (rotas ? ordenar(rotas, criterio) : []), [rotas, criterio]);

  // Avisos que a operação aprovou para as linhas das rotas mais prováveis. O detector e a triagem só rodam no replay: no ao vivo não há aviso.
  useEffect(() => {
    if (!rotas || modo !== "replay") return;
    const pernas = ordenar(rotas, "rapida").slice(0, 5).flatMap((r) => r.pernas);
    const unicas = [...new Map(pernas.map((p) => [p.servico, p.embarque.stop_id])).entries()];
    Promise.all(unicas.map(([servico, stop]) => buscarAvisos(servico, stop).then((a) => [servico, a] as const).catch(() => [servico, []] as const)))
      .then((pares) => setAvisos({ chave, porLinha: Object.fromEntries(pares) }));
  }, [rotas, modo, chave]);

  // "Ver no mapa": troca a rota do mapa e leva a pessoa até ele (o mapa fica acima da lista).
  function verNoMapa(shape: string) {
    setEscolhida(shape);
    const reduzido = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    requestAnimationFrame(() => document.getElementById("mapa-rotas")?.scrollIntoView({ behavior: reduzido ? "auto" : "smooth", block: "start" }));
  }

  const mapa = lista.find((r) => r.shape_id === escolhida) ?? lista[0];

  if (erro && !rotas) return <Mensagem tom="erro">{erro}</Mensagem>;
  if (!rotas) {
    return (
      <div className="animate-pulse py-2 motion-reduce:animate-none" aria-live="polite">
        <Carregando>Procurando os ônibus que levam você até lá</Carregando>
        <div className="mt-4 h-16 w-40 rounded-p bg-azul-claro" />
      </div>
    );
  }
  if (rotas.length === 0) {
    return (
      <div className="border-l-4 border-amarelo-sol py-2 pl-6">
        <p className="text-lg font-semibold">Não achei ônibus a caminho entre esses dois lugares agora</p>
        <p className="mt-1 text-cinza-texto">Mesmo aceitando andar até 1,5 km, as linhas no ar agora não se encontram. Veja as linhas que te deixam mais perto do destino.</p>
        {aPe}
        <Botao variante="principal" tamanho="m" className="mt-4" onClick={onPorLinha}>Ver as linhas que chegam mais perto</Botao>
      </div>
    );
  }

  return (
    <section aria-labelledby="titulo-rotas">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 id="titulo-rotas" className="text-lg font-semibold">{rotas.length === 1 ? "1 opção de rota" : `${rotas.length} opções de rota`}</h2>
        <Atualizado quando={atualizadoEm} carregando={carregando} onAtualizar={() => setTick((t) => t + 1)} />
      </div>
      <p className="text-sm text-cinza-texto">Rotas diretas e com uma troca de ônibus. O horário vem do GPS do ônibus a caminho; quando ele ainda não aparece, da frequência da linha (marcado como estimado).</p>
      {dados?.raioAmpliado && (
        <Mensagem tom="atencao" compacta className="mt-3">Não há ponto com essas linhas a poucos passos. Estas rotas pedem andar um pouco mais (até 1 km até o ponto ou 1,5 km até o destino).</Mensagem>
      )}
      {aPe}
      <Botao variante="link" className="mt-1" onClick={onPorLinha}>Prefere escolher a linha? Ver as linhas que vão até lá</Botao>
      <div className="mt-3"><Segmentado rotulo="Ordenar as rotas" opcoes={CRITERIOS} valor={criterio} onMudar={setCriterio} /></div>

      {mapa && (
        <div id="mapa-rotas" className="surge mt-4 scroll-mt-24 overflow-hidden rounded-cartao">
          <MapaRotasCarregavel origem={origem} destino={destino} rota={mapa} />
        </div>
      )}

      <ul className="mt-5 grid gap-6">
        {lista.map((r) => (
          <CartaoRota key={r.shape_id} rota={r} vitorias={vitorias(rotas, r)} selecionada={r === mapa}
            minutosAteEmbarque={agora !== undefined ? minutosAte(r.onibus[0].chega_embarque, agora) : r.onibus[0].minutos_ate_embarque}
            avisos={avisos?.chave === chave ? avisos.porLinha : {}} onVerNoMapa={() => verNoMapa(r.shape_id)} />
        ))}
      </ul>
    </section>
  );
}
