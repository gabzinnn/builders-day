"use client";
import { Search } from "lucide-react";
import { Carregando, Girando } from "@/components/Girando";
import { useEffect, useMemo, useRef, useState } from "react";
import type { Lugar } from "@/lib/geocodificar";
import { buscarPontosProximos, buscarAvisos, buscarChegadas, buscarLinhas, buscarSentidos, type Aviso, type Chegada, type Modo, type Ponto, type Sentido, type Sugestao } from "@/lib/api";
import { pontoMaisPerto, textoDistancia, type Posicao } from "@/lib/geo";
import { Atualizado } from "@/components/Atualizado";
import { Botao } from "@/components/Botao";
import { Mensagem } from "@/components/Mensagem";
import { SeloLinha } from "@/components/SeloLinha";
import { AvisosDaOperacao } from "./AvisosDaOperacao";
import { BotaoLocalizacao } from "./BotaoLocalizacao";
import { BuscaEndereco } from "./BuscaEndereco";
import { CartaoProximo } from "./CartaoProximo";
import { LinhasSugeridas, type Alvo } from "./LinhasSugeridas";
import { MapaRotaCarregavel } from "./MapaRotaCarregavel";
import { Passo } from "./Passo";
import { SeletorSentido } from "./SeletorSentido";

const ATUALIZA_MS = 30_000; // o desafio pede atualização a cada ~30 s

const falaMinutos = (m: number) => (m < 1 ? "chegando agora" : `em ${Math.round(m)} ${Math.round(m) === 1 ? "minuto" : "minutos"}`);
const campo = "mt-1 block min-h-12 w-full rounded-p border border-linha bg-white px-3 py-2 text-azul-noite";

