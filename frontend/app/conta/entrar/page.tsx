"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { supabase } from "@/lib/supabase";

const campo = "min-h-12 rounded-p border border-linha bg-white px-3 text-base text-azul-noite focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-azul-noite";

// Entrar ou criar a conta (opcional) do passageiro. O e-mail e a senha ficam só no Supabase Auth.
export default function EntrarConta() {
  const router = useRouter();
  const [criar, setCriar] = useState(false);
  const [erro, setErro] = useState<string>();
  const [aviso, setAviso] = useState<string>();
  const [enviando, setEnviando] = useState(false);

  async function enviar(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setErro(undefined); setAviso(undefined);
    if (!supabase) return setErro("As contas ainda não estão configuradas neste ambiente.");
    const dados = new FormData(e.currentTarget);
    const email = String(dados.get("email")), password = String(dados.get("senha"));
    if (criar && password.length < 8) return setErro("Use uma senha com pelo menos 8 caracteres.");
    setEnviando(true);
    const { data, error } = criar ? await supabase.auth.signUp({ email, password }) : await supabase.auth.signInWithPassword({ email, password });
    setEnviando(false);
    if (error) return setErro(criar ? "Não foi possível criar a conta. Confira o e-mail ou tente outra senha." : "E-mail ou senha incorretos.");
    if (criar && !data.session) return setAviso("Conta criada. Confira o seu e-mail e clique no link de confirmação para entrar.");
    router.push("/conta");
  }

  return (
    <section className="mx-auto max-w-md rounded-cartao border border-linha bg-white p-6 sm:p-8">
      <h1 className="text-2xl font-semibold">{criar ? "Criar minha conta" : "Entrar na minha conta"}</h1>
      <p className="mt-2 text-cinza-texto">
        A conta é opcional. Ela serve para salvar os trajetos do seu dia a dia e saber a hora de sair de casa.
        Sem conta, você usa tudo do mesmo jeito.
      </p>
      <div role="tablist" aria-label="Entrar ou criar conta" className="mt-5 grid grid-cols-2 gap-1 rounded-p bg-nevoa p-1">
        {[["Entrar", false], ["Criar conta", true]].map(([rotulo, valor]) => (
          <button key={String(valor)} type="button" role="tab" aria-selected={criar === valor} onClick={() => { setCriar(valor as boolean); setErro(undefined); setAviso(undefined); }}
            className={`min-h-10 rounded-p px-3 text-sm font-medium focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-azul-noite ${criar === valor ? "bg-white shadow-sm" : "text-cinza-texto"}`}>
            {rotulo as string}
          </button>
        ))}
      </div>
      <form onSubmit={enviar} className="mt-5 flex flex-col gap-4">
        <label className="flex flex-col gap-1 text-sm font-medium">
          E-mail
          <input name="email" type="email" autoComplete="email" required className={campo} />
        </label>
        <label className="flex flex-col gap-1 text-sm font-medium">
          Senha{criar && <span className="font-normal text-cinza-texto"> (pelo menos 8 caracteres)</span>}
          <input name="senha" type="password" autoComplete={criar ? "new-password" : "current-password"} required minLength={criar ? 8 : undefined} className={campo} />
        </label>
        {erro && <p role="alert" className="rounded-p bg-critico-fundo p-3 text-sm text-critico">{erro}</p>}
        {aviso && <p role="status" className="rounded-p bg-azul-claro p-3 text-sm">{aviso}</p>}
        <button type="submit" disabled={enviando} className="min-h-12 rounded-p bg-azul-rio px-4 py-2 font-medium text-white hover:bg-azul-noite disabled:opacity-60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-azul-noite">
          {enviando ? "Enviando…" : criar ? "Criar conta" : "Entrar"}
        </button>
      </form>
      <p className="mt-4 text-xs text-cinza-texto">
        O e-mail e a senha ficam só no serviço de login (Supabase). No nosso banco guardamos apenas o que você salvar, depois de concordar,
        e você pode apagar tudo quando quiser. <Link href="/" className="underline">Voltar sem conta</Link>
      </p>
    </section>
  );
}
