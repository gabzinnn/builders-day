import Image from "next/image";
import Link from "next/link";
import logo from "../identidade/logo/horizontal-negativo.svg";
import { MenuPerfil } from "./MenuPerfil";

const foco = "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-amarelo-sol";

// Só a marca (volta para a página do passageiro, que é a inicial) e a bolinha do perfil, que leva a todas as outras áreas.
export function Cabecalho() {
  return (
    // Azul-noite com a logo negativa: emenda com o letreiro do topo de cada tela. Fixo ao rolar.
    <header className="sticky top-0 z-[1000] bg-azul-noite">
      <div className="mx-auto flex max-w-[1040px] items-center gap-4 px-4 py-3">
        <Link href="/" className={foco}>
          <Image src={logo} alt="No Ponto, página inicial" height={36} priority />
        </Link>
        <MenuPerfil />
      </div>
    </header>
  );
}
