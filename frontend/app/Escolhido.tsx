import { Botao } from "@/components/Botao";
import { Parada } from "./Parada";

// Passo já respondido: a parada mostra o que a pessoa escolheu e deixa trocar.
export function Escolhido({ n, titulo, nome, onTrocar, ultima = false }: { n: number; titulo: string; nome: string; onTrocar: () => void; ultima?: boolean }) {
  return (
    <Parada n={n} ultima={ultima} titulo={<span className="text-sm font-medium text-cinza-texto">{titulo}</span>}>
      <div className="-mt-2 flex flex-wrap items-center justify-between gap-3">
        <b className="min-w-0 break-words text-lg font-semibold">{nome}</b>
        <Botao onClick={onTrocar}>Trocar</Botao>
      </div>
    </Parada>
  );
}
