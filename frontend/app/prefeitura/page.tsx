"use client";

import { Landmark, LogIn } from "lucide-react";
import { Carregando } from "@/components/Girando";
import Link from "next/link";
import { useEffect, useState } from "react";
import { CabecalhoDaTela } from "@/components/CabecalhoDaTela";
import { Mensagem } from "@/components/Mensagem";
import { RelogioSimulado } from "@/components/RelogioSimulado";
import { buscarEstado } from "@/lib/api";
import { PREVIEW } from "@/lib/preview";
import { useRelogioSimulado } from "@/lib/relogio";
import { exigirSessao } from "@/lib/sessao";
import { ehPrefeitura, SEM_ACESSO_PREFEITURA, supabase } from "@/lib/supabase";
import { Chat } from "./Chat";
import { Operadores } from "./Operadores";
import { Auditoria, Boletim, Incidentes, Ocorrencias, Recomendacoes, SaudeDados, VisaoGeral } from "./Paineis";

const ABAS = [
  { id: "chat", nome: "Pergunte aos dados" }, { id: "visao", nome: "Visão geral" }, { id: "ocorrencias", nome: "Ocorrências" },
  { id: "incidentes", nome: "Incidentes" }, { id: "recomendacoes", nome: "Recomendações" }, { id: "auditoria", nome: "Auditoria" },
  { id: "saude", nome: "Saúde dos dados" }, { id: "boletim", nome: "Boletim" }, { id: "operadores", nome: "Operadores" },
] as const;
type Aba = (typeof ABAS)[number]["id"];

// Área da Prefeitura: login próprio (papel "prefeitura", não é operador). Quem barra de verdade é o guard do backend (401/403).
export default function Prefeitura() {
  const [sessao, setSessao] = useState<boolean | undefined>(PREVIEW ? true : supabase ? undefined : false);
  // Links do chat abrem uma aba: ?aba=ocorrencias&linha=371. As abas só aparecem depois da sessão, então ler a URL aqui não quebra a hidratação.
  const busca = () => new URLSearchParams(typeof window === "undefined" ? "" : window.location.search);
  const [aba, setAba] = useState<Aba>(() => (ABAS.find((x) => x.id === busca().get("aba"))?.id ?? "chat"));
  const [linha] = useState(() => busca().get("linha") ?? "");
  const [horario, setHorario] = useState<string>();
  const agora = useRelogioSimulado(horario);

  useEffect(() => {
    exigirSessao().then((s) => {   // sem sessão: vai ao login com o aviso e a volta (lib/sessao.ts)
      if (!s) return;
      if (!ehPrefeitura(s.user)) return window.location.replace(SEM_ACESSO_PREFEITURA);   // operador ou passageiro: sem acesso
      setSessao(true);
    });
    buscarEstado().then((e) => setHorario(e.modos.replay?.horario)).catch(() => {});
  }, []);

  return (
    <div className="grid gap-6">
      <CabecalhoDaTela
        selo={<><Landmark size={16} strokeWidth={1.5} aria-hidden="true" /> Área da Prefeitura</>}
        titulo="O que aconteceu na operação"
        descricao="Ocorrências, decisões da IA e das pessoas, e um chat que responde com os dados.">
        <RelogioSimulado ms={agora} modo={horario ? "replay" : undefined} escuro />
        <span className="text-sm text-azul-claro">Os eventos vêm do replay de um sábado gravado.</span>
      </CabecalhoDaTela>

      {sessao === undefined && <Carregando>Verificando a sua sessão</Carregando>}
      {sessao === false && (
        <Mensagem tom="info" titulo="Entre com a conta da Prefeitura para ver esta área.">
          <Link href="/prefeitura/login" className="mt-2 inline-flex min-h-10 items-center gap-2 rounded-p bg-azul-rio px-4 py-2 font-semibold text-white hover:bg-azul-noite">
            <LogIn size={16} strokeWidth={1.5} aria-hidden="true" /> Entrar
          </Link>
        </Mensagem>
      )}
      {sessao && (
        <>
          <nav aria-label="Seções da Área da Prefeitura" className="-mx-1 overflow-x-auto">
            <ul className="flex min-w-max gap-1 px-1">
              {ABAS.map((a) => (
                <li key={a.id}>
                  <button type="button" aria-current={aba === a.id ? "page" : undefined} onClick={() => setAba(a.id)}
                    className={`min-h-10 border-b-2 px-3 text-sm ${aba === a.id ? "border-azul-rio font-semibold text-azul-rio" : "border-transparent text-cinza-texto hover:text-azul-noite"}`}>
                    {a.nome}
                  </button>
                </li>
              ))}
            </ul>
          </nav>
          {aba === "chat" && <Chat />}
          {aba === "visao" && <VisaoGeral />}
          {aba === "ocorrencias" && <Ocorrencias linhaInicial={linha} />}
          {aba === "incidentes" && <Incidentes />}
          {aba === "recomendacoes" && <Recomendacoes />}
          {aba === "auditoria" && <Auditoria />}
          {aba === "saude" && <SaudeDados />}
          {aba === "boletim" && <Boletim />}
          {aba === "operadores" && <Operadores />}
        </>
      )}
    </div>
  );
}
