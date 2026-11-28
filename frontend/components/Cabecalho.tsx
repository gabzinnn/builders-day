import Image from "next/image";
import Link from "next/link";
import logo from "../identidade/logo/horizontal-cor.svg";
import calcadao from "../identidade/elementos/calcadao.svg";
import { MenuPerfil } from "./MenuPerfil";

const foco = "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-azul-noite";

// Só a marca (volta para a página do passageiro, que é a inicial) e a bolinha do perfil, que leva a todas as outras áreas.
export function Cabecalho() {
  return (
    // Fixo e translúcido ao rolar: agora que é só a marca e o perfil, cabe também no celular.
    <header className="sticky top-0 z-[1000] border-b border-linha bg-white/85 backdrop-blur-md">
      <div className="mx-auto flex max-w-[1040px] items-center gap-4 px-4 py-3">
        <Link href="/" className={foco}>
          <Image src={logo} alt="No Ponto, página inicial" height={36} priority />
        </Link>
        <MenuPerfil />
      </div>
      <div aria-hidden="true" className="h-6 bg-repeat-x" style={{ backgroundImage: `url(${calcadao.src})` }} />
    </header>
  );
}
