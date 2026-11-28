"use client";

import { CalendarClock, IdCard, LogIn, User, UserPlus } from "lucide-react";
import { Girando } from "@/components/Girando";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Botao } from "@/components/Botao";
import { Mensagem } from "@/components/Mensagem";
import { CampoEmail, CampoLogin, CampoSenha, PainelLogin } from "@/components/PainelLogin";
import { Segmentado } from "@/components/Segmentado";
import { AVISO_SESSAO_EXPIROU, destinoAposLogin, sessaoExpirouNaUrl } from "@/lib/sessao";
import { supabase } from "@/lib/supabase";
import { erroCpf, erroEmail, erroNome, erroSenha, formatarCpf, limparNome, soDigitos } from "@/lib/validar";

type Campos = { nome: string; cpf: string; email: string; senha: string };
type Erros = Partial<Record<keyof Campos, string>>;

// O motivo real que o Supabase Auth devolve, em português (antes a tela dizia só "não foi possível").
function motivo(mensagem: string, criar: boolean): string {
  const m = mensagem.toLowerCase();
  const original = ` (resposta do serviço de login: "${mensagem.slice(0, 160)}")`;   // ajuda quem for investigar
  if (m.includes("already registered") || m.includes("already been registered")) return "Esse e-mail já tem conta. Toque em Entrar.";
  if (m.includes("database error")) return "O cadastro foi recusado: confira o nome e o CPF. Se estiverem certos, esse CPF já tem conta.";
  if (m.includes("signup") && (m.includes("disabled") || m.includes("not allowed"))) return "O cadastro de novas contas está desligado no servidor agora." + original;
  if (m.includes("provider") && m.includes("disabled")) return "O login por e-mail está desligado no servidor agora." + original;
  if (m.includes("sending confirmation") || m.includes("confirmation email")) return "Não conseguimos mandar o e-mail de confirmação agora." + original;
  if (m.includes("rate limit")) return "Muitas tentativas seguidas. Espere alguns minutos e tente de novo.";
  if (m.includes("email not confirmed")) return "Confirme o seu e-mail antes de entrar: procure o link na sua caixa de entrada.";
  if (m.includes("invalid login credentials")) return "E-mail ou senha incorretos.";
  if (m.includes("password")) return "A senha não foi aceita. Use pelo menos 8 caracteres, com letras e números." + original;
  if (m.includes("email")) return "O serviço de login recusou esse e-mail." + original;
  return (criar ? "Não foi possível criar a conta agora." : "Não foi possível entrar agora.") + original;
}

