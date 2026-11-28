"use client";

import { Check, Eye, EyeOff, Lock, Mail } from "lucide-react";
import { useId, useState, type InputHTMLAttributes, type ReactNode } from "react";
import { Letreiro } from "./Letreiro";
import { Ticket } from "./Ticket";

// Moldura das telas de login (operador e Minha rotina), sem caixa: à esquerda, direto na página, o título e o que a
// pessoa ganha ao entrar; à direita, o formulário como cartão de embarque (Ticket), com o nome da área no letreiro.
export function PainelLogin({ selo, area, titulo, descricao, itens, children }: {
  selo: ReactNode; area: string; titulo: string; descricao: string; itens: string[]; children: ReactNode;
}) {
  return (
    <section aria-labelledby="titulo-login" className="mx-auto grid w-full max-w-5xl items-start gap-10 py-4 md:grid-cols-[1fr_1.05fr] md:gap-14 md:py-10">
      <div className="surge">
        <p className="flex items-center gap-2 text-sm font-semibold text-azul-rio [&_svg]:!text-azul-rio">{selo}</p>
        <h1 id="titulo-login" className="mt-3 text-4xl font-semibold leading-[1.1] tracking-tight sm:text-5xl">{titulo}</h1>
        <p className="mt-4 max-w-md text-lg text-cinza-texto">{descricao}</p>
        <ul className="mt-8 grid gap-4">
          {itens.map((i) => (
            <li key={i} className="flex items-start gap-3">
              <span aria-hidden="true" className="grid size-7 shrink-0 place-items-center rounded-full bg-amarelo-sol text-azul-noite"><Check size={15} strokeWidth={2.25} /></span>
              <span className="pt-0.5">{i}</span>
            </li>
          ))}
        </ul>
      </div>
      <Ticket
        topo={<Letreiro aria-hidden tamanho="p" className="justify-center px-4 py-3">{area}</Letreiro>}
        rodape={children} />
    </section>
  );
}

const campo = "block min-h-12 w-full rounded-p border bg-white py-2 pl-11 text-base text-azul-noite placeholder:text-cinza-texto/70 focus-visible:border-azul-rio";

type Icone = typeof Mail;
type PropsCampo = InputHTMLAttributes<HTMLInputElement> & { rotulo: string; Icone: Icone; erro?: string; dica?: string; depois?: ReactNode };

// Campo com ícone, dica e o erro embaixo (ligado ao campo por aria-describedby, e anunciado pelo leitor de tela).
export function CampoLogin({ rotulo, Icone, erro, dica, depois, className = "", ...input }: PropsCampo) {
  const id = useId();
  return (
    <div className="grid gap-1">
      <label htmlFor={id} className="text-sm font-medium">{rotulo}</label>
      <span className="relative">
        <Icone size={18} strokeWidth={1.5} aria-hidden="true" className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-cinza-texto" />
        <input id={id} aria-invalid={erro ? true : undefined} aria-describedby={erro || dica ? `${id}-ajuda` : undefined}
          className={`${campo} ${erro ? "border-critico" : "border-linha"} ${depois ? "pr-12" : "pr-3"} ${className}`} {...input} />
        {depois}
      </span>
      {(erro || dica) && <p id={`${id}-ajuda`} className={`text-xs ${erro ? "font-medium text-critico" : "text-cinza-texto"}`}>{erro ?? dica}</p>}
    </div>
  );
}

export function CampoEmail({ nome = "email", erro, ...resto }: { nome?: string; erro?: string } & InputHTMLAttributes<HTMLInputElement>) {
  return <CampoLogin rotulo="E-mail" Icone={Mail} erro={erro} name={nome} type="email" autoComplete="email" required maxLength={254} placeholder="voce@exemplo.com" {...resto} />;
}

// Senha com o botão de mostrar e esconder (ajuda quem digita no celular e quem usa leitor de tela).
export function CampoSenha({ nome = "senha", nova = false, erro, ...resto }: { nome?: string; nova?: boolean; erro?: string } & InputHTMLAttributes<HTMLInputElement>) {
  const [ver, setVer] = useState(false);
  return (
    <CampoLogin rotulo="Senha" Icone={Lock} erro={erro} dica={nova ? "Pelo menos 8 caracteres, com letras e números." : undefined}
      name={nome} type={ver ? "text" : "password"} autoComplete={nova ? "new-password" : "current-password"} required minLength={nova ? 8 : undefined}
      placeholder={nova ? "Crie uma senha" : "Sua senha"} {...resto}
      depois={
        <button type="button" onClick={() => setVer(!ver)} aria-label={ver ? "Esconder a senha" : "Mostrar a senha"} aria-pressed={ver}
          className="absolute right-1 top-1/2 grid size-10 -translate-y-1/2 place-items-center rounded-p text-cinza-texto hover:bg-nevoa hover:text-azul-noite">
          {ver ? <EyeOff size={18} strokeWidth={1.5} aria-hidden="true" /> : <Eye size={18} strokeWidth={1.5} aria-hidden="true" />}
        </button>
      } />
  );
}
