"use client";

import { ClipboardCheck, LogOut } from "lucide-react";
import { Carregando } from "@/components/Girando";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";
import { Atualizado } from "@/components/Atualizado";
import { Botao } from "@/components/Botao";
import { CabecalhoDaTela } from "@/components/CabecalhoDaTela";
import { Mensagem } from "@/components/Mensagem";
import { RelogioSimulado } from "@/components/RelogioSimulado";
import { Segmentado } from "@/components/Segmentado";
import { baixarEntrega, buscarAlertas, buscarCaos, buscarConcordancia, buscarEstado, provocarCaos, registrarDecisao } from "@/lib/api";
import { useRelogioSimulado } from "@/lib/relogio";
import { PREVIEW } from "@/lib/preview";
import { exigirSessao, marcarSaidaVoluntaria } from "@/lib/sessao";
import { ehOperador, SEM_ACESSO, supabase } from "@/lib/supabase";
import type { Alerta, CasoCaos, Concordancia, Decisao, DecisaoRegistrada } from "@/lib/tipos";
import { CartaoAlerta } from "./CartaoAlerta";
import { PainelCaos } from "./PainelCaos";
import { PainelEntregas } from "./PainelEntregas";

const ATUALIZA_MS = 30_000;
type Filtro = "pendentes" | "decididos" | "todos";
const FILTROS: readonly { id: Filtro; nome: string }[] = [{ id: "pendentes", nome: "Para decidir" }, { id: "decididos", nome: "Decididos" }, { id: "todos", nome: "Todos" }];

