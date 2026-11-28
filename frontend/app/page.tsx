"use client";

import { Ear } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { BotaoOuvir } from "@/components/BotaoOuvir";
import { CartaoPrevisao } from "@/components/CartaoPrevisao";
import { MapaRotaCarregavel } from "@/components/MapaRotaCarregavel";
import { RelogioSimulado } from "@/components/RelogioSimulado";
import { buscarLinhas, buscarPrevisoes } from "@/lib/api";
import { falarMinutos, minutosAte } from "@/lib/horario";
import { AGORA_EXEMPLO, PREVIEW } from "@/lib/preview";
import type { Linha, PrevisaoOnibus } from "@/lib/tipos";

const seletor = "min-h-12 rounded-p border border-linha bg-white px-3 text-base text-azul-noite focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-azul-noite";

export default function Passageiro() {
  const [linhas, setLinhas] = useState<Linha[] | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [servico, setServico] = useState("");
  const [stopId, setStopId] = useState("");
  const [onibus, setOnibus] = useState<PrevisaoOnibus[] | null>(null);
  const agora = PREVIEW ? AGORA_EXEMPLO : new Date().toISOString();

  useEffect(() => {
    buscarLinhas().then(setLinhas).catch((e) => setErro(e.mensagem ?? "Não foi possível carregar as linhas."));
  }, []);

  const linha = useMemo(() => linhas?.find((l) => l.servico === servico), [linhas, servico]);
  const ponto = linha?.pontos.find((p) => p.stop_id === stopId);

  useEffect(() => {
    if (!servico || !stopId) return;
    let ativo = true;
    const consultar = () => buscarPrevisoes(servico, stopId).then((r) => ativo && (setOnibus(r), setErro(null))).catch((e) => ativo && setErro(e.mensagem ?? "Erro ao buscar a previsão."));
    consultar();
    const t = setInterval(consultar, 30_000); // atualização a cada ~30 s, como o desafio pede
    return () => { ativo = false; clearInterval(t); };
  }, [servico, stopId]);

  const fala = linha && onibus?.length
    ? `Linha ${linha.servico}, ${linha.nome}. Próximo ônibus ${falarMinutos(minutosAte(onibus[0].chegada_prevista, agora))}.`
    : "";

  return (
    <section>
      <div className="rounded-cartao bg-azul-noite p-6 text-white md:p-10">
        <h1 className="text-3xl font-semibold md:text-4xl">Quando o próximo ônibus chega?</h1>
        <p className="mt-2 max-w-prose text-azul-claro">Escolha a linha e o seu ponto e veja o ônibus vindo no mapa.</p>
        <div className="mt-6 grid gap-4 md:grid-cols-2">
          <label className="flex flex-col gap-1 text-sm font-medium">
            Linha
            <select className={`${seletor} text-azul-noite`} value={servico} onChange={(e) => { setServico(e.target.value); setStopId(""); setOnibus(null); }}>
              <option value="">Escolha a linha</option>
              {linhas?.map((l) => <option key={l.servico} value={l.servico}>{l.servico} · {l.nome}</option>)}
            </select>
          </label>
          <label className="flex flex-col gap-1 text-sm font-medium">
            Ponto
            <select className={`${seletor} text-azul-noite`} value={stopId} disabled={!linha} onChange={(e) => { setStopId(e.target.value); setOnibus(null); }}>
              <option value="">{linha ? "Escolha o ponto" : "Escolha a linha antes"}</option>
              {linha?.pontos.map((p) => <option key={p.stop_id} value={p.stop_id}>{p.nome}</option>)}
            </select>
          </label>
        </div>
      </div>

      <div className="mt-4"><RelogioSimulado iso={PREVIEW ? AGORA_EXEMPLO : null} /></div>

      {erro && <p role="alert" className="mt-4 rounded-cartao bg-critico-fundo p-4 text-critico">{erro}</p>}
      {!linhas && !erro && <p className="mt-6 text-cinza-texto">Carregando linhas…</p>}

      {linha && ponto && (
        <div className="mt-6 grid gap-6 md:grid-cols-[1fr_380px]">
          <MapaRotaCarregavel linha={linha} stopId={stopId} onibus={onibus ?? []} />
          <div className="rounded-cartao border border-linha bg-white p-6" aria-live="polite">
            <div className="flex items-center gap-2">
              <span className="rounded-p bg-azul-rio px-2 py-1 font-mono text-sm font-medium text-white">{linha.servico}</span>
              <b>{ponto.nome}</b>
            </div>
            {!onibus && <p className="mt-4 text-cinza-texto">Buscando previsão…</p>}
            {onibus?.length === 0 && <p className="mt-4 text-cinza-texto">Nenhum ônibus previsto nos próximos 20 min.</p>}
            {onibus && onibus.length > 0 && (
              <>
                <ul className="mt-2">{onibus.map((o, i) => <CartaoPrevisao key={o.id_veiculo} onibus={o} agora={agora} destaque={i === 0} />)}</ul>
                <div className="mt-2"><BotaoOuvir texto={fala} /></div>
              </>
            )}
          </div>
        </div>
      )}

      {!linha && linhas && (
        <p className="mt-6 flex items-center gap-2 rounded-cartao border border-linha bg-white p-6 text-cinza-texto">
          <Ear size={16} strokeWidth={1.5} aria-hidden="true" /> Depois de escolher, o botão Ouvir lê a previsão em voz alta.
        </p>
      )}
    </section>
  );
}
