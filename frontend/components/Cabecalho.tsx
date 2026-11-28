import Image from "next/image";
import Link from "next/link";
import logo from "../identidade/logo/horizontal-cor.svg";
import calcadao from "../identidade/elementos/calcadao.svg";

export function Cabecalho() {
  return (
    <header className="border-b border-linha bg-white">
      <div className="mx-auto flex max-w-[1040px] flex-wrap items-center gap-4 px-4 py-3">
        <Link href="/" className="focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-azul-noite">
          <Image src={logo} alt="No Ponto, página inicial" height={40} priority />
        </Link>
        <nav aria-label="Principal" className="ml-auto flex flex-wrap gap-1 text-sm">
          <Link className="min-h-10 rounded-p px-4 py-2 hover:bg-nevoa focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-azul-noite" href="/">Passageiro</Link>
          <Link className="min-h-10 rounded-p px-4 py-2 hover:bg-nevoa focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-azul-noite" href="/conta">Minha rotina</Link>
          <Link className="min-h-10 rounded-p px-4 py-2 hover:bg-nevoa focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-azul-noite" href="/operador">Operador</Link>
        </nav>
      </div>
      <div aria-hidden="true" className="h-6 bg-repeat-x" style={{ backgroundImage: `url(${calcadao.src})` }} />
    </header>
  );
}
