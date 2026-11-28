import { Marca } from "./Marca";
import { MenuPerfil } from "./MenuPerfil";

const foco = "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-amarelo-sol";

// Só a marca (recarrega a página do passageiro, que é a inicial, do topo) e a bolinha do perfil, que leva a todas as outras áreas.
export function Cabecalho() {
  return (
    // Azul-noite com a logo negativa: emenda com o letreiro do topo de cada tela. Fixo ao rolar.
    <header className="sticky top-0 z-[1100] bg-azul-noite">
      <div className="mx-auto flex max-w-[1040px] items-center gap-4 px-4 py-3">
        {/* Tocar na marca recarrega a página inicial do topo (estado limpo), como pedido. */}
        {/* eslint-disable-next-line @next/next/no-html-link-for-pages -- de propósito: link comum recarrega a página do topo */}
        <a href="/" className={foco}>
          <span className="sr-only">No Ponto, página inicial</span>
          <span aria-hidden="true"><Marca /></span>
        </a>
        <MenuPerfil />
      </div>
    </header>
  );
}
