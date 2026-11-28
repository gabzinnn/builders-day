"use client";
import Image from "next/image";
import { useEffect, useState } from "react";
import { IconeEvento } from "@/components/IconeEvento";
import { RelogioSimulado } from "@/components/RelogioSimulado";
import { MessageCircle } from "lucide-react";
import { buscarEstado, type Estado, type Modo } from "@/lib/api";
import type { Lugar } from "@/lib/geocodificar";
import { useRelogioSimulado } from "@/lib/relogio";
import calcadao from "../identidade/elementos/calcadao.svg";
import simbolo from "../identidade/logo/simbolo-negativo.svg";
import { Bora } from "./Bora";
import { Destino } from "./Destino";
import { Origem } from "./Origem";
import { PorLinha } from "./PorLinha";
import { Rotas } from "./Rotas";

const ATUALIZA_MS = 30_000; // o desafio pede atualização a cada ~30 s
const NOME_MODO: Record<Modo, string> = { aovivo: "Ao vivo", replay: "Replay" };

export default function Passageiro() {
  const [estado, setEstado] = useState<Estado>();
  const [modo, setModo] = useState<Modo>();
  const infoModo = modo ? estado?.modos[modo] : undefined;
  const agora = useRelogioSimulado(infoModo?.horario);
  const [origem, setOrigem] = useState<Lugar>();
  const [destino, setDestino] = useState<Lugar>();
  const [tela, setTela] = useState<"rotas" | "linha" | "bora">("rotas");   // rotas: onde estou e pra onde vou; linha: já sei a minha linha; bora: conversar com o agente
  const [erro, setErro] = useState<string>();

  useEffect(() => {
    const atualiza = () => buscarEstado().then((e) => { setEstado(e); setModo((m) => m ?? (e.modo === "aovivo" && !e.modos.aovivo?.veiculos && e.modos.replay ? "replay" : e.modo)); }).catch((e: { mensagem?: string }) => setErro(e.mensagem ?? "Algo deu errado. Tenta de novo daqui a pouco."));
    atualiza();
    const id = setInterval(atualiza, ATUALIZA_MS);
    return () => clearInterval(id);
  }, []);

  // Ao vivo sem minuto novo há mais de 5 min, ou com o minuto vazio: a API da SMTR está fora ou atrasada. Avisamos em vez de fingir.
  // Sem nenhum ônibus no ao vivo, a tela já abre no replay (acima).
  const ultimo = infoModo?.ultimo_minuto ? new Date(infoModo.ultimo_minuto).getTime() : undefined;
  // A SMTR responde, mas sem nenhum ônibus (ou com erro): aviso claro no topo, em qualquer modo.
  const aoVivoFora = !!estado?.modos.aovivo && !estado.modos.aovivo.veiculos;
  const semDados = modo !== "aovivo" || !estado ? undefined
    : !ultimo ? "· carregando dados da SMTR…"
    : agora !== undefined && agora - ultimo > 5 * 60_000 ? "· sem dados novos da SMTR, troque para o replay" : undefined;

  return (
    <div className="mx-auto w-full max-w-3xl">
      <div className="relative overflow-hidden rounded-cartao bg-gradient-to-br from-azul-noite to-azul-rio text-white">
        <div className="relative p-6 pb-14 sm:p-8 sm:pb-16">
          <Image src={simbolo} alt="" aria-hidden="true" className="pointer-events-none absolute -right-3 top-3 w-24 sm:right-6 sm:w-36" />
          <p className="relative inline-flex items-center gap-2 rounded-full bg-white/15 px-3 py-1 text-xs font-semibold">
            <IconeEvento nome="ao-vivo" className="size-4 text-amarelo-sol" /> {modo === "replay" ? "Replay de um sábado" : "Ao vivo no Rio"}
          </p>
          <h1 className="relative mt-3 max-w-[14rem] text-3xl font-semibold leading-tight sm:max-w-none sm:text-4xl">Pra onde você vai?</h1>
          <p className="relative mt-2 max-w-md text-azul-claro">Diz onde você está e pra onde vai. A gente mostra os ônibus que vão te levar, em tempo real.</p>
          <div className="relative mt-4 flex flex-wrap items-center gap-3">
            <RelogioSimulado ms={agora} modo={modo} aviso={semDados} escuro />
            {estado && Object.keys(estado.modos).length > 1 && (
              <div role="radiogroup" aria-label="Fonte dos dados" className="inline-flex rounded-p border border-azul-claro/40 p-0.5 text-sm">
                {(Object.keys(estado.modos) as Modo[]).map((m) => (
                  <button key={m} type="button" role="radio" aria-checked={m === modo} onClick={() => setModo(m)}
                    className={`min-h-9 rounded-p px-3 ${m === modo ? "bg-white font-medium text-azul-noite" : "text-azul-claro hover:text-white"}`}>
                    {NOME_MODO[m]}
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>
        <div aria-hidden="true" className="absolute inset-x-0 bottom-0 h-6 bg-repeat-x" style={{ backgroundImage: `url(${calcadao.src})` }} />
      </div>


      {aoVivoFora && (
        <div role="status" className="mt-4 rounded-cartao border border-atencao/40 bg-atencao-fundo p-4 text-atencao">
          <p className="font-semibold">O ao vivo está fora do ar agora.</p>
          <p className="mt-1">
            A Prefeitura do Rio (SMTR) não está enviando a posição dos ônibus.{" "}
            {modo === "replay" ? "Por isso você está vendo um replay gravado de um sábado, com horário simulado." : "Por isso não aparece nenhum ônibus no ao vivo."}
          </p>
          {modo !== "replay" && estado?.modos.replay && (
            <button type="button" onClick={() => setModo("replay")} className="mt-2 min-h-10 rounded-p bg-azul-rio px-4 font-semibold text-white hover:bg-azul-noite">Ver o replay de um sábado</button>
          )}
        </div>
      )}

      {erro && !estado && <p role="alert" className="mt-4 rounded-cartao bg-critico-fundo p-4 text-critico">{erro}</p>}

      <div className="mt-4 grid gap-4">
        {tela === "bora" ? (
          <>
            <button type="button" onClick={() => setTela("rotas")} className="min-h-10 justify-self-start rounded-p px-1 text-sm font-semibold text-azul-rio underline underline-offset-4">
              Voltar: dizer onde estou e pra onde vou
            </button>
            {modo && <Bora key={modo} modo={modo} agora={agora} />}
          </>
        ) : tela === "linha" ? (
          <>
            <button type="button" onClick={() => setTela("rotas")} className="min-h-10 justify-self-start rounded-p px-1 text-sm font-semibold text-azul-rio underline underline-offset-4">
              Voltar: dizer onde estou e pra onde vou
            </button>
            {modo && <PorLinha key={modo} modo={modo} agora={agora} />}
          </>
        ) : (
          <>
            <button type="button" onClick={() => setTela("bora")} className="flex min-h-14 items-center gap-3 rounded-cartao border border-azul-ceu bg-azul-claro p-4 text-left hover:brightness-95">
              <MessageCircle size={24} strokeWidth={1.5} aria-hidden="true" className="shrink-0 text-azul-rio" />
              <span><b className="block">Perguntar ao Bora</b><span className="text-sm text-cinza-texto">Prefere conversar? Diga pra onde vai, por texto ou por voz, e o Bora acha a rota.</span></span>
            </button>
            <Origem local={origem} onLocal={setOrigem} onPorLinha={() => setTela("linha")} />
            {origem && <Destino local={destino} onLocal={setDestino} />}
            {origem && destino && modo && <Rotas origem={origem} destino={destino} modo={modo} agora={agora} onPorLinha={() => setTela("linha")} />}
          </>
        )}
      </div>

      <p className="mt-8 rounded-p bg-azul-claro p-3 text-sm text-azul-noite">
        {modo === "replay"
          ? "Isto é um replay de um sábado de manhã (10h às 11h10), com a previsão calculada ao vivo pelo servidor. O relógio acima é o horário simulado."
          : "Ao vivo: posições de GPS atuais da SMTR, buscadas a cada minuto, e previsão calculada agora pelo servidor. Fonte: SMTR, Prefeitura do Rio de Janeiro."}
      </p>
    </div>
  );
}
