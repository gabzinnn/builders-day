"use client";

import { LogIn, ShieldCheck } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Botao } from "@/components/Botao";
import { Mensagem } from "@/components/Mensagem";
import { CampoEmail, CampoSenha, PainelLogin } from "@/components/PainelLogin";
import { PREVIEW } from "@/lib/preview";
import { supabase } from "@/lib/supabase";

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
    <PainelLogin
      selo={<><ShieldCheck size={16} strokeWidth={1.5} aria-hidden="true" className="text-amarelo-sol" /> Área do operador</>}
      titulo="Entre para triar os alertas"
      descricao="Aqui você decide o que vale avisar ao passageiro."
      itens={["Cada alerta chega com a evidência e o parecer da IA.", "Um segundo modelo revisa e pode discordar.", "Você aceita, ajusta ou rejeita, e a decisão fica registrada."]}>
      <form onSubmit={entrar} className="grid gap-5" noValidate={PREVIEW}>
        <div>
          <h2 className="text-xl font-semibold">Entrar</h2>
          <p className="mt-1 text-sm text-cinza-texto">Use o e-mail e a senha de operador que o time recebeu.</p>
        </div>
        <CampoEmail />
        <CampoSenha />
        {erro && <Mensagem tom="erro" compacta>{erro}</Mensagem>}
        <Botao type="submit" variante="principal" tamanho="m" disabled={enviando}>
          <LogIn size={18} strokeWidth={1.5} aria-hidden="true" />
          {enviando ? "Entrando…" : PREVIEW ? "Entrar (pré-visualização)" : "Entrar"}
        </Botao>
        <p className="text-xs text-cinza-texto">O seu nome e a sua decisão ficam registrados para auditoria.</p>
      </form>
    </PainelLogin>
  );
}
