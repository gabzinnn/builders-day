"use client";

import { LogOut } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { buscarAlertas, registrarDecisao } from "@/lib/api";
import { PREVIEW } from "@/lib/preview";
import { supabase } from "@/lib/supabase";
import type { Alerta } from "@/lib/tipos";
import { CartaoAlerta } from "./CartaoAlerta";

export default function Operador() {
  const router = useRouter();
  const [pronto, setPronto] = useState(PREVIEW);
  const [alertas, setAlertas] = useState<Alerta[] | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const operador = "Operador (time)";

  // Só conforto: quem barra de verdade é o guard do backend.
  useEffect(() => {
    if (PREVIEW) return;
    supabase?.auth.getSession().then(({ data }) => (data.session ? setPronto(true) : router.replace("/operador/login")));
    if (!supabase) router.replace("/operador/login");
  }, [router]);

  useEffect(() => {
    if (!pronto) return;
    buscarAlertas().then(setAlertas).catch((e) => setErro(e.mensagem ?? "Não foi possível carregar os alertas."));
  }, [pronto]);

  async function sair() {
    await supabase?.auth.signOut();
    router.push("/operador/login");
  }

  if (!pronto) return <p className="text-cinza-texto">Verificando sessão…</p>;

  return (
    <section>
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">Fila de triagem</h1>
          <p className="mt-1 max-w-prose text-cinza-texto">Cada alerta traz a evidência. Você decide se vale avisar o público. Sua decisão e seu nome ficam registrados para auditoria.</p>
        </div>
        <button type="button" onClick={sair} className="inline-flex min-h-10 items-center gap-2 rounded-p border border-linha bg-white px-4 py-2 text-sm font-medium hover:bg-nevoa focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-azul-noite">
          <LogOut size={16} strokeWidth={1.5} aria-hidden="true" /> Sair
        </button>
      </div>
      {erro && <p role="alert" className="mt-4 rounded-cartao bg-critico-fundo p-4 text-critico">{erro}</p>}
      {!alertas && !erro && <p className="mt-6 text-cinza-texto">Carregando alertas…</p>}
      {alertas?.length === 0 && <p className="mt-6 text-cinza-texto">Nenhum alerta na fila.</p>}
      <ul className="mt-6 grid gap-4">
        {alertas?.map((a) => (
          <CartaoAlerta key={a.id_evento} alerta={a} operador={operador} onDecidir={(d, t) => registrarDecisao(a.id_evento, d, t)} />
        ))}
      </ul>
    </section>
  );
}
