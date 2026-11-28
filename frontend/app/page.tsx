"use client";
import Image from "next/image";
import { useEffect, useMemo, useRef, useState } from "react";
import { RelogioSimulado } from "@/components/RelogioSimulado";
import { buscarChegadas, buscarEstado, buscarLinhas, buscarSentidos, type Chegada, type Estado, type Modo, type Sentido, type Sugestao } from "@/lib/api";
import { useRelogioSimulado } from "@/lib/relogio";
import simbolo from "../identidade/logo/simbolo-negativo.svg";
import { CartaoProximo } from "./CartaoProximo";
import { MapaRotaCarregavel } from "./MapaRotaCarregavel";
import { SeletorSentido } from "./SeletorSentido";

const ATUALIZA_MS = 30_000; // o desafio pede atualização a cada ~30 s

const falaMinutos = (m: number) => (m < 1 ? "chegando agora" : `em ${Math.round(m)} ${Math.round(m) === 1 ? "minuto" : "minutos"}`);
const NOME_MODO: Record<Modo, string> = { aovivo: "Ao vivo", replay: "Replay" };
const campo = "mt-1 block min-h-12 w-full rounded-p border border-linha bg-white px-3 py-2 text-azul-noite";

export default function Passageiro() {
  const [estado, setEstado] = useState<Estado>();
  const [modo, setModo] = useState<Modo>();
  const infoModo = modo ? estado?.modos[modo] : undefined;
  const agora = useRelogioSimulado(infoModo?.horario);
  const [linhas, setLinhas] = useState<string[]>([]);
  const [servico, setServico] = useState("");
  const [busca, setBusca] = useState("");
  const [sentidos, setSentidos] = useState<Sentido[]>([]);
  const [shape, setShape] = useState("");
  const [stopId, setStopId] = useState("");
  const [resposta, setResposta] = useState<{ stopId: string; chegadas: Chegada[] }>();
  const [erro, setErro] = useState<string>();
  const alvo = useRef<Partial<Sugestao> & { servico: string } | null>(null);

  const falha = (e: { mensagem?: string }) => setErro(e.mensagem ?? "Algo deu errado. Tenta de novo daqui a pouco.");

  useEffect(() => {
    const atualiza = () => buscarEstado().then((e) => { setEstado(e); setModo((m) => m ?? e.modo); }).catch(falha);
    atualiza();
    const id = setInterval(atualiza, ATUALIZA_MS);
    return () => clearInterval(id);
  }, []);

  useEffect(() => {
    if (!modo) return;
    buscarLinhas(modo).then(({ linhas, sugestao }) => {
      setLinhas(linhas);
      alvo.current = sugestao;
      setServico(sugestao?.servico ?? linhas[0] ?? "");
      setBusca(sugestao?.servico ?? linhas[0] ?? "");
    }).catch(falha);
  }, [modo]);

  useEffect(() => {
    if (!servico) return;
    buscarSentidos(servico).then((s) => {
      // Abre no ponto pedido (sugestão do backend ou clique em outra linha), no sentido que passa por ele.
      const pedido = alvo.current?.servico === servico ? alvo.current : null;
      alvo.current = null;
      const escolhido = s.find((x) => x.shape_id === pedido?.shape_id)
        ?? s.find((x) => x.pontos.some((p) => p.stop_id === pedido?.stop_id)) ?? s[0];
      setSentidos(s);
      setShape(escolhido?.shape_id ?? "");
      setStopId(pedido?.stop_id && escolhido?.pontos.some((p) => p.stop_id === pedido.stop_id) ? pedido.stop_id : escolhido?.pontos[0]?.stop_id ?? "");
    }).catch(falha);
  }, [servico]);

  useEffect(() => {
    if (!stopId || !modo) return;
    const atualiza = () => buscarChegadas(stopId, modo).then((r) => { setResposta({ stopId, chegadas: r.chegadas }); setErro(undefined); }).catch(falha);
    atualiza();
    const id = setInterval(atualiza, ATUALIZA_MS);
    return () => clearInterval(id);
  }, [stopId, modo]);

  // Minutos que faltam, recalculados a cada segundo com o relógio simulado.
  const chegadas = useMemo(() => {
    if (resposta?.stopId !== stopId || agora === undefined) return undefined;
    return resposta.chegadas
      .map((c) => ({ ...c, minutos: (new Date(c.chegada_prevista).getTime() - agora) / 60_000 }))
      .filter((c) => c.minutos > -0.5);
  }, [resposta, stopId, agora]);

  // Ao vivo sem minuto novo há mais de 5 min: a API da SMTR está fora ou atrasada. Avisamos em vez de fingir.
  const ultimo = infoModo?.ultimo_minuto ? new Date(infoModo.ultimo_minuto).getTime() : undefined;
  const semDados = modo !== "aovivo" || !estado ? undefined
    : !ultimo ? "· carregando dados da SMTR…"
    : agora !== undefined && agora - ultimo > 5 * 60_000 ? "· sem dados novos da SMTR, troque para o replay" : undefined;

  const sentido = sentidos.find((s) => s.shape_id === shape);
  const ponto = sentido?.pontos.find((p) => p.stop_id === stopId);
  const daLinha = (chegadas ?? []).filter((c) => c.servico === servico);
  const outras = useMemo(() => {
    const primeira = new Map<string, Chegada>();
    for (const c of chegadas ?? []) if (c.servico !== servico && !primeira.has(c.servico)) primeira.set(c.servico, c);
    return [...primeira.values()];
  }, [chegadas, servico]);

  const fala = !ponto ? "" : daLinha.length
    ? `Linha ${servico}, rumo a ${sentido?.destino}, ponto ${ponto.nome}. Próximo ônibus ${falaMinutos(daLinha[0].minutos)}` + (daLinha[1] ? `, depois ${falaMinutos(daLinha[1].minutos)}.` : ".")
    : `Linha ${servico}, ponto ${ponto.nome}. Nenhum ônibus previsto nos próximos 30 minutos.`;

  function escolherLinha(valor: string) {
    setBusca(valor);
    if (linhas.includes(valor) && valor !== servico) setServico(valor);
  }

  function irParaLinha(c: Chegada) {
    alvo.current = { servico: c.servico, stop_id: stopId } as typeof alvo.current;
    setBusca(c.servico);
    setServico(c.servico);
  }

  return (
    <div className="mx-auto w-full max-w-3xl">
      <div className="relative overflow-hidden rounded-cartao bg-azul-noite p-6 text-white sm:p-8">
        <Image src={simbolo} alt="" aria-hidden="true" className="pointer-events-none absolute -right-4 -top-4 w-28 opacity-20 sm:w-40" />
        <h1 className="relative text-3xl font-semibold leading-tight sm:text-4xl">Quando o ônibus chega?</h1>
        <p className="relative mt-2 max-w-md text-azul-claro">Diz a linha e o ponto onde você está que a gente mostra, em tempo real.</p>
        <div className="relative mt-4 flex flex-wrap items-center gap-3">
          <RelogioSimulado ms={agora} modo={modo} aviso={semDados} escuro />
          {estado && Object.keys(estado.modos).length > 1 && (
            <div role="radiogroup" aria-label="Fonte dos dados" className="inline-flex rounded-p border border-azul-claro/40 p-0.5 text-sm">
              {(Object.keys(estado.modos) as Modo[]).map((m) => (
                <button key={m} type="button" role="radio" aria-checked={m === modo} onClick={() => { setResposta(undefined); setModo(m); }}
                  className={`min-h-9 rounded-p px-3 ${m === modo ? "bg-white font-medium text-azul-noite" : "text-azul-claro hover:text-white"}`}>
                  {NOME_MODO[m]}
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      <form className="mt-4 grid gap-4 rounded-cartao border border-linha bg-white p-5 sm:grid-cols-[9rem_1fr]" onSubmit={(e) => e.preventDefault()}>
        <label className="min-w-0 text-sm font-medium">Linha
          <input className={`${campo} font-mono text-lg`} list="linhas" value={busca} inputMode="text" autoComplete="off" placeholder="Ex.: 371"
            onChange={(e) => escolherLinha(e.target.value.trim())} />
          <datalist id="linhas">{linhas.map((l) => <option key={l} value={l} />)}</datalist>
        </label>
        <div className="grid min-w-0 gap-4">
          {sentidos.length > 0 && <SeletorSentido sentidos={sentidos} shape={shape} onEscolher={(s) => {
            setShape(s);
            setStopId(sentidos.find((x) => x.shape_id === s)?.pontos[0]?.stop_id ?? "");
          }} />}
        </div>
        <label className="min-w-0 text-sm font-medium sm:col-span-2">Em que ponto você está?
          <select className={campo} value={stopId} onChange={(e) => setStopId(e.target.value)} disabled={!sentido}>
            {sentido?.pontos.map((p, i) => <option key={`${p.stop_id}-${i}`} value={p.stop_id}>{p.nome}</option>)}
          </select>
        </label>
      </form>

      <div className="mt-6">
        {erro && <p role="alert" className="rounded-cartao bg-critico-fundo p-4 text-critico">{erro}</p>}
        {!erro && chegadas === undefined && (
          <div className="animate-pulse rounded-cartao border border-linha bg-white p-5 motion-reduce:animate-none" aria-live="polite">
            <p className="text-cinza-texto">Calculando a previsão…</p>
            <div className="mt-4 h-16 w-40 rounded-p bg-azul-claro" />
          </div>
        )}
        {chegadas !== undefined && ponto && sentido && (
          <CartaoProximo servico={servico} destino={sentido.destino} ponto={ponto.nome} proximos={daLinha} fala={fala} />
        )}
      </div>

      {sentido?.trajeto && ponto?.lat !== undefined && ponto.lng !== undefined && (
        <section className="mt-6 overflow-hidden rounded-cartao border border-linha bg-white" aria-labelledby="titulo-mapa">
          <h2 id="titulo-mapa" className="px-5 pt-4 font-semibold">Onde o ônibus está</h2>
          <p className="px-5 pb-3 text-sm text-cinza-texto">O mesmo que está escrito acima, no mapa: o seu ponto em azul e o ônibus em vermelho.</p>
          <MapaRotaCarregavel trajeto={sentido.trajeto} pontos={sentido.pontos}
            ponto={{ ...ponto, lat: ponto.lat, lng: ponto.lng }}
            onibus={daLinha.flatMap((c) => (c.lat !== undefined && c.lng !== undefined ? [{ id_veiculo: c.id_veiculo, lat: c.lat, lng: c.lng, minutos: c.minutos }] : []))} />
        </section>
      )}

      {outras.length > 0 && (
        <section className="mt-8" aria-labelledby="titulo-outras">
          <h2 id="titulo-outras" className="font-semibold">Outras linhas neste ponto</h2>
          <p className="text-sm text-cinza-texto">Toque numa linha para ver os detalhes.</p>
          <ul className="mt-3 grid grid-cols-[repeat(auto-fill,minmax(8.5rem,1fr))] gap-3">
            {outras.map((c) => (
              <li key={c.servico}>
                <button type="button" onClick={() => irParaLinha(c)} className="flex min-h-14 w-full items-center justify-between gap-2 rounded-cartao border border-linha bg-white px-4 py-3 text-left hover:bg-azul-claro">
                  <span className="rounded-p bg-azul-rio px-2 py-1 font-mono text-sm font-medium text-white">{c.servico}</span>
                  <span className="font-semibold tabular-nums">{c.minutos < 1 ? "agora" : `${Math.round(c.minutos)} min`}</span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}

      <p className="mt-8 rounded-p bg-azul-claro p-3 text-sm text-azul-noite">
        {modo === "replay"
          ? "Isto é um replay de um sábado de manhã (10h às 11h10), com a previsão calculada ao vivo pelo servidor. O relógio acima é o horário simulado."
          : "Ao vivo: posições de GPS atuais da SMTR, buscadas a cada minuto, e previsão calculada agora pelo servidor. Fonte: SMTR, Prefeitura do Rio de Janeiro."}
      </p>
    </div>
  );
}