// Entrar ou criar a conta (opcional) do passageiro. E-mail, senha, nome e CPF ficam só no Supabase Auth.
export default function EntrarConta() {
  const router = useRouter();
  const [criar, setCriar] = useState(false);
  const [campos, setCampos] = useState<Campos>({ nome: "", cpf: "", email: "", senha: "" });
  const [erros, setErros] = useState<Erros>({});
  const [erro, setErro] = useState<string>();
  const [aviso, setAviso] = useState<string>();
  const [expirou] = useState(sessaoExpirouNaUrl);   // veio de uma sessão vencida (?expirou=1)
  const [enviando, setEnviando] = useState(false);

  const conferir = (c: Campos): Erros => ({
    ...(criar ? { nome: erroNome(c.nome), cpf: erroCpf(c.cpf) } : {}),
    email: erroEmail(c.email), senha: erroSenha(c.senha, criar),
  });

  function mudar(campo: keyof Campos, valor: string) {
    const c = { ...campos, [campo]: campo === "cpf" ? formatarCpf(valor) : valor };
    setCampos(c);
    if (erros[campo]) setErros({ ...erros, [campo]: conferir(c)[campo] });   // o erro some assim que a pessoa corrige
  }

  const aoSair = (campo: keyof Campos) => () => { if (campos[campo]) setErros({ ...erros, [campo]: conferir(campos)[campo] }); };

  async function enviar(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setErro(undefined); setAviso(undefined);
    const achados = conferir(campos);
    setErros(achados);
    if (Object.values(achados).some(Boolean)) return;
    if (!supabase) return setErro("As contas ainda não estão configuradas neste ambiente.");
    setEnviando(true);
    const email = campos.email.trim(), password = campos.senha;
    const { data, error } = criar
      ? await supabase.auth.signUp({ email, password, options: { emailRedirectTo: `${window.location.origin}/conta/`, data: { nome: limparNome(campos.nome), cpf: soDigitos(campos.cpf) } } })
      : await supabase.auth.signInWithPassword({ email, password });
    setEnviando(false);
    if (error) return setErro(motivo(error.message, criar));
    if (criar && !data.session) return setAviso("Conta criada. Confira o seu e-mail e clique no link de confirmação para entrar.");
    router.push(destinoAposLogin("/conta"));   // volta para a página de onde a sessão expirou (só caminho interno)
  }

  function trocar(novo: boolean) { setCriar(novo); setErros({}); setErro(undefined); setAviso(undefined); }

  return (
    <PainelLogin
      area="Minha rotina"
      selo={<><CalendarClock size={16} strokeWidth={1.5} aria-hidden="true" className="text-amarelo-sol" /> Minha rotina</>}
      titulo="Nunca mais perca o ônibus"
      descricao="A conta é opcional: o resto do No Ponto funciona sem login."
      itens={["Anote os ônibus que você pega: dia, hora, linha e ponto.", "Veja na hora em quantos minutos sair de casa.", "Receba um e-mail quando faltar 5 e 3 minutos para sair."]}>
      <form onSubmit={enviar} noValidate className="grid gap-4">
        <Segmentado rotulo="Entrar ou criar conta" valor={criar ? "criar" : "entrar"} onMudar={(v) => trocar(v === "criar")}
          opcoes={[{ id: "entrar", nome: "Entrar" }, { id: "criar", nome: "Criar conta" }] as const} />
        <div>
          <h2 className="text-xl font-semibold">{criar ? "Criar a sua conta" : "Entrar na sua conta"}</h2>
          <p className="mt-1 text-sm text-cinza-texto">{criar ? "Os avisos vão para o e-mail que você colocar aqui." : "Com o e-mail e a senha da sua conta."}</p>
        </div>
        {criar && (
          <>
            <CampoLogin rotulo="Nome completo" Icone={User} name="nome" autoComplete="name" maxLength={80} placeholder="Ex.: Maria da Silva"
              value={campos.nome} onChange={(e) => mudar("nome", e.target.value)} onBlur={aoSair("nome")} erro={erros.nome} />
            <CampoLogin rotulo="CPF" Icone={IdCard} name="cpf" inputMode="numeric" autoComplete="off" maxLength={14} placeholder="000.000.000-00"
              value={campos.cpf} onChange={(e) => mudar("cpf", e.target.value)} onBlur={aoSair("cpf")} erro={erros.cpf}
              dica="Conferimos os dígitos do CPF. Ele fica só no login e aparece mascarado na tela." className="font-mono" />
          </>
        )}
        <CampoEmail value={campos.email} onChange={(e) => mudar("email", e.target.value)} onBlur={aoSair("email")} erro={erros.email} />
        <CampoSenha nova={criar} value={campos.senha} onChange={(e) => mudar("senha", e.target.value)} onBlur={aoSair("senha")} erro={erros.senha} />
        <div aria-live="polite" className="empty:hidden">
          {expirou && !erro && <Mensagem tom="atencao" compacta>{AVISO_SESSAO_EXPIROU}</Mensagem>}
          {erro && <Mensagem tom="erro" compacta>{erro}</Mensagem>}
          {aviso && <Mensagem tom="sucesso" compacta role="status">{aviso}</Mensagem>}
        </div>
        <Botao type="submit" variante="principal" tamanho="m" disabled={enviando}>
          {enviando ? <Girando /> : criar ? <UserPlus size={18} strokeWidth={1.5} aria-hidden="true" /> : <LogIn size={18} strokeWidth={1.5} aria-hidden="true" />}
          {criar ? "Criar conta" : "Entrar"}
        </Botao>
        <p className="text-xs text-cinza-texto">
          No nosso banco guardamos só o que você salvar na rotina, depois de concordar, e você pode apagar tudo quando quiser.{" "}
          <Link href="/" className="font-medium text-azul-rio underline underline-offset-4">Voltar sem conta</Link>
        </p>
      </form>
    </PainelLogin>
  );
}
