"use client";
import { ArrowLeft, ChevronRight, Info, MessageCircle } from "lucide-react";
import { useEffect, useState } from "react";
import { Botao } from "@/components/Botao";
import { CabecalhoDaTela } from "@/components/CabecalhoDaTela";
import { IconeEvento } from "@/components/IconeEvento";
import { Mensagem } from "@/components/Mensagem";
import { RelogioSimulado } from "@/components/RelogioSimulado";
import { Segmentado } from "@/components/Segmentado";
import { buscarEstado, type Estado, type Modo } from "@/lib/api";
import type { Lugar } from "@/lib/geocodificar";
import { useRelogioSimulado } from "@/lib/relogio";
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

  const voltar = (
    <Botao variante="link" className="justify-self-start" onClick={() => setTela("rotas")}>
      <ArrowLeft size={16} strokeWidth={1.5} aria-hidden="true" /> Voltar: dizer onde estou e pra onde vou
    </Botao>
  );

  return (
    <div className="mx-auto w-full max-w-3xl">
      <CabecalhoDaTela estreito
        selo={<><IconeEvento nome="ao-vivo" className="size-4" /> {modo === "replay" ? "Replay de um sábado" : "Ao vivo no Rio"}</>}
        titulo="Pra onde você vai?"
        letreiro={[
          modo === "aovivo" && estado?.modos.aovivo?.veiculos ? `${estado.modos.aovivo.veiculos.toLocaleString("pt-BR")} ônibus no GPS agora` : "",
          modo === "replay" ? "Replay de um sábado" : "",
          "Dados da SMTR em tempo real",
        ]}
        descricao="Diz onde você está e pra onde vai. A gente mostra os ônibus que vão te levar, em tempo real.">
        <RelogioSimulado ms={agora} modo={modo} aviso={semDados} escuro />
        {estado && Object.keys(estado.modos).length > 1 && (
          <Segmentado rotulo="Fonte dos dados" escuro valor={modo} onMudar={setModo}
            opcoes={(Object.keys(estado.modos) as Modo[]).map((m) => ({ id: m, nome: NOME_MODO[m] }))} />
        )}
      </CabecalhoDaTela>

      {aoVivoFora && (
        <Mensagem tom="atencao" role="status" className="mt-4" titulo="O ao vivo está fora do ar agora.">
          <p>
            A Prefeitura do Rio (SMTR) não está enviando a posição dos ônibus.{" "}
            {modo === "replay" ? "Por isso você está vendo um replay gravado de um sábado, com horário simulado." : "Por isso não aparece nenhum ônibus no ao vivo."}
          </p>
          {modo !== "replay" && estado?.modos.replay && (
            <Botao variante="principal" className="mt-3" onClick={() => setModo("replay")}>Ver o replay de um sábado</Botao>
          )}
        </Mensagem>
      )}

      {erro && !estado && <Mensagem tom="erro" className="mt-4">{erro}</Mensagem>}

      <div className="mt-4 grid gap-4">
        {tela === "bora" ? (
          <>
            {voltar}
            {modo && <Bora key={modo} modo={modo} agora={agora} />}
          </>
        ) : tela === "linha" ? (
          <>
            {voltar}
            {modo && <PorLinha key={modo} modo={modo} agora={agora} />}
          </>
        ) : (
          <>
            {/* O Bora como um balão de conversa: quem prefere falar em vez de preencher. */}
            <button type="button" onClick={() => setTela("bora")} className="group mb-4 flex items-end gap-3 justify-self-start text-left">
              <span aria-hidden="true" className="grid size-11 shrink-0 place-items-center rounded-full bg-azul-rio text-white"><MessageCircle size={22} strokeWidth={1.5} /></span>
              <span className="rounded-cartao rounded-bl-none bg-azul-rio px-4 py-3 text-white shadow-sm transition-colors group-hover:bg-azul-noite">
                <b className="block">Prefere conversar? Fale com o Bora</b>
                <span className="text-sm text-azul-claro">Diga pra onde vai, por texto ou por voz, e ele acha a rota.</span>
              </span>
              <ChevronRight size={20} strokeWidth={1.5} aria-hidden="true" className="mb-3 shrink-0 text-azul-rio transition-transform group-hover:translate-x-1 motion-reduce:transform-none" />
            </button>
            <Origem local={origem} onLocal={setOrigem} onPorLinha={() => setTela("linha")} ultima={!origem} />
            {origem && <Destino local={destino} onLocal={setDestino} />}
            {origem && destino && modo && <Rotas origem={origem} destino={destino} modo={modo} agora={agora} onPorLinha={() => setTela("linha")} />}
          </>
        )}
      </div>

      <p className="mt-10 flex gap-2 text-sm text-cinza-texto"><Info size={16} strokeWidth={1.5} aria-hidden="true" className="mt-0.5 shrink-0" /><span>
        {modo === "replay"
          ? "Isto é um replay de um sábado de manhã (10h às 11h10), com a previsão calculada ao vivo pelo servidor. O relógio acima é o horário simulado."
          : "Ao vivo: posições de GPS atuais da SMTR, buscadas a cada minuto, e previsão calculada agora pelo servidor. Fonte: SMTR, Prefeitura do Rio de Janeiro."}
      </span></p>
    </div>
  );
}