// "Já sei a minha linha": escolhe linha, sentido e ponto e vê quando o ônibus chega (o fluxo que existia antes da tela de rotas).
// Com origem e destino (vindos da tela de rotas), abre nas linhas que levam até lá, no ponto de embarque perto da origem.
export function PorLinha({ modo, agora, origem: deOnde, destino: paraOnde }: { modo: Modo; agora: number | undefined; origem?: Lugar; destino?: Lugar }) {
  const [linhas, setLinhas] = useState<string[]>([]);
  const [servico, setServico] = useState("");
  const [busca, setBusca] = useState("");
  const [sentidos, setSentidos] = useState<Sentido[]>([]);
  const [shape, setShape] = useState("");
  const [stopId, setStopId] = useState("");
  const [resposta, setResposta] = useState<{ stopId: string; chegadas: Chegada[] }>();
  const [erro, setErro] = useState<string>();
  const [voce, setVoce] = useState<Posicao | undefined>(deOnde && { lat: deOnde.lat, lng: deOnde.lng });
  const [avisoLocal, setAvisoLocal] = useState<string>();
  const [perto, setPerto] = useState<{ nome: string; metros: number }>();
  // O que foi buscado de verdade (botão Buscar). A tela só mostra os ônibus depois de buscar; mexer no formulário não muda o resultado sozinho.
  const [consulta, setConsulta] = useState<{ servico: string; sentido: Sentido; ponto: Ponto }>();
  const [tick, setTick] = useState(0);                       // botão Atualizar: refaz as consultas agora
  const [atualizadoEm, setAtualizadoEm] = useState<number>();
  const [carregando, setCarregando] = useState(false);
  const [avisos, setAvisos] = useState<{ chave: string; lista: Aviso[] }>();
  const [origem, setOrigem] = useState<string | undefined>(deOnde?.nome);   // endereço escolhido (vazio quando é a localização do aparelho)
  const alvo = useRef<Partial<Sugestao> & { servico: string } | null>(null);
  const pedidoPerto = useRef(0);   // só a resposta do último pedido de "ponto mais perto pela rua" vale
  const voceRef = useRef<Posicao | undefined>(deOnde && { lat: deOnde.lat, lng: deOnde.lng });
  const sugerida = useRef(false);   // já abriu numa linha que leva ao destino: a sugestão genérica do backend não passa por cima
  const mexeu = useRef(false);      // a pessoa já escolheu a linha: a sugestão automática não troca mais
  const buscaRef = useRef("");   // o que a pessoa digitou, para o intervalo das linhas ler sem recriar o efeito
  const buscarAoCarregar = useRef(false);   // clique numa "outra linha": já busca quando os sentidos chegarem

  const falha = (e: { mensagem?: string }) => setErro(e.mensagem ?? "Algo deu errado. Tenta de novo daqui a pouco.");

  // Ponto mais perto da pessoa dentro de um sentido; guarda a distância para mostrar na tela.
  // Na hora usa a linha reta; logo em seguida o servidor responde com a distância ANDANDO pelas ruas e o ponto é corrigido
  // (em linha reta, a Urca fica "perto" do Flamengo, do outro lado da água).
  function escolherPerto(s: Sentido | undefined, linha: string): string | undefined {
    if (!s || !voceRef.current) return undefined;
    const achado = pontoMaisPerto(s.pontos, voceRef.current);
    setPerto(achado && { nome: achado.ponto.nome, metros: achado.metros });
    const vez = ++pedidoPerto.current;
    buscarPontosProximos(voceRef.current, 5000, 20, linha).then((lista) => {
      if (vez !== pedidoPerto.current) return;   // a pessoa já mudou de linha, sentido ou lugar
      const pelaRua = lista.find((x) => s.pontos.some((q) => q.stop_id === x.stop_id));
      const ponto = pelaRua && s.pontos.find((q) => q.stop_id === pelaRua.stop_id);
      if (!pelaRua || !ponto) return;
      setStopId(ponto.stop_id);
      setPerto({ nome: ponto.nome, metros: pelaRua.metros });
      setConsulta((c) => (c && c.sentido.shape_id === s.shape_id && c.ponto.stop_id !== ponto.stop_id ? { ...c, ponto } : c));
    }).catch(() => {});
    return achado?.ponto.stop_id;
  }

  useEffect(() => {
    if (!modo) return;
    buscarLinhas(modo).then(({ linhas, sugestao }) => {
      setLinhas(linhas);
      if (sugerida.current || (deOnde && paraOnde)) return;   // com destino, quem escolhe a linha é a lista de sugeridas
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
    // origem e destino não mudam enquanto a tela existe (a página remonta com outra key)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [modo]);

  useEffect(() => {
    if (!servico) return;
    buscarSentidos(servico).then((s) => {
      // Abre no ponto pedido (sugestão do backend ou clique em outra linha), no sentido que passa por ele.
      const pedido = alvo.current?.servico === servico ? alvo.current : null;
      if (pedido) alvo.current = null;   // pedido de outra linha (chegou depois) continua esperando a vez dela
      const escolhido = s.find((x) => x.shape_id === pedido?.shape_id)
        ?? s.find((x) => x.pontos.some((p) => p.stop_id === pedido?.stop_id)) ?? s[0];
      setSentidos(s);
      setShape(escolhido?.shape_id ?? "");
      const pedidoNoSentido = pedido?.stop_id && escolhido?.pontos.some((p) => p.stop_id === pedido.stop_id) ? pedido.stop_id : undefined;
      // Linha sugerida para o destino: embarca no ponto da rota calculada; nos outros casos, no ponto mais perto da pessoa.
      const daSugestao = pedido && sugerida.current ? pedidoNoSentido : undefined;
      if (daSugestao) setPerto(undefined);
      const escolhidoStop = daSugestao ?? escolherPerto(escolhido, servico) ?? pedidoNoSentido ?? escolhido?.pontos[0]?.stop_id ?? "";
      setStopId(escolhidoStop);
      const p = escolhido?.pontos.find((x) => x.stop_id === escolhidoStop);
      if (buscarAoCarregar.current && pedido && escolhido && p) { setConsulta({ servico, sentido: escolhido, ponto: p }); buscarAoCarregar.current = false; }
    }).catch(falha);
  }, [servico]);

  useEffect(() => {
    const stop = consulta?.ponto.stop_id;
    if (!stop || !modo) return;
    const atualiza = () => {
      setCarregando(true);
      return buscarChegadas(stop, modo).then((r) => { setResposta({ stopId: stop, chegadas: r.chegadas }); setErro(undefined); setAtualizadoEm(Date.now()); }).catch(falha)
        .finally(() => setCarregando(false));
    };
    atualiza();
    const id = setInterval(atualiza, ATUALIZA_MS);
    return () => clearInterval(id);
  }, [consulta, modo, tick]);

  // Avisos aprovados pela operação. O detector e a triagem só rodam no replay, então no ao vivo não há aviso (e não fingimos que há).
  useEffect(() => {
    if (!consulta || modo !== "replay") return;
    const chave = `${consulta.servico}|${consulta.ponto.stop_id}`;
    const atualiza = () => buscarAvisos(consulta.servico, consulta.ponto.stop_id).then((lista) => setAvisos({ chave, lista })).catch(() => setAvisos({ chave, lista: [] }));
    atualiza();
    const id = setInterval(atualiza, ATUALIZA_MS);
    return () => clearInterval(id);
  }, [consulta, modo, tick]);

  // Minutos que faltam, recalculados a cada segundo com o relógio simulado.
  const chegadas = useMemo(() => {
    if (!consulta || resposta?.stopId !== consulta.ponto.stop_id || agora === undefined) return undefined;
    return resposta.chegadas
      .map((c) => ({ ...c, minutos: (new Date(c.chegada_prevista).getTime() - agora) / 60_000 }))
      .filter((c) => c.minutos > -0.5);
  }, [resposta, consulta, agora]);

  const sentido = sentidos.find((s) => s.shape_id === shape);
  const ponto = sentido?.pontos.find((p) => p.stop_id === stopId);
  const temCoordenadas = !!sentido?.pontos.some((p) => p.lat !== undefined);
  const servicoR = consulta?.servico ?? "";
  const avisosDaConsulta = consulta && modo === "replay" && avisos?.chave === `${consulta.servico}|${consulta.ponto.stop_id}` ? avisos.lista : [];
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
    const id = escolherPerto(sentido, servico);
    if (id) setStopId(id);
    else setAvisoLocal("Esta linha ainda não tem as coordenadas dos pontos. Escolha o ponto na lista.");
  }

  function buscarAgora() {
    if (!servico || !sentido || !ponto) return;
    setErro(undefined);
    setConsulta({ servico, sentido, ponto });
  }

  function irParaAlvo(a: Alvo, automatico: boolean) {
    if (automatico && mexeu.current) return;
    sugerida.current = true;
    if (!automatico) mexeu.current = true;
    setErro(undefined);
    setBusca(a.servico);
    buscaRef.current = a.servico;
    if (a.servico === servico && sentidos.length) {   // mesma linha já carregada: só troca sentido e ponto
      const s = sentidos.find((x) => x.shape_id === a.shape_id) ?? sentidos[0];
      const p = s.pontos.find((x) => x.stop_id === a.stop_id) ?? s.pontos[0];
      setShape(s.shape_id); setStopId(p.stop_id); setConsulta({ servico: a.servico, sentido: s, ponto: p });
      return;
    }
    alvo.current = a;
    buscarAoCarregar.current = true;
    setServico(a.servico);
  }

  function escolherLinha(valor: string) {
    mexeu.current = true;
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
    <div>
      {deOnde && paraOnde && <LinhasSugeridas origem={deOnde} destino={paraOnde} modo={modo} onEscolher={irParaAlvo} />}
      <form className="surge mt-4 grid gap-5 sm:grid-cols-[9rem_1fr]" onSubmit={(e) => { e.preventDefault(); buscarAgora(); }}>
        <label className="min-w-0">
          <Passo n={1}>Linha</Passo>
          <input className={`${campo} font-mono text-lg`} list="linhas" value={busca} inputMode="text" autoComplete="off" placeholder="Ex.: 371"
            onChange={(e) => escolherLinha(e.target.value.trim())} />
          <datalist id="linhas">{linhas.map((l) => <option key={l} value={l} />)}</datalist>
          {busca && !linhas.includes(busca) && (
            <span role="status" className="mt-1 block text-sm text-cinza-texto">
              {linhas.length ? "Nenhum ônibus dessa linha rodando agora." : <span className="inline-flex items-center gap-2"><Girando /> Carregando as linhas</span>}
            </span>
          )}
        </label>
        <div className="grid min-w-0 gap-4">
          {sentidos.length > 0 && <SeletorSentido sentidos={sentidos} shape={shape} onEscolher={(s) => {
            setShape(s);
            const novo = sentidos.find((x) => x.shape_id === s);
            setStopId(escolherPerto(novo, servico) ?? novo?.pontos[0]?.stop_id ?? "");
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
          <Botao type="submit" variante="principal" tamanho="g" disabled={!ponto} className="w-full">
            <Search size={20} strokeWidth={1.5} aria-hidden="true" /> Buscar ônibus
          </Botao>
          {mudou && <p role="status" className="mt-2 text-sm text-atencao">Você mudou a escolha. Toque em Buscar para atualizar a previsão.</p>}
        </div>
      </form>

      {avisosDaConsulta.length > 0 && <div className="mt-6"><AvisosDaOperacao servico={servicoR} avisos={avisosDaConsulta} /></div>}

      <div id="resultado-linha" className="mt-6 scroll-mt-24">
        {consulta && <div className="mb-3 flex justify-end"><Atualizado quando={atualizadoEm} carregando={carregando} onAtualizar={() => setTick((t) => t + 1)} /></div>}
        {erro && <Mensagem tom="erro">{erro}</Mensagem>}
        {!consulta && ponto && (
          <p className="border-l-4 border-amarelo-sol py-2 pl-5 text-cinza-texto">
            Tudo pronto! Toque em <b className="text-azul-noite">Buscar ônibus</b> para ver quando o ônibus chega ao ponto <b className="text-azul-noite">{ponto.nome}</b>.
          </p>
        )}
        {consulta && !erro && chegadas === undefined && (
          <div className="animate-pulse py-2 motion-reduce:animate-none" aria-live="polite">
            <Carregando>Calculando a previsão</Carregando>
            <div className="mt-4 h-16 w-40 rounded-p bg-azul-claro" />
          </div>
        )}
        {chegadas !== undefined && pontoR && sentidoR && (
          <CartaoProximo servico={servicoR} destino={sentidoR.destino} ponto={pontoR.nome} proximos={daLinha} fala={fala} />
        )}
      </div>

      {sentidoR?.trajeto && pontoR?.lat !== undefined && pontoR.lng !== undefined && (
        <section className="surge mt-10 scroll-mt-24" aria-labelledby="titulo-mapa">
          <h2 id="titulo-mapa" className="text-lg font-semibold">Onde o ônibus está</h2>
          <p className="mb-3 text-sm text-cinza-texto">O mesmo que está escrito acima, no mapa: o seu ponto em azul, o ônibus em vermelho{voce ? ` e ${origem ? "o seu endereço" : "você"} em amarelo` : ""}.</p>
          <div className="overflow-hidden rounded-cartao"><MapaRotaCarregavel trajeto={sentidoR.trajeto} pontos={sentidoR.pontos} voce={voce}
            ponto={{ ...pontoR, lat: pontoR.lat, lng: pontoR.lng }}
            onibus={daLinha.flatMap((c) => (c.lat !== undefined && c.lng !== undefined ? [{ id_veiculo: c.id_veiculo, lat: c.lat, lng: c.lng, minutos: c.minutos }] : []))} /></div>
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
                  className={`flex min-h-14 w-full items-center justify-between gap-2 rounded-cartao px-4 py-3 text-left shadow-sm transition-colors hover:bg-azul-claro ${c.minutos <= 5 ? "bg-no-horario-fundo" : "bg-white"}`}>
                  <SeloLinha linha={c.servico} />
                  <span className="font-semibold tabular-nums">{c.minutos < 1 ? "agora" : `${Math.round(c.minutos)} min`}</span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
