"use client";
import { Search } from "lucide-react";
import Image from "next/image";
import { useEffect, useMemo, useRef, useState } from "react";
import { IconeEvento } from "@/components/IconeEvento";
import { RelogioSimulado } from "@/components/RelogioSimulado";
import { buscarChegadas, buscarEstado, buscarLinhas, buscarSentidos, type Chegada, type Estado, type Modo, type Ponto, type Sentido, type Sugestao } from "@/lib/api";
import { pontoMaisPerto, textoDistancia, type Posicao } from "@/lib/geo";
import { useRelogioSimulado } from "@/lib/relogio";
import calcadao from "../identidade/elementos/calcadao.svg";
import simbolo from "../identidade/logo/simbolo-negativo.svg";
import { BotaoLocalizacao } from "./BotaoLocalizacao";
import { BuscaEndereco } from "./BuscaEndereco";
import { CartaoProximo } from "./CartaoProximo";
import { MapaRotaCarregavel } from "./MapaRotaCarregavel";
import { Passo } from "./Passo";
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
  const [voce, setVoce] = useState<Posicao>();
  const [avisoLocal, setAvisoLocal] = useState<string>();
  const [perto, setPerto] = useState<{ nome: string; metros: number }>();
  // O que foi buscado de verdade (botão Buscar). A tela só mostra os ônibus depois de buscar; mexer no formulário não muda o resultado sozinho.
  const [consulta, setConsulta] = useState<{ servico: string; sentido: Sentido; ponto: Ponto }>();
  const [origem, setOrigem] = useState<string>();   // endereço escolhido (vazio quando é a localização do aparelho)
  const alvo = useRef<Partial<Sugestao> & { servico: string } | null>(null);
  const voceRef = useRef<Posicao>(undefined);
  const buscaRef = useRef("");   // o que a pessoa digitou, para o intervalo das linhas ler sem recriar o efeito
  const buscarAoCarregar = useRef(false);   // clique numa "outra linha": já busca quando os sentidos chegarem

  const falha = (e: { mensagem?: string }) => setErro(e.mensagem ?? "Algo deu errado. Tenta de novo daqui a pouco.");

  // Ponto mais perto da pessoa dentro de um sentido; guarda a distância para mostrar na tela.
  function escolherPerto(s: Sentido | undefined): string | undefined {
    if (!s || !voceRef.current) return undefined;
    const achado = pontoMaisPerto(s.pontos, voceRef.current);
    setPerto(achado && { nome: achado.ponto.nome, metros: achado.metros });
    return achado?.ponto.stop_id;
  }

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
    // No ao vivo a lista muda (e vem vazia logo depois de o backend subir): atualiza sem mexer na escolha da pessoa.
    // A linha digitada antes de a lista chegar vale assim que ela aparece.
    const id = setInterval(() => buscarLinhas(modo).then((r) => {
      setLinhas(r.linhas);
      if (r.linhas.includes(buscaRef.current)) setServico(buscaRef.current);
    }).catch(() => {}), ATUALIZA_MS);
    return () => clearInterval(id);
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
      const pedidoNoSentido = pedido?.stop_id && escolhido?.pontos.some((p) => p.stop_id === pedido.stop_id) ? pedido.stop_id : undefined;
      const escolhidoStop = escolherPerto(escolhido) ?? pedidoNoSentido ?? escolhido?.pontos[0]?.stop_id ?? "";
      setStopId(escolhidoStop);
      const p = escolhido?.pontos.find((x) => x.stop_id === escolhidoStop);
      if (buscarAoCarregar.current && escolhido && p) setConsulta({ servico, sentido: escolhido, ponto: p });
      buscarAoCarregar.current = false;
    }).catch(falha);
  }, [servico]);

  useEffect(() => {
    const stop = consulta?.ponto.stop_id;
    if (!stop || !modo) return;
    const atualiza = () => buscarChegadas(stop, modo).then((r) => { setResposta({ stopId: stop, chegadas: r.chegadas }); setErro(undefined); }).catch(falha);
    atualiza();
    const id = setInterval(atualiza, ATUALIZA_MS);
    return () => clearInterval(id);
  }, [consulta, modo]);

  // Minutos que faltam, recalculados a cada segundo com o relógio simulado.
  const chegadas = useMemo(() => {
    if (!consulta || resposta?.stopId !== consulta.ponto.stop_id || agora === undefined) return undefined;
    return resposta.chegadas
      .map((c) => ({ ...c, minutos: (new Date(c.chegada_prevista).getTime() - agora) / 60_000 }))
      .filter((c) => c.minutos > -0.5);
  }, [resposta, consulta, agora]);

  // Ao vivo sem minuto novo há mais de 5 min: a API da SMTR está fora ou atrasada. Avisamos em vez de fingir.
  const ultimo = infoModo?.ultimo_minuto ? new Date(infoModo.ultimo_minuto).getTime() : undefined;
  const semDados = modo !== "aovivo" || !estado ? undefined
    : !ultimo ? "· carregando dados da SMTR…"
    : agora !== undefined && agora - ultimo > 5 * 60_000 ? "· sem dados novos da SMTR, troque para o replay" : undefined;

  const sentido = sentidos.find((s) => s.shape_id === shape);
  const ponto = sentido?.pontos.find((p) => p.stop_id === stopId);
  const temCoordenadas = !!sentido?.pontos.some((p) => p.lat !== undefined);
  const servicoR = consulta?.servico ?? "";
  const sentidoR = consulta?.sentido;
  const pontoR = consulta?.ponto;
  const mudou = !!consulta && (consulta.servico !== servico || consulta.ponto.stop_id !== stopId);
  const daLinha = (chegadas ?? []).filter((c) => c.servico === servicoR);
  const outras = useMemo(() => {
    const primeira = new Map<string, Chegada>();
    for (const c of chegadas ?? []) if (c.servico !== servicoR && !primeira.has(c.servico)) primeira.set(c.servico, c);
    return [...primeira.values()];
  }, [chegadas, servicoR]);

  const fala = !pontoR ? "" : daLinha.length
    ? `Linha ${servicoR}, rumo a ${sentidoR?.destino}, ponto ${pontoR.nome}. Próximo ônibus ${falaMinutos(daLinha[0].minutos)}` + (daLinha[1] ? `, depois ${falaMinutos(daLinha[1].minutos)}.` : ".")
    : `Linha ${servicoR}, ponto ${pontoR.nome}. Nenhum ônibus previsto nos próximos 30 minutos.`;

  function aoAcharVoce(p: Posicao, endereco?: string) {
    setOrigem(endereco);
    voceRef.current = p;
    setVoce(p);
    const id = escolherPerto(sentido);
    if (id) setStopId(id);
    else setAvisoLocal("Esta linha ainda não tem as coordenadas dos pontos. Escolha o ponto na lista.");
  }

  function buscarAgora() {
    if (!servico || !sentido || !ponto) return;
    setErro(undefined);
    setConsulta({ servico, sentido, ponto });
  }

  function escolherLinha(valor: string) {
    setBusca(valor);
    buscaRef.current = valor;
    if (linhas.includes(valor) && valor !== servico) setServico(valor);
  }

  function irParaLinha(c: Chegada) {
    alvo.current = { servico: c.servico, stop_id: consulta?.ponto.stop_id ?? stopId } as typeof alvo.current;
    buscarAoCarregar.current = true;
    setBusca(c.servico);
    setServico(c.servico);
  }

  return (
    <div className="mx-auto w-full max-w-3xl">
      <div className="relative overflow-hidden rounded-cartao bg-gradient-to-br from-azul-noite to-azul-rio text-white">
        <div className="relative p-6 pb-14 sm:p-8 sm:pb-16">
          <Image src={simbolo} alt="" aria-hidden="true" className="pointer-events-none absolute -right-3 top-3 w-24 sm:right-6 sm:w-36" />
          <p className="relative inline-flex items-center gap-2 rounded-full bg-white/15 px-3 py-1 text-xs font-semibold">
            <IconeEvento nome="ao-vivo" className="size-4 text-amarelo-sol" /> {modo === "replay" ? "Replay de um sábado" : "Ao vivo no Rio"}
          </p>
          <h1 className="relative mt-3 max-w-[14rem] text-3xl font-semibold leading-tight sm:max-w-none sm:text-4xl">Quando o ônibus chega?</h1>
          <p className="relative mt-2 max-w-md text-azul-claro">Diz a linha e o ponto onde você está que a gente mostra, em tempo real.</p>
          <div className="relative mt-4 flex flex-wrap items-center gap-3">
            <RelogioSimulado ms={agora} modo={modo} aviso={semDados} escuro />
            {estado && Object.keys(estado.modos).length > 1 && (
              <div role="radiogroup" aria-label="Fonte dos dados" className="inline-flex rounded-p border border-azul-claro/40 p-0.5 text-sm">
                {(Object.keys(estado.modos) as Modo[]).map((m) => (
                  <button key={m} type="button" role="radio" aria-checked={m === modo} onClick={() => { setResposta(undefined); setConsulta(undefined); setModo(m); }}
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

      <form className="mt-4 grid gap-4 rounded-cartao border border-linha bg-white p-5 sm:grid-cols-[9rem_1fr]" onSubmit={(e) => { e.preventDefault(); buscarAgora(); }}>
        <label className="min-w-0">
          <Passo n={1}>Linha</Passo>
          <input className={`${campo} font-mono text-lg`} list="linhas" value={busca} inputMode="text" autoComplete="off" placeholder="Ex.: 371"
            onChange={(e) => escolherLinha(e.target.value.trim())} />
          <datalist id="linhas">{linhas.map((l) => <option key={l} value={l} />)}</datalist>
          {busca && !linhas.includes(busca) && (
            <span role="status" className="mt-1 block text-sm text-cinza-texto">
              {linhas.length ? "Nenhum ônibus dessa linha rodando agora." : "Carregando as linhas…"}
            </span>
          )}
        </label>
        <div className="grid min-w-0 gap-4">
          {sentidos.length > 0 && <SeletorSentido sentidos={sentidos} shape={shape} onEscolher={(s) => {
            setShape(s);
            const novo = sentidos.find((x) => x.shape_id === s);
            setStopId(escolherPerto(novo) ?? novo?.pontos[0]?.stop_id ?? "");
          }} />}
        </div>
        <label className="min-w-0 sm:col-span-2">
          <Passo n={3}>Em que ponto você está?</Passo>
          <select className={campo} value={stopId} onChange={(e) => { setStopId(e.target.value); setPerto(undefined); }} disabled={!sentido}>
            {sentido?.pontos.map((p, i) => <option key={`${p.stop_id}-${i}`} value={p.stop_id}>{p.nome}</option>)}
          </select>
        </label>
        {temCoordenadas && <BotaoLocalizacao onPosicao={(p) => aoAcharVoce(p)} aviso={avisoLocal} onAviso={setAvisoLocal} />}
        {temCoordenadas && <BuscaEndereco onEscolher={(l) => aoAcharVoce({ lat: l.lat, lng: l.lng }, l.nome)} />}
        {perto && ponto?.nome === perto.nome && (
          <p role="status" className="rounded-p bg-amarelo-sol/30 p-3 text-sm text-azul-noite sm:col-span-2">
            Ponto mais perto {origem ? <>de <b>{origem}</b></> : "de você"}: <b>{perto.nome}</b>, a <b>{textoDistancia(perto.metros)}</b>.
            {perto.metros > 2000 && " Está meio longe, confere se a linha passa por aí."} Se preferir outro, troque na lista acima, e toque em Buscar.
          </p>
        )}
        <div className="sm:col-span-2">
          <button type="submit" disabled={!ponto} className="inline-flex min-h-14 w-full items-center justify-center gap-2 rounded-p bg-azul-rio px-6 py-3 text-lg font-semibold text-white hover:bg-azul-noite disabled:opacity-60">
            <Search size={20} strokeWidth={1.5} aria-hidden="true" /> Buscar ônibus
          </button>
          {mudou && <p role="status" className="mt-2 text-sm text-atencao">Você mudou a escolha. Toque em Buscar para atualizar a previsão.</p>}
        </div>
      </form>

      <div className="mt-6">
        {erro && <p role="alert" className="rounded-cartao bg-critico-fundo p-4 text-critico">{erro}</p>}
        {!consulta && ponto && (
          <p className="rounded-cartao border border-dashed border-azul-ceu bg-white p-5 text-center text-cinza-texto">
            Tudo pronto! Toque em <b className="text-azul-noite">Buscar ônibus</b> para ver quando o ônibus chega ao ponto <b className="text-azul-noite">{ponto.nome}</b>.
          </p>
        )}
        {consulta && !erro && chegadas === undefined && (
          <div className="animate-pulse rounded-cartao border border-linha bg-white p-5 motion-reduce:animate-none" aria-live="polite">
            <p className="text-cinza-texto">Calculando a previsão…</p>
            <div className="mt-4 h-16 w-40 rounded-p bg-azul-claro" />
          </div>
        )}
        {chegadas !== undefined && pontoR && sentidoR && (
          <CartaoProximo servico={servicoR} destino={sentidoR.destino} ponto={pontoR.nome} proximos={daLinha} fala={fala} />
        )}
      </div>

      {sentidoR?.trajeto && pontoR?.lat !== undefined && pontoR.lng !== undefined && (
        <section className="mt-6 overflow-hidden rounded-cartao border border-linha bg-white" aria-labelledby="titulo-mapa">
          <h2 id="titulo-mapa" className="px-5 pt-4 font-semibold">Onde o ônibus está</h2>
          <p className="px-5 pb-3 text-sm text-cinza-texto">O mesmo que está escrito acima, no mapa: o seu ponto em azul, o ônibus em vermelho{voce ? ` e ${origem ? "o seu endereço" : "você"} em amarelo` : ""}.</p>
          <MapaRotaCarregavel trajeto={sentidoR.trajeto} pontos={sentidoR.pontos} voce={voce}
            ponto={{ ...pontoR, lat: pontoR.lat, lng: pontoR.lng }}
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
                <button type="button" onClick={() => irParaLinha(c)}
                  className={`flex min-h-14 w-full items-center justify-between gap-2 rounded-cartao border px-4 py-3 text-left hover:brightness-95 ${c.minutos <= 5 ? "border-no-horario/30 bg-no-horario-fundo" : "border-linha bg-white"}`}>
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
