"use client";

import type { Session } from "@supabase/supabase-js";
import { CalendarClock, History, KeyRound, Trash2, UserRound } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Botao } from "@/components/Botao";
import { CabecalhoDaTela } from "@/components/CabecalhoDaTela";
import { Carregando } from "@/components/Girando";
import { Mensagem } from "@/components/Mensagem";
import { apagarConta, buscarConta, type Conta } from "@/lib/api";
import { PREVIEW } from "@/lib/preview";
import { exigirSessao, marcarSaidaVoluntaria } from "@/lib/sessao";
import { supabase } from "@/lib/supabase";
import { cpfMascarado, erroEmail, erroNome, erroSenha, limparNome } from "@/lib/validar";

const campo = "mt-1 block min-h-12 w-full rounded-p border border-linha bg-white px-3 py-2 text-base text-azul-noite disabled:bg-nevoa disabled:text-cinza-texto";
const secao = "rounded-cartao bg-white p-5 shadow-sm sm:p-6";
type Recado = { tom: "sucesso" | "erro" | "atencao"; texto: string };
const quando = (iso?: string | null) => iso ? new Date(iso).toLocaleString("pt-BR", { timeZone: "America/Sao_Paulo", dateStyle: "long", timeStyle: "short" }) : "—";

// Minha conta: os dados do login (nome, CPF, e-mail), trocar a senha, o histórico da conta e apagar tudo.
// Nome, CPF, e-mail e senha ficam só no Supabase Auth (o banco confere nome e CPF de novo, migrations/003).
export default function MinhaConta() {
  const router = useRouter();
  const [sessao, setSessao] = useState<Session | null | undefined>(PREVIEW || !supabase ? null : undefined);
  const [conta, setConta] = useState<Conta | null>();
  const [nome, setNome] = useState("");
  const [email, setEmail] = useState("");
  const [recadoDados, setRecadoDados] = useState<Recado>();
  const [salvandoDados, setSalvandoDados] = useState(false);
  const [senhas, setSenhas] = useState({ atual: "", nova: "", repetir: "" });
  const [recadoSenha, setRecadoSenha] = useState<Recado>();
  const [salvandoSenha, setSalvandoSenha] = useState(false);
  const [confirmarApagar, setConfirmarApagar] = useState(false);
  const [erroApagar, setErroApagar] = useState<string>();

  useEffect(() => {
    if (PREVIEW || !supabase) return;
    exigirSessao().then((s) => {
      if (!s) return;
      setSessao(s);
      setNome(typeof s.user.user_metadata?.nome === "string" ? s.user.user_metadata.nome : "");
      setEmail(s.user.email ?? "");
      buscarConta().then(setConta).catch(() => setConta(null));
    });
  }, []);

  const user = sessao?.user;
  const nomeAtual = typeof user?.user_metadata?.nome === "string" ? user.user_metadata.nome : "";
  const cpf = typeof user?.user_metadata?.cpf === "string" ? cpfMascarado(user.user_metadata.cpf) : "";
  const mudouNome = limparNome(nome) !== nomeAtual, mudouEmail = email.trim().toLowerCase() !== (user?.email ?? "").toLowerCase();

  async function salvarDados(e: React.FormEvent) {
    e.preventDefault();
    if (!supabase || !user) return;
    const problema = (mudouNome && nomeAtual ? erroNome(nome) : undefined) ?? (mudouEmail ? erroEmail(email.trim()) : undefined);
    if (problema) return setRecadoDados({ tom: "erro", texto: problema });
    if (!mudouNome && !mudouEmail) return setRecadoDados({ tom: "atencao", texto: "Nada mudou." });
    setSalvandoDados(true); setRecadoDados(undefined);
    const { data, error } = await supabase.auth.updateUser(
      { ...(mudouNome ? { data: { nome: limparNome(nome) } } : {}), ...(mudouEmail ? { email: email.trim() } : {}) },
      mudouEmail ? { emailRedirectTo: `${window.location.origin}/conta/dados/` } : undefined);
    setSalvandoDados(false);
    if (error) return setRecadoDados({ tom: "erro", texto: error.message.includes("Nome") ? error.message : `Não deu para salvar: ${error.message}` });
    if (data.user) setSessao((s) => (s ? { ...s, user: data.user } : s));
    setRecadoDados({ tom: "sucesso", texto: [mudouNome ? "Nome salvo." : "",
      mudouEmail ? `Para trocar o e-mail, abra o link que mandamos para ${email.trim()} (e, se pedir, também para o e-mail antigo). Até lá, o login e os avisos continuam no e-mail atual.` : ""].filter(Boolean).join(" ") });
    if (mudouEmail) setEmail(user.email ?? "");
  }

  async function trocarSenha(e: React.FormEvent) {
    e.preventDefault();
    if (!supabase || !user?.email) return;
    if (!senhas.atual) return setRecadoSenha({ tom: "erro", texto: "Escreva a sua senha atual." });
    const problema = erroSenha(senhas.nova, true);
    if (problema) return setRecadoSenha({ tom: "erro", texto: `Nova senha: ${problema}` });
    if (senhas.nova !== senhas.repetir) return setRecadoSenha({ tom: "erro", texto: "A nova senha e a confirmação não são iguais." });
    if (senhas.nova === senhas.atual) return setRecadoSenha({ tom: "erro", texto: "A nova senha precisa ser diferente da atual." });
    setSalvandoSenha(true); setRecadoSenha(undefined);
    // Confere a senha atual antes de trocar: quem pegou o aparelho destravado não troca a senha de ninguém.
    const conferir = await supabase.auth.signInWithPassword({ email: user.email, password: senhas.atual });
    if (conferir.error) { setSalvandoSenha(false); return setRecadoSenha({ tom: "erro", texto: "A senha atual não confere." }); }
    const { error } = await supabase.auth.updateUser({ password: senhas.nova });
    setSalvandoSenha(false);
    if (error) return setRecadoSenha({ tom: "erro", texto: `Não deu para trocar a senha: ${error.message}` });
    setSenhas({ atual: "", nova: "", repetir: "" });
    setRecadoSenha({ tom: "sucesso", texto: "Senha trocada. Use a nova senha da próxima vez que entrar." });
  }

  async function apagarTudo() {
    try { await apagarConta(); marcarSaidaVoluntaria(); await supabase?.auth.signOut(); router.push("/"); }
    catch (e) { setErroApagar((e as { mensagem?: string }).mensagem ?? "Não deu para apagar a conta agora. Tente de novo."); }
  }

  return (
    <div className="mx-auto grid w-full max-w-3xl gap-6">
      <CabecalhoDaTela estreito selo={<><UserRound size={16} strokeWidth={1.5} aria-hidden="true" /> Minha conta</>}
        titulo="Seus dados" descricao="Veja e edite o que está na sua conta, troque a senha e veja o histórico." />

      {sessao === undefined && <Carregando>Verificando a sua conta</Carregando>}
      {sessao === null && <Mensagem tom="atencao" titulo="As contas não estão ligadas neste ambiente.">O login dos passageiros não está configurado aqui.</Mensagem>}

      {user && (
        <>
          <form onSubmit={salvarDados} className={`${secao} grid gap-4`} aria-labelledby="titulo-pessoais">
            <h2 id="titulo-pessoais" className="flex items-center gap-2 text-lg font-semibold"><UserRound size={20} strokeWidth={1.5} aria-hidden="true" /> Dados pessoais</h2>
            {nomeAtual && (
              <label className="text-sm font-medium">Nome completo
                <input className={campo} value={nome} onChange={(e) => setNome(e.target.value)} maxLength={80} autoComplete="name" />
              </label>
            )}
            {cpf && (
              <label className="text-sm font-medium">CPF
                <input className={`${campo} font-mono`} value={cpf} disabled aria-describedby="cpf-ajuda" />
                <span id="cpf-ajuda" className="mt-1 block text-xs font-normal text-cinza-texto">O CPF não muda: ele identifica a sua conta. Mostramos só uma parte.</span>
              </label>
            )}
            <label className="text-sm font-medium">E-mail (login e avisos)
              <input type="email" className={campo} value={email} onChange={(e) => setEmail(e.target.value)} maxLength={254} autoComplete="email" />
            </label>
            {recadoDados && <Mensagem tom={recadoDados.tom} compacta role="status">{recadoDados.texto}</Mensagem>}
            <Botao type="submit" variante="principal" tamanho="m" className="justify-self-start" disabled={salvandoDados || (!mudouNome && !mudouEmail)}>
              {salvandoDados ? "Salvando…" : "Salvar alterações"}
            </Botao>
          </form>

          <form onSubmit={trocarSenha} className={`${secao} grid gap-4 sm:grid-cols-3`} aria-labelledby="titulo-senha">
            <h2 id="titulo-senha" className="flex items-center gap-2 text-lg font-semibold sm:col-span-3"><KeyRound size={20} strokeWidth={1.5} aria-hidden="true" /> Senha</h2>
            <input type="email" value={user.email ?? ""} autoComplete="username" readOnly hidden />
            <label className="text-sm font-medium">Senha atual
              <input type="password" className={campo} value={senhas.atual} onChange={(e) => setSenhas({ ...senhas, atual: e.target.value })} autoComplete="current-password" />
            </label>
            <label className="text-sm font-medium">Nova senha
              <input type="password" className={campo} value={senhas.nova} onChange={(e) => setSenhas({ ...senhas, nova: e.target.value })} autoComplete="new-password" aria-describedby="senha-ajuda" />
            </label>
            <label className="text-sm font-medium">Repita a nova senha
              <input type="password" className={campo} value={senhas.repetir} onChange={(e) => setSenhas({ ...senhas, repetir: e.target.value })} autoComplete="new-password" />
            </label>
            <p id="senha-ajuda" className="text-xs text-cinza-texto sm:col-span-3">Pelo menos 8 caracteres, misturando letras e números. A gente confere a senha atual antes de trocar.</p>
            {recadoSenha && <Mensagem tom={recadoSenha.tom} compacta role="status" className="sm:col-span-3">{recadoSenha.texto}</Mensagem>}
            <Botao type="submit" variante="principal" tamanho="m" className="justify-self-start sm:col-span-3" disabled={salvandoSenha}>{salvandoSenha ? "Trocando…" : "Trocar a senha"}</Botao>
          </form>

          <section className={secao} aria-labelledby="titulo-historico">
            <h2 id="titulo-historico" className="flex items-center gap-2 text-lg font-semibold"><History size={20} strokeWidth={1.5} aria-hidden="true" /> Histórico da conta</h2>
            <dl className="mt-4 grid gap-x-6 gap-y-3 text-sm sm:grid-cols-[auto_1fr]">
              <dt className="text-cinza-texto">Conta criada</dt><dd>{quando(user.created_at)}</dd>
              <dt className="text-cinza-texto">Último acesso</dt><dd>{quando(user.last_sign_in_at)}</dd>
              <dt className="text-cinza-texto">Aceitou guardar a agenda</dt><dd>{conta === undefined ? "…" : conta ? quando(conta.consentido_em) : "Ainda não"}</dd>
              <dt className="text-cinza-texto">Trajetos salvos</dt>
              <dd>{conta ? <>{conta.rotinas.length} {conta.rotinas.length === 1 ? "trajeto" : "trajetos"} · última mudança em {quando(conta.atualizado_em)} · <Link href="/conta" className="font-medium text-azul-rio underline-offset-4 hover:underline"><CalendarClock size={14} strokeWidth={1.5} aria-hidden="true" className="mr-1 inline" />Minha rotina</Link></> : conta === undefined ? "…" : "Nenhum"}</dd>
            </dl>
            <p className="mt-4 text-xs text-cinza-texto">Não guardamos as suas viagens, as suas buscas nem a sua localização, nem os e-mails de aviso que já saíram. Por isso o histórico é só isto.</p>
          </section>

          <section className={`${secao} border-l-4 border-critico`} aria-labelledby="titulo-apagar">
            <h2 id="titulo-apagar" className="flex items-center gap-2 text-lg font-semibold"><Trash2 size={20} strokeWidth={1.5} aria-hidden="true" /> Apagar a conta</h2>
            <p className="mt-2 text-sm text-cinza-texto">Apaga os seus trajetos, os avisos e o login, sem volta.</p>
            {erroApagar && <Mensagem tom="erro" compacta className="mt-3">{erroApagar}</Mensagem>}
            <div className="mt-4 flex flex-wrap gap-2">
              {confirmarApagar ? (
                <>
                  <Botao variante="perigo" onClick={apagarTudo}><Trash2 size={16} strokeWidth={1.5} aria-hidden="true" /> Sim, apagar tudo</Botao>
                  <Botao onClick={() => setConfirmarApagar(false)}>Cancelar</Botao>
                </>
              ) : (
                <Botao variante="perigo" onClick={() => setConfirmarApagar(true)}><Trash2 size={16} strokeWidth={1.5} aria-hidden="true" /> Apagar minha conta</Botao>
              )}
            </div>
          </section>
        </>
      )}
    </div>
  );
}
