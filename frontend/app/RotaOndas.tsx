import { IconeEvento } from "@/components/IconeEvento";

const HORIZONTE_MIN = 30; // a API prevê até 30 min à frente

// A onda do calçadão é a rota: o ônibus anda da esquerda até o ponto conforme o tempo passa.
// A posição vem só do tempo que falta (nada inventado); o texto abaixo diz a mesma coisa.
export function RotaOndas({ minutos }: { minutos: number }) {
  const progresso = Math.min(1, Math.max(0, 1 - minutos / HORIZONTE_MIN));
  return (
    <div className="mt-6" role="img" aria-label={minutos < 1 ? "O ônibus está chegando ao seu ponto" : `O ônibus chega ao seu ponto em ${Math.round(minutos)} minutos`}>
      <div className="relative h-10">
        <svg viewBox="0 0 300 40" preserveAspectRatio="none" className="absolute inset-0 h-full w-full" aria-hidden="true">
          <path d="M0 20c19-14 38-14 57 0s38 14 57 0s38-14 57 0s38 14 57 0s38-14 57 0" fill="none" stroke="var(--azul-ceu)" strokeWidth="5" strokeLinecap="round" vectorEffect="non-scaling-stroke" />
        </svg>
        <span className="absolute top-1/2 grid size-9 -translate-x-1/2 -translate-y-1/2 place-items-center rounded-full border-2 border-white bg-vermelho-carioca text-white shadow transition-[left] duration-1000 ease-linear motion-reduce:transition-none" style={{ left: `${4 + progresso * 92}%` }}>
          <IconeEvento nome="veiculo" className="size-5 text-white" />
        </span>
        <span className="absolute right-0 top-1/2 grid size-9 -translate-y-1/2 place-items-center rounded-full border-2 border-white bg-azul-rio text-white shadow">
          <IconeEvento nome="ponto" className="size-5 text-white" />
        </span>
      </div>
      <p aria-hidden="true" className="mt-1 flex justify-between text-xs text-cinza-texto"><span>No caminho</span><span>Seu ponto</span></p>
    </div>
  );
}
