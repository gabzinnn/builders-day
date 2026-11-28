"use client";

import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";
import logo from "../identidade/logo/horizontal-cor.svg";
import calcadao from "../identidade/elementos/calcadao.svg";

const LINKS = [{ href: "/", nome: "Passageiro" }, { href: "/conta", nome: "Minha rotina" }, { href: "/operador", nome: "Operador" }, { href: "/prefeitura", nome: "Prefeitura" }] as const;
const foco = "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-azul-noite";

export function Cabecalho() {
  const rota = usePathname();
  // A tela em que a pessoa está fica marcada (cor e traço embaixo) e é anunciada pelo leitor de tela (aria-current).
  const atual = (href: string) => (href === "/" ? rota === "/" : rota.startsWith(href));
  return (
    // No computador o cabeçalho fica fixo e translúcido ao rolar (no celular ele ocupa espaço demais para ficar fixo).
    <header className="z-[1000] border-b border-linha bg-white sm:sticky sm:top-0 sm:bg-white/85 sm:backdrop-blur-md">
      <div className="mx-auto flex max-w-[1040px] flex-wrap items-center gap-4 px-4 py-3">
        <Link href="/" className={foco}>
          <Image src={logo} alt="No Ponto, página inicial" height={40} priority />
        </Link>
        <nav aria-label="Principal" className="ml-auto flex flex-wrap gap-1 text-sm">
          {LINKS.map((l) => (
            <Link key={l.href} href={l.href} aria-current={atual(l.href) ? "page" : undefined}
              className={`inline-flex min-h-10 items-center rounded-t-p border-b-2 px-4 py-2 hover:bg-nevoa ${foco} ${atual(l.href) ? "border-azul-rio font-semibold text-azul-rio" : "border-transparent"}`}>
              {l.nome}
            </Link>
          ))}
        </nav>
      </div>
      <div aria-hidden="true" className="h-6 bg-repeat-x" style={{ backgroundImage: `url(${calcadao.src})` }} />
    </header>
  );
}
