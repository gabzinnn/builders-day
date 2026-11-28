"use client";

import { Landmark, LogIn } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Botao } from "@/components/Botao";
import { Girando } from "@/components/Girando";
import { Mensagem } from "@/components/Mensagem";
import { CampoEmail, CampoSenha, PainelLogin } from "@/components/PainelLogin";
import { PREVIEW } from "@/lib/preview";
import { AVISO_SESSAO_EXPIROU, destinoAposLogin, sessaoExpirouNaUrl } from "@/lib/sessao";
import { ehPrefeitura, supabase } from "@/lib/supabase";

export default function LoginPrefeitura() {
  const router = useRouter();
  // Chegou aqui redirecionado da /prefeitura com uma conta que não é da Prefeitura.
  const [erro, setErro] = useState<string | null>(() =>
    typeof window !== "undefined" && new URLSearchParams(window.location.search).has("sem-acesso")
      ? "Essa conta não é da Prefeitura. Operadores entram na Área do operador; passageiros, em Minha rotina." : null);
  const [expirou] = useState(sessaoExpirouNaUrl);   // veio de uma sessão vencida (?expirou=1)
  const [enviando, setEnviando] = useState(false);
  const destino = () => destinoAposLogin("/prefeitura");   // volta para a página de onde a sessão expirou (só caminho interno)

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
    if (!ehPrefeitura(data.user)) {   // operador ou passageiro: não entra na área da Prefeitura
      await supabase.auth.signOut();
      return setErro("Essa conta não é da Prefeitura. Operadores entram na Área do operador; passageiros, em Minha rotina.");
    }
    router.push(destino());
  }

  return (
    <PainelLogin
      area="Área da Prefeitura"
      selo={<><Landmark size={16} strokeWidth={1.5} aria-hidden="true" className="text-amarelo-sol" /> Área da Prefeitura</>}
      titulo="Entre para ver a operação"
      descricao="Visão geral da cidade, relatórios e o cadastro dos operadores."
      itens={["Visão geral, ocorrências e incidentes, por linha.", "Auditoria de cada decisão da IA e do operador.", "Só a Prefeitura cria as contas de operador."]}>
      <form onSubmit={entrar} className="grid gap-5" noValidate={PREVIEW}>
        <div>
          <h2 className="text-xl font-semibold">Entrar</h2>
          <p className="mt-1 text-sm text-cinza-texto">Use o e-mail e a senha da conta da Prefeitura.</p>
        </div>
        <CampoEmail />
        <CampoSenha />
        {expirou && !erro && <Mensagem tom="atencao" compacta>{AVISO_SESSAO_EXPIROU}</Mensagem>}
        {erro && <Mensagem tom="erro" compacta>{erro}</Mensagem>}
        <Botao type="submit" variante="principal" tamanho="m" disabled={enviando}>
          {enviando ? <Girando /> : <LogIn size={18} strokeWidth={1.5} aria-hidden="true" />}
          {PREVIEW ? "Entrar (pré-visualização)" : "Entrar"}
        </Botao>
        <p className="text-xs text-cinza-texto">Cada acesso fica registrado para auditoria.</p>
      </form>
    </PainelLogin>
  );
}
