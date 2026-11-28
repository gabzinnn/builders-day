import { Passo } from "./Passo";

// Passo já respondido: mostra o que a pessoa escolheu e deixa trocar.
export function Escolhido({ n, titulo, nome, onTrocar }: { n: number; titulo: string; nome: string; onTrocar: () => void }) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-cartao border border-linha bg-white p-4">
      <p className="min-w-0">
        <Passo n={n}>{titulo}</Passo>
        <b className="mt-1 block break-words font-semibold">{nome}</b>
      </p>
      <button type="button" onClick={onTrocar} className="min-h-10 rounded-p border border-linha bg-white px-4 py-2 text-sm font-medium hover:bg-nevoa">Trocar</button>
    </div>
  );
}
