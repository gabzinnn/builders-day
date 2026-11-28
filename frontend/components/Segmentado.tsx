// Escolha de uma entre poucas opções, lado a lado (modo, ordem das rotas, filtro da fila). Sobre fundo escuro, use `escuro`.
export function Segmentado<T extends string>({ rotulo, opcoes, valor, onMudar, escuro = false }: {
  rotulo: string; opcoes: readonly { id: T; nome: string }[]; valor: T | undefined; onMudar: (id: T) => void; escuro?: boolean;
}) {
  return (
    <div role="radiogroup" aria-label={rotulo}
      className={`inline-flex flex-wrap gap-0.5 rounded-p border p-0.5 text-sm ${escuro ? "border-azul-claro/40" : "border-linha bg-white"}`}>
      {opcoes.map((o) => {
        const ligado = o.id === valor;
        const cor = escuro
          ? ligado ? "bg-white font-semibold text-azul-noite" : "text-azul-claro hover:text-white"
          : ligado ? "bg-azul-claro font-semibold text-azul-noite" : "text-cinza-texto hover:text-azul-noite";
        return (
          <button key={o.id} type="button" role="radio" aria-checked={ligado} onClick={() => onMudar(o.id)} className={`min-h-10 rounded-p px-3 ${cor}`}>
            {o.nome}
          </button>
        );
      })}
    </div>
  );
}
