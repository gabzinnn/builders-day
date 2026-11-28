"use client";

import { Landmark, LogIn, ShieldCheck } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Botao } from "@/components/Botao";
import { Girando } from "@/components/Girando";
import { Mensagem } from "@/components/Mensagem";
import { CampoEmail, CampoSenha, PainelLogin } from "@/components/PainelLogin";
import { PREVIEW } from "@/lib/preview";
import { ehOperador, supabase } from "@/lib/supabase";

export default function LoginOperador() {
  const router = useRouter();
  // Chegou aqui redirecionado do /operador ou da /prefeitura com uma conta que não é de operador.
  const [erro, setErro] = useState<string | null>(() =>
    typeof window !== "undefined" && new URLSearchParams(window.location.search).has("sem-acesso")
      ? "Essa conta não tem acesso de operador. Entre com uma conta de operador; se você é passageiro, use Minha rotina." : null);
  const [enviando, setEnviando] = useState(false);
  // Vindo da Área da Prefeitura (?area=prefeitura): o mesmo login de operador, mas com o nome e o destino certos.
  const [prefeitura] = useState(() => typeof window !== "undefined" && new URLSearchParams(window.location.search).get("area") === "prefeitura");
  const destino = prefeitura ? "/prefeitura" : "/operador";

  async function entrar(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setErro(null);
    if (PREVIEW) return router.push(destino);
    if (!supabase) return setErro("O login ainda não está configurado neste ambiente.");
    const dados = new FormData(e.currentTarget);
    setEnviando(true);
    const { data, error } = await supabase.auth.signInWithPassword({ email: String(dados.get("email")), password: String(dados.get("senha")) });
    setEnviando(false);
    if (error) return setErro("E-mail ou senha incorretos.");
    if (!ehOperador(data.user)) {   // conta de passageiro: não entra na área do operador
      await supabase.auth.signOut();
      return setErro("Essa conta não tem acesso de operador. Se você é passageiro, entre em Minha rotina.");
    }
    router.push(destino);
  }

  return (
    <PainelLogin
      {...(prefeitura ? {
        area: "Área da Prefeitura",
        selo: <><Landmark size={16} strokeWidth={1.5} aria-hidden="true" className="text-amarelo-sol" /> Área da Prefeitura</>,
        titulo: "Entre para ver a operação",
        descricao: "Ocorrências, decisões da IA e das pessoas, e um chat que responde com os dados.",
        itens: ["Visão geral e ocorrências do dia, por linha.", "Auditoria de cada decisão da IA e do operador.", "Pergunte aos dados e receba a resposta com a fonte."],
      } : {
        area: "Área do operador",
        selo: <><ShieldCheck size={16} strokeWidth={1.5} aria-hidden="true" className="text-amarelo-sol" /> Área do operador</>,
        titulo: "Entre para triar os alertas",
        descricao: "Aqui você decide o que vale avisar ao passageiro.",
        itens: ["Cada alerta chega com a evidência e o parecer da IA.", "Um segundo modelo revisa e pode discordar.", "Você aceita, ajusta ou rejeita, e a decisão fica registrada."],
      })}>
      <form onSubmit={entrar} className="grid gap-5" noValidate={PREVIEW}>
        <div>
          <h2 className="text-xl font-semibold">Entrar</h2>
          <p className="mt-1 text-sm text-cinza-texto">Use o e-mail e a senha de operador que o time recebeu.</p>
        </div>
        <CampoEmail />
        <CampoSenha />
        {erro && <Mensagem tom="erro" compacta>{erro}</Mensagem>}
        <Botao type="submit" variante="principal" tamanho="m" disabled={enviando}>
          {enviando ? <Girando /> : <LogIn size={18} strokeWidth={1.5} aria-hidden="true" />}
          {PREVIEW ? "Entrar (pré-visualização)" : "Entrar"}
        </Botao>
        <p className="text-xs text-cinza-texto">O seu nome e a sua decisão ficam registrados para auditoria.</p>
      </form>
    </PainelLogin>
  );
}
