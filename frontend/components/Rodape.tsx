import Image from "next/image";
import Link from "next/link";
import calcadao from "../identidade/elementos/calcadao.svg";
import logo from "../identidade/logo/horizontal-negativo.svg";

const link = "min-h-10 inline-flex items-center rounded-p text-azul-claro underline-offset-4 hover:text-white hover:underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-amarelo-sol";

// Rodapé com a identidade: fundo azul-noite, a onda do calçadão no alto, a marca em versão negativa e a fonte dos dados.
// O espaço de baixo (pb-24) deixa o botão de acessibilidade, fixo no canto, longe do texto.
export function Rodape() {
  return (
    <footer className="bg-azul-noite text-white">
      <div aria-hidden="true" className="h-6 bg-repeat-x" style={{ backgroundImage: `url(${calcadao.src})` }} />
      <div className="mx-auto grid max-w-[1040px] gap-8 px-4 py-10 sm:grid-cols-[1.5fr_1fr_1.3fr]">
        <div>
          <Image src={logo} alt="No Ponto" height={36} className="h-9 w-auto" />
          <p className="mt-4 max-w-xs text-sm text-azul-claro">Quando o ônibus chega, o que saiu do planejado e o que vale avisar. Feito pro carioca.</p>
        </div>

        <nav aria-label="Rodapé">
          <h2 className="text-sm font-semibold text-amarelo-sol">Telas</h2>
          <ul className="mt-2 grid gap-1 text-sm">
            <li><Link href="/" className={link}>Passageiro</Link></li>
            <li><Link href="/operador" className={link}>Operador</Link></li>
          </ul>
        </nav>

        <div>
          <h2 className="text-sm font-semibold text-amarelo-sol">De onde vêm os dados</h2>
          <p className="mt-2 text-sm text-azul-claro">
            Posição dos ônibus e dados das linhas: <b className="font-semibold text-white">SMTR, Prefeitura do Rio de Janeiro</b>.
          </p>
        </div>
      </div>

      <div className="border-t border-white/15">
        <p className="mx-auto max-w-[1040px] px-4 pb-24 pt-5 text-xs text-azul-claro">
          Protótipo do Desafio Rio, trilha Prefeitura do Rio, feito no Builders Day Rio. Não é produto oficial da Prefeitura.
        </p>
      </div>
    </footer>
  );
}