export default function Operador() {
  const router = useRouter();
  const [pronto, setPronto] = useState(PREVIEW);
  const [alertas, setAlertas] = useState<Alerta[] | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [filtro, setFiltro] = useState<Filtro>("pendentes");
  // Decisões que acabaram de ser registradas aqui: aparecem na hora, até a próxima atualização trazer a versão do servidor.
  const [locais, setLocais] = useState<Record<string, DecisaoRegistrada>>({});

  // Só conforto: quem barra de verdade é o guard do backend.
  useEffect(() => {
    if (PREVIEW) return;
    exigirSessao().then((sessao) => {   // sem sessão: vai ao login com o aviso e a volta (lib/sessao.ts)
      if (!sessao) return;
      if (!ehOperador(sessao.user)) router.replace(SEM_ACESSO);   // passageiro logado não vê a fila
      else setPronto(true);
    });
  }, [router]);

  // O detector e a triagem rodam no replay: o horário simulado fica visível no topo, como na tela do passageiro (regra do evento).
  const [horarioReplay, setHorarioReplay] = useState<string>();
  const agora = useRelogioSimulado(horarioReplay);
  useEffect(() => {
    const atualiza = () => buscarEstado().then((e) => setHorarioReplay(e.modos.replay?.horario)).catch(() => {});
    atualiza();
    const id = setInterval(atualiza, ATUALIZA_MS);
    return () => clearInterval(id);
  }, []);

  const [ativosCaos, setAtivosCaos] = useState<CasoCaos[]>([]);
  const [concordancia, setConcordancia] = useState<Concordancia | null>(null);
  const [erroConcordancia, setErroConcordancia] = useState<string | null>(null);
  const [semReplay, setSemReplay] = useState(false);   // o servidor respondeu 503: sem replay não há caos
  const [atualizadoEm, setAtualizadoEm] = useState<number>();
  const [carregando, setCarregando] = useState(false);

  const carregar = useCallback(() => {
    return buscarAlertas().then((a) => { setAlertas(a); setErro(null); setAtualizadoEm(Date.now()); })
      .catch((e) => setErro(e.mensagem ?? "Não foi possível carregar os alertas.")).finally(() => setCarregando(false));
  }, []);

  useEffect(() => {
    if (!pronto) return;
    carregar();
    const id = setInterval(carregar, ATUALIZA_MS); // o detector e a triagem trazem alertas novos o tempo todo
    return () => clearInterval(id);
  }, [pronto, carregar]);

  const carregarConcordancia = useCallback(() => {
    return buscarConcordancia().then((c) => { setConcordancia(c); setErroConcordancia(null); })
      .catch((e) => setErroConcordancia(e.mensagem ?? "Não foi possível carregar a concordância agora."));
  }, []);

  useEffect(() => {
    if (!pronto) return;
    carregarConcordancia();
    const id = setInterval(carregarConcordancia, ATUALIZA_MS);   // as decisões de outras pessoas também mudam o quadro
    return () => clearInterval(id);
  }, [pronto, carregarConcordancia]);

  // Casos de caos já ativos (de outro operador, ou de antes de recarregar a página).
  useEffect(() => {
    if (!pronto) return;
    buscarCaos().then(setAtivosCaos).catch(() => { /* o painel continua; o erro aparece quando a pessoa tentar provocar */ });
  }, [pronto]);

  async function provocar(servico: string, motivo: string, acao: "remover" | "atraso", onde: "replay" | "aovivo"): Promise<CasoCaos> {
    try {
      const caso = await provocarCaos(servico, motivo, acao, onde);
      setAtivosCaos((a) => [caso, ...a.filter((x) => !(x.servico === caso.servico && x.inicio === caso.inicio))]);
      setCarregando(true);
      carregar();   // a fila é atualizada de 30 em 30 s; já puxa uma vez agora
      return caso;
    } catch (e) {
      if ((e as { status?: number }).status === 503) setSemReplay(true);
      throw e;
    }
  }

  async function decidir(a: Alerta, d: Decisao, texto: string) {
    await registrarDecisao(a.id_evento, d, texto);
    setLocais((l) => ({ ...l, [a.id_evento]: { decisao_humana: d, operador: "você", decidido_em: new Date().toISOString(), texto_final: d === "aceitou" ? a.triagem?.texto_sugerido ?? "" : texto } }));
    if (!PREVIEW) { carregar(); carregarConcordancia(); }   // a decisão que acabou de entrar muda a concordância
  }

  const lista = useMemo(() => (alertas ?? []).map((a) => ({ ...a, decisao: a.decisao ?? locais[a.id_evento] ?? null })), [alertas, locais]);
  const pendentes = lista.filter((a) => !a.decisao);
  const olhar = pendentes.filter((a) => a.precisa_olho_humano).length;
  const visiveis = filtro === "todos" ? lista : filtro === "pendentes" ? pendentes : lista.filter((a) => a.decisao);

  async function sair() {
    marcarSaidaVoluntaria();
    await supabase?.auth.signOut();
    router.push("/operador/login");
  }

  if (!pronto) return <Carregando>Verificando a sessão</Carregando>;

  return (
    <section>
      <CabecalhoDaTela
        selo={<><ClipboardCheck size={16} strokeWidth={1.5} aria-hidden="true" /> Área do operador</>}
        titulo="Fila de triagem"
        descricao="Cada alerta traz a evidência. Você decide se vale avisar o público. Sua decisão e seu nome ficam registrados para auditoria.">
        <RelogioSimulado ms={agora} modo={horarioReplay ? "replay" : undefined} escuro />
        <Botao onClick={sair} className="ml-auto"><LogOut size={16} strokeWidth={1.5} aria-hidden="true" /> Sair</Botao>
      </CabecalhoDaTela>

      {alertas && (
        <p className="mt-4 text-sm text-cinza-texto" aria-live="polite">
          <b className="text-azul-noite">{pendentes.length}</b> para decidir{olhar > 0 && <>, <b className="text-atencao">{olhar} precisam do seu olhar</b></>} · {lista.length - pendentes.length} já decididos
        </p>
      )}
      <div className="mt-6 grid items-start gap-4 lg:grid-cols-2">
        <PainelCaos ativos={ativosCaos} semReplay={semReplay} onProvocar={provocar} />
        <PainelEntregas concordancia={concordancia} erroConcordancia={erroConcordancia} onBaixar={baixarEntrega} />
      </div>

      <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
        <Segmentado rotulo="Filtrar alertas" opcoes={FILTROS} valor={filtro} onMudar={setFiltro} />
        <Atualizado quando={atualizadoEm} carregando={carregando} onAtualizar={() => { setCarregando(true); carregar(); }} />
      </div>

      {erro && <Mensagem tom="erro" className="mt-4">{erro}</Mensagem>}
      {!alertas && !erro && <Carregando className="mt-6">Carregando os alertas</Carregando>}
      {alertas && visiveis.length === 0 && (
        <p className="mt-6 rounded-cartao border border-dashed border-azul-ceu bg-white p-6 text-center text-cinza-texto">
          {filtro === "pendentes" ? "Nada para decidir agora. Quando o detector achar algo, aparece aqui." : "Nenhum alerta nesta lista."}
        </p>
      )}
      <ul className="mt-4 grid gap-4">
        {visiveis.map((a) => <CartaoAlerta key={a.id_evento} alerta={a} onDecidir={(d, t) => decidir(a, d, t)} />)}
      </ul>
    </section>
  );
}
