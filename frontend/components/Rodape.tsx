import { Marca } from "./Marca";

// Rodapé com a identidade: fundo azul-noite, a marca em versão negativa e a fonte dos dados (sem a onda nas bordas).
// Sem menu de páginas: a navegação fica na bolinha do perfil, no topo.
// O espaço de baixo (pb-24) deixa o botão de acessibilidade, fixo no canto, longe do texto.
export function Rodape() {
  return (
    <footer className="bg-azul-noite text-white">
      <div className="mx-auto grid max-w-[1040px] gap-8 px-4 py-10 sm:grid-cols-[1.5fr_1.3fr]">
        <div>
          <span role="img" aria-label="No Ponto"><Marca tamanho="g" /></span>
          <p className="mt-4 max-w-xs text-sm text-azul-claro">Quando o ônibus chega, o que saiu do planejado e o que vale avisar. Feito pro carioca.</p>
        </div>


        <div>
          <h2 className="text-sm font-semibold text-amarelo-sol">De onde vêm os dados</h2>
          <p className="mt-2 text-sm text-azul-claro">
            Posição dos ônibus e dados das linhas: <b className="font-semibold text-white">SMTR, Prefeitura do Rio de Janeiro</b>.
          </p>
          {/* Cada tela pode pôr aqui como os dados dela são usados (a do passageiro diz se é ao vivo ou replay). */}
          <div id="rodape-nota-dados" />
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
