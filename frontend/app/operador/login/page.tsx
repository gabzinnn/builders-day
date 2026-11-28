"use client";

import { LogIn, ShieldCheck } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Botao } from "@/components/Botao";
import { Girando } from "@/components/Girando";
import { Mensagem } from "@/components/Mensagem";
import { CampoEmail, CampoSenha, PainelLogin } from "@/components/PainelLogin";
import { PREVIEW } from "@/lib/preview";
import { AVISO_SESSAO_EXPIROU, destinoAposLogin, sessaoExpirouNaUrl } from "@/lib/sessao";
import { ehOperador, supabase } from "@/lib/supabase";

export default function LoginOperador() {
  const router = useRouter();
  // Chegou aqui redirecionado do /operador ou da /prefeitura com uma conta que não é de operador.
  const [erro, setErro] = useState<string | null>(() =>
    typeof window !== "undefined" && new URLSearchParams(window.location.search).has("sem-acesso")
      ? "Essa conta não tem acesso de operador. Entre com uma conta de operador; se você é passageiro, use Minha rotina." : null);
  const [expirou] = useState(sessaoExpirouNaUrl);   // veio de uma sessão vencida (?expirou=1)
  const [enviando, setEnviando] = useState(false);
  const destino = () => destinoAposLogin("/operador");   // volta para a página de onde a sessão expirou (só caminho interno)

  async function entrar(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setErro(null);
    if (PREVIEW) return router.push(destino());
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
    router.push(destino());
  }

  return (
    <PainelLogin
      area="Área do operador"
      selo={<><ShieldCheck size={16} strokeWidth={1.5} aria-hidden="true" className="text-amarelo-sol" /> Área do operador</>}
      titulo="Entre para lançar o que houve com o ônibus"
      descricao="Aqui você tira um ônibus de circulação e diz o motivo, e decide o que vale avisar ao passageiro."
      itens={["O motivo que você escreve chega ao passageiro, com o atraso estimado.", "Cada alerta chega com a evidência e o parecer da IA.", "Sua conta é criada pela Prefeitura; cada decisão fica registrada."]}>
      <form onSubmit={entrar} className="grid gap-5" noValidate={PREVIEW}>
        <div>
          <h2 className="text-xl font-semibold">Entrar</h2>
          <p className="mt-1 text-sm text-cinza-texto">Use o e-mail e a senha que a Prefeitura cadastrou para você.</p>
        </div>
        <CampoEmail />
        <CampoSenha />
        {expirou && !erro && <Mensagem tom="atencao" compacta>{AVISO_SESSAO_EXPIROU}</Mensagem>}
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
