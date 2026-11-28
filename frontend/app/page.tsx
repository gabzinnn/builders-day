import { RelogioSimulado } from "@/components/RelogioSimulado";

export default function Passageiro() {
  return (
    <section>
      <h1 className="text-2xl font-semibold">Quando o próximo ônibus chega?</h1>
      <p className="mb-4 mt-1 max-w-prose text-cinza-texto">Escolha a linha e o seu ponto.</p>
      <RelogioSimulado iso={null} />
      <p className="mt-8 rounded-cartao border border-linha bg-white p-6 text-cinza-texto">
        Ainda sem conexão com o servidor de previsão.
      </p>
    </section>
  );
}
