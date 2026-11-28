"use client";

import { Building2, CalendarClock, Home, LogIn, LogOut, ShieldCheck, User, UserRound } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import type { User as UsuarioSupabase } from "@supabase/supabase-js";
import { marcarSaidaVoluntaria } from "@/lib/sessao";
import { ehOperador, ehPrefeitura, supabase } from "@/lib/supabase";

type Pessoa = { nome: string; iniciais: string; operador: boolean; prefeitura: boolean } | null;
const foco = "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-azul-noite";
const item = `flex min-h-11 w-full items-center gap-3 rounded-p px-3 py-2 text-left text-sm hover:bg-nevoa ${foco}`;

function pessoaDaSessao(user: UsuarioSupabase | undefined): Pessoa {
  if (!user) return null;
  const nome = (String(user.user_metadata?.nome ?? "") || user.email?.split("@")[0] || "Você").trim();
  const partes = nome.split(/\s+/).filter(Boolean);
  const iniciais = ((partes[0]?.[0] ?? "") + (partes.length > 1 ? partes[partes.length - 1][0] : "")).toUpperCase() || "?";
  // "Antonio Lenz Cesar" vira "Antonio Cesar" (primeiro e último nome), não "Antonio Lenz" nem "Antonio de"
  return { nome: partes.length > 1 ? `${partes[0]} ${partes[partes.length - 1]}` : partes[0] ?? nome, iniciais, operador: ehOperador(user), prefeitura: ehPrefeitura(user) };
}

// A "bolinha" do perfil no canto: o único caminho para as outras áreas (rotina, operador, Prefeitura, entrar e sair).
// A página inicial é a do passageiro; ninguém precisa do menu para usá-la.
export function MenuPerfil() {
  const router = useRouter();
  const rota = usePathname();
  const [pessoa, setPessoa] = useState<Pessoa>(null);
  const [aberto, setAberto] = useState(false);
  const caixa = useRef<HTMLDivElement>(null);
  const botao = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!supabase) return;
    supabase.auth.getSession().then(({ data }) => setPessoa(pessoaDaSessao(data.session?.user)));
    const { data } = supabase.auth.onAuthStateChange((_, sessao) => setPessoa(pessoaDaSessao(sessao?.user)));
    return () => data.subscription.unsubscribe();
  }, []);

  useEffect(() => {
    if (!aberto) return;
    const fora = (e: MouseEvent) => { if (!caixa.current?.contains(e.target as Node)) setAberto(false); };
    const tecla = (e: KeyboardEvent) => { if (e.key === "Escape") { setAberto(false); botao.current?.focus(); } };
    document.addEventListener("mousedown", fora);
    document.addEventListener("keydown", tecla);
    caixa.current?.querySelector<HTMLElement>("[role=menuitem]")?.focus();
    return () => { document.removeEventListener("mousedown", fora); document.removeEventListener("keydown", tecla); };
  }, [aberto]);

  async function sair() {
    marcarSaidaVoluntaria();
    await supabase?.auth.signOut();
    setAberto(false);
    router.push("/");
  }

  const links = [
    ...(rota !== "/" ? [{ href: "/", nome: "Início: ônibus e rotas", icone: Home }] : []),
    ...(pessoa ? [{ href: "/conta/dados", nome: "Minha conta", icone: UserRound }] : []),
    { href: "/conta", nome: "Minha rotina", icone: CalendarClock },
    // visitante vê os dois (vai ao login de cada área); cada conta vê só a sua área
    ...(!pessoa || pessoa.operador ? [{ href: "/operador", nome: "Área do operador", icone: ShieldCheck }] : []),
    ...(!pessoa || pessoa.prefeitura ? [{ href: "/prefeitura", nome: "Prefeitura", icone: Building2 }] : []),
  ];

  return (
    <div ref={caixa} className="relative ml-auto">
      <button ref={botao} type="button" onClick={() => setAberto((a) => !a)} aria-haspopup="menu" aria-expanded={aberto}
        aria-label={pessoa ? `Perfil de ${pessoa.nome}: abrir menu` : "Entrar e outras áreas: abrir menu"}
        className={`grid size-11 place-items-center rounded-full border-2 text-sm font-semibold shadow-sm transition-colors ${foco} ${pessoa ? "border-azul-rio bg-azul-rio text-white hover:bg-azul-noite" : "border-linha bg-white text-azul-noite hover:bg-nevoa"}`}>
        {pessoa ? <span aria-hidden="true">{pessoa.iniciais}</span> : <User size={20} strokeWidth={1.5} aria-hidden="true" />}
      </button>
      {aberto && (
        <div role="menu" aria-label="Menu do perfil" className="absolute right-0 z-[1000] mt-2 w-64 rounded-cartao border border-linha bg-white p-2 shadow-lg">
          <p className="px-3 pb-2 pt-1 text-xs text-cinza-texto">{pessoa ? <>Olá, <b className="text-azul-noite">{pessoa.nome}</b></> : "Você está sem conta. Tudo funciona sem login."}</p>
          {!pessoa && (
            <Link role="menuitem" href="/conta/entrar" onClick={() => setAberto(false)} className={`${item} font-medium text-azul-rio`}><LogIn size={18} strokeWidth={1.5} aria-hidden="true" /> Entrar ou criar conta</Link>
          )}
          {links.map(({ href, nome, icone: Icone }) => (
            <Link key={href} role="menuitem" href={href} onClick={() => setAberto(false)} aria-current={rota === href ? "page" : undefined} className={`${item} ${rota === href ? "font-semibold text-azul-rio" : ""}`}>
              <Icone size={18} strokeWidth={1.5} aria-hidden="true" /> {nome}
            </Link>
          ))}
          {pessoa && (
            <button role="menuitem" type="button" onClick={sair} className={`${item} mt-1 border-t border-linha pt-3`}>
              <LogOut size={18} strokeWidth={1.5} aria-hidden="true" /> Sair
            </button>
          )}
        </div>
      )}
    </div>
  );
}
