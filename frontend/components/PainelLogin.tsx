"use client";

import { Check, Eye, EyeOff, Lock, Mail } from "lucide-react";
import Image from "next/image";
import { useState, type ReactNode } from "react";
import calcadao from "../identidade/elementos/calcadao.svg";
import simbolo from "../identidade/logo/simbolo-negativo.svg";

// Moldura das telas de login (operador e agenda do passageiro): à esquerda a marca e o que a pessoa ganha ao entrar,
// à direita o formulário. No celular, a faixa azul fica em cima.
export function PainelLogin({ selo, titulo, descricao, itens, children }: {
  selo: ReactNode; titulo: string; descricao: string; itens: string[]; children: ReactNode;
}) {
  return (
    <section aria-labelledby="titulo-login" className="mx-auto grid w-full max-w-4xl overflow-hidden rounded-cartao border border-linha bg-white shadow-sm md:grid-cols-[1fr_1.1fr]">
      <div className="relative overflow-hidden bg-gradient-to-br from-azul-noite to-azul-rio p-6 pb-12 text-white sm:p-10 sm:pb-16">
        <Image src={simbolo} alt="" aria-hidden="true" className="pointer-events-none absolute -right-6 -top-4 w-32 opacity-20 sm:w-44" />
        <p className="relative inline-flex items-center gap-2 rounded-full bg-white/15 px-3 py-1 text-xs font-semibold">{selo}</p>
        <h1 id="titulo-login" className="relative mt-4 text-3xl font-semibold leading-tight">{titulo}</h1>
        <p className="relative mt-2 max-w-sm text-azul-claro">{descricao}</p>
        <ul className="relative mt-6 grid gap-3 text-sm">
          {itens.map((i) => (
            <li key={i} className="flex items-start gap-3">
              <span aria-hidden="true" className="grid size-6 shrink-0 place-items-center rounded-full bg-amarelo-sol text-azul-noite"><Check size={14} strokeWidth={2} /></span>
              <span className="pt-0.5">{i}</span>
            </li>
          ))}
        </ul>
        <div aria-hidden="true" className="absolute inset-x-0 bottom-0 h-6 bg-repeat-x" style={{ backgroundImage: `url(${calcadao.src})` }} />
      </div>
      <div className="p-6 sm:p-10">{children}</div>
    </section>
  );
}

const campo = "block min-h-12 w-full rounded-p border border-linha bg-white py-2 pl-11 text-base text-azul-noite placeholder:text-cinza-texto/70 focus-visible:border-azul-rio";

export function CampoEmail({ nome = "email" }: { nome?: string }) {
  return (
    <label className="grid gap-1 text-sm font-medium">E-mail
      <span className="relative">
        <Mail size={18} strokeWidth={1.5} aria-hidden="true" className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-cinza-texto" />
        <input name={nome} type="email" autoComplete="email" required placeholder="voce@exemplo.com" className={`${campo} pr-3`} />
      </span>
    </label>
  );
}

// Senha com o botão de mostrar e esconder (ajuda quem digita no celular e quem usa leitor de tela).
export function CampoSenha({ nome = "senha", nova = false }: { nome?: string; nova?: boolean }) {
  const [ver, setVer] = useState(false);
  return (
    <label className="grid gap-1 text-sm font-medium">Senha
      <span className="relative">
        <Lock size={18} strokeWidth={1.5} aria-hidden="true" className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-cinza-texto" />
        <input name={nome} type={ver ? "text" : "password"} autoComplete={nova ? "new-password" : "current-password"} required minLength={6}
          placeholder={nova ? "Pelo menos 6 caracteres" : "Sua senha"} className={`${campo} pr-12`} />
        <button type="button" onClick={() => setVer(!ver)} aria-label={ver ? "Esconder a senha" : "Mostrar a senha"} aria-pressed={ver}
          className="absolute right-1 top-1/2 grid size-10 -translate-y-1/2 place-items-center rounded-p text-cinza-texto hover:bg-nevoa hover:text-azul-noite">
          {ver ? <EyeOff size={18} strokeWidth={1.5} aria-hidden="true" /> : <Eye size={18} strokeWidth={1.5} aria-hidden="true" />}
        </button>
      </span>
    </label>
  );
}
