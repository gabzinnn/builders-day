"use client";

import Image from "next/image";
import { useRouter } from "next/navigation";
import { useState } from "react";
import simbolo from "../../../identidade/logo/simbolo-negativo.svg";
import { PREVIEW } from "@/lib/preview";
import { supabase } from "@/lib/supabase";

const campo = "min-h-12 rounded-p border border-linha bg-white px-3 text-base text-azul-noite focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-azul-noite";

export default function LoginOperador() {
  const router = useRouter();
  const [erro, setErro] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function entrar(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setErro(null);
    if (PREVIEW) return router.push("/operador");
    if (!supabase) return setErro("O login ainda não está configurado neste ambiente.");
    const dados = new FormData(e.currentTarget);
    setEnviando(true);
    const { error } = await supabase.auth.signInWithPassword({ email: String(dados.get("email")), password: String(dados.get("senha")) });
    setEnviando(false);
    if (error) return setErro("E-mail ou senha incorretos.");
    router.push("/operador");
  }

  return (
    <section className="mx-auto grid max-w-3xl overflow-hidden rounded-cartao border border-linha bg-white md:grid-cols-[1fr_1.1fr]">
      <div className="flex flex-col items-center justify-center gap-4 bg-azul-rio p-8 text-center text-white">
        <Image src={simbolo} alt="" width={96} height={96} />
        <h1 className="text-2xl font-semibold">Área do operador</h1>
        <p className="text-sm text-azul-claro">Aqui você decide o que vale avisar ao passageiro. Cada decisão fica registrada.</p>
      </div>
      <form onSubmit={entrar} className="flex flex-col gap-4 p-8" noValidate={PREVIEW}>
        <label className="flex flex-col gap-1 text-sm font-medium">
          E-mail
          <input name="email" type="email" autoComplete="username" required={!PREVIEW} className={campo} />
        </label>
        <label className="flex flex-col gap-1 text-sm font-medium">
          Senha
          <input name="senha" type="password" autoComplete="current-password" required={!PREVIEW} className={campo} />
        </label>
        {erro && <p role="alert" className="rounded-p bg-critico-fundo p-3 text-sm text-critico">{erro}</p>}
        <button type="submit" disabled={enviando} className="min-h-10 rounded-p bg-azul-rio px-4 py-2 font-medium text-white hover:bg-azul-noite focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-azul-noite">
          {enviando ? "Entrando…" : PREVIEW ? "Entrar (pré-visualização)" : "Entrar"}
        </button>
        <p className="text-xs text-cinza-texto">O seu nome e a sua decisão ficam registrados para auditoria.</p>
      </form>
    </section>
  );
}
