"use client";
import Image from "next/image";
import { useEffect, useRef, useState } from "react";
import logo from "@/identidade/logo/horizontal-cor.svg";
import { BotaoOuvir } from "@/components/BotaoOuvir";
import { buscarChegadas, buscarEstado, buscarLinhas, buscarSentidos, type Chegada, type Sentido, type Sugestao } from "@/lib/api";
import { horaRio } from "@/lib/hora";

const ATUALIZA_MS = 30_000; // o desafio pede atualização a cada ~30 s

const minutos = (m: number) => (m < 1 ? "chegando" : `${Math.round(m)} min`);
const falaMinutos = (m: number) => (m < 1 ? "chegando agora" : `em ${Math.round(m)} ${Math.round(m) === 1 ? "minuto" : "minutos"}`);

export default function Passageiro() {
  const [simulado, setSimulado] = useState<string>();
  const [linhas, setLinhas] = useState<string[]>([]);
  const [servico, setServico] = useState("");
  const [sentidos, setSentidos] = useState<Sentido[]>([]);
  const [shape, setShape] = useState("");
  const [stopId, setStopId] = useState("");
  const [resposta, setResposta] = useState<{ stopId: string; chegadas: Chegada[] }>();
  const [erro, setErro] = useState<string>();
  const sugerido = useRef<Sugestao>(null);

  const falha = (e: { mensagem?: string }) => setErro(e.mensagem ?? "Algo deu errado.");

  useEffect(() => {
    const atualiza = () => buscarEstado().then((e) => setSimulado(e.horario_simulado)).catch(falha);
    atualiza();
    buscarLinhas().then(({ linhas, sugestao }) => {
      setLinhas(linhas);
      sugerido.current = sugestao;
      setServico(sugestao?.servico ?? linhas[0] ?? "");
    }).catch(falha);
    const id = setInterval(atualiza, ATUALIZA_MS);
    return () => clearInterval(id);
  }, []);

  useEffect(() => {
    if (!servico) return;
    buscarSentidos(servico).then((s) => {
      // Na primeira carga, abre no ponto sugerido pelo backend (com ônibus chegando).
      const sug = sugerido.current?.servico === servico ? sugerido.current : null;
      sugerido.current = null;
      const escolhido = s.find((x) => x.shape_id === sug?.shape_id) ?? s[0];
      setSentidos(s);
      setShape(escolhido?.shape_id ?? "");
      setStopId(sug?.stop_id ?? escolhido?.pontos[0]?.stop_id ?? "");
    }).catch(falha);
  }, [servico]);

  useEffect(() => {
    if (!stopId) return;
    const atualiza = () => buscarChegadas(stopId).then((r) => { setResposta({ stopId, chegadas: r.chegadas }); setErro(undefined); }).catch(falha);
    atualiza();
    const id = setInterval(atualiza, ATUALIZA_MS);
    return () => clearInterval(id);
  }, [stopId]);

  const chegadas = resposta?.stopId === stopId ? resposta.chegadas : undefined; // só a do ponto escolhido
  const sentido = sentidos.find((s) => s.shape_id === shape);
  const ponto = sentido?.pontos.find((p) => p.stop_id === stopId);
  const daLinha = (chegadas ?? []).filter((c) => c.servico === servico);
  const outras = (chegadas ?? []).filter((c) => c.servico !== servico);
  const fala = !ponto ? "" : daLinha.length
    ? `Linha ${servico}, sentido ${sentido?.destino}, ponto ${ponto.nome}. Próximo ônibus ${falaMinutos(daLinha[0].minutos)}` +
      (daLinha[1] ? `, depois ${falaMinutos(daLinha[1].minutos)}.` : ".")
    : `Linha ${servico}, ponto ${ponto.nome}. Nenhum ônibus previsto nos próximos 30 minutos.`;

  const campo = "mt-1 block w-full rounded-p border border-linha bg-white px-3 py-2 text-azul-noite";

  return (
    <>
      <header className="border-b border-linha bg-white">
        <div className="h-6 bg-[url(../identidade/elementos/calcadao.svg)] bg-repeat-x" aria-hidden="true" />
        <div className="mx-auto flex max-w-3xl flex-wrap items-center justify-between gap-4 px-4 py-6">
          <Image src={logo} alt="No Ponto" className="h-10 w-auto" priority />
          <p className="text-sm text-cinza-texto" aria-live="polite">
            <span className="mr-2 inline-block size-2 rounded-full bg-vermelho-carioca" aria-hidden="true" />
            Replay · horário simulado <span className="font-mono text-azul-noite">{simulado ? horaRio(simulado) : "--:--"}</span>
          </p>
        </div>
      </header>

      <main className="mx-auto w-full max-w-3xl flex-1 px-4 py-8">
        <h1 className="text-2xl font-semibold">Quando o ônibus chega?</h1>
        <p className="mt-1 text-cinza-texto">Escolha a linha, o sentido e o seu ponto.</p>

        <form className="mt-6 grid gap-4 sm:grid-cols-3" onSubmit={(e) => e.preventDefault()}>
          <label className="text-sm font-medium">Linha
            <select className={`${campo} font-mono`} value={servico} onChange={(e) => setServico(e.target.value)}>
              {linhas.map((l) => <option key={l} value={l}>{l}</option>)}
            </select>
          </label>
          <label className="text-sm font-medium">Sentido
            <select className={campo} value={shape} onChange={(e) => {
              setShape(e.target.value);
              setStopId(sentidos.find((s) => s.shape_id === e.target.value)?.pontos[0]?.stop_id ?? "");
            }}>
              {sentidos.map((s) => <option key={s.shape_id} value={s.shape_id}>{s.destino}</option>)}
            </select>
          </label>
          <label className="text-sm font-medium">Ponto
            <select className={campo} value={stopId} onChange={(e) => setStopId(e.target.value)}>
              {sentido?.pontos.map((p, i) => <option key={`${p.stop_id}-${i}`} value={p.stop_id}>{p.nome}</option>)}
            </select>
          </label>
        </form>

        <section className="mt-8 rounded-cartao border border-linha bg-white p-6" aria-labelledby="titulo-previsao">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 id="titulo-previsao" className="flex items-center gap-2 font-semibold">
              <span className="rounded-p bg-azul-rio px-2 py-1 font-mono text-sm font-medium text-white">{servico || "---"}</span>
              {sentido?.destino}
            </h2>
            {fala && <BotaoOuvir texto={fala} />}
          </div>
          <p className="mt-1 text-sm text-cinza-texto">{ponto?.nome}</p>

          <div aria-live="polite" className="mt-4">
            {erro && <p role="alert" className="rounded-p bg-critico-fundo p-3 text-critico">{erro}</p>}
            {!erro && chegadas === undefined && <p className="text-cinza-texto">Calculando a previsão…</p>}
            {chegadas !== undefined && daLinha.length === 0 && <p>Nenhum ônibus da linha {servico} previsto nos próximos 30 min.</p>}
            <ul>
              {daLinha.map((c) => (
                <li key={c.id_veiculo} className="flex items-center justify-between gap-3 border-t border-linha py-4">
                  <span className="text-sm text-cinza-texto">Veículo <span className="font-mono">{c.id_veiculo}</span> · chega às <span className="font-mono">{horaRio(c.chegada_prevista)}</span></span>
                  <strong className="text-3xl font-medium tabular-nums whitespace-nowrap">{minutos(c.minutos)}</strong>
                </li>
              ))}
            </ul>
          </div>
        </section>

        {outras.length > 0 && (
          <section className="mt-6" aria-labelledby="titulo-outras">
            <h2 id="titulo-outras" className="font-semibold">Outras linhas neste ponto</h2>
            <ul className="mt-2 rounded-cartao border border-linha bg-white px-6">
              {outras.map((c) => (
                <li key={c.id_veiculo} className="flex items-center justify-between gap-3 border-t border-linha py-3 first:border-t-0">
                  <span className="rounded-p bg-azul-rio px-2 py-1 font-mono text-sm font-medium text-white">{c.servico}</span>
                  <span className="font-medium tabular-nums">{minutos(c.minutos)}</span>
                </li>
              ))}
            </ul>
          </section>
        )}
      </main>

      <footer className="mx-auto w-full max-w-3xl px-4 py-6 text-sm text-cinza-texto">
        Dados: SMTR, Prefeitura do Rio de Janeiro. Replay de um sábado (10h às 11h10) com previsão calculada ao vivo pelo backend.
      </footer>
    </>
  );
}
