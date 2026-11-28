import type { Rota } from "./api";
import { textoDistancia } from "./geo";

export type Criterio = "rapida" | "primeiro" | "pouca-caminhada";

export const CRITERIOS: { id: Criterio; nome: string }[] = [
  { id: "rapida", nome: "Mais rápida" },
  { id: "primeiro", nome: "Chega primeiro" },
  { id: "pouca-caminhada", nome: "Menos caminhada" },
];

const valor: Record<Criterio, (r: Rota) => number> = {
  rapida: (r) => r.minutos_total,
  primeiro: (r) => r.onibus[0].minutos_ate_embarque,
  "pouca-caminhada": (r) => r.caminhada_m,
};

export const ordenar = (rotas: Rota[], c: Criterio) => [...rotas].sort((a, b) => valor[c](a) - valor[c](b));

// Em que critérios esta rota é a melhor da lista (vira uma etiqueta no cartão).
export function vitorias(rotas: Rota[], rota: Rota): Criterio[] {
  return CRITERIOS.map((c) => c.id).filter((c) => ordenar(rotas, c)[0] === rota);
}

const minutosFalados = (m: number) => (m < 1 ? "agora" : `em ${Math.round(m)} ${Math.round(m) === 1 ? "minuto" : "minutos"}`);

// Texto para o botão Ouvir: números como a pessoa entende ("em 5 minutos"), nada de 00:05:00.
export function falaDaRota(r: Rota, minutosAteEmbarque: number): string {
  const metros = (m: number) => textoDistancia(m).replace(" m", " metros").replace(" km", " quilômetros");
  return `Pegue a linha ${r.servico}, rumo a ${r.destino}, no ponto ${r.embarque.nome}, a ${metros(r.embarque.metros)} de você. O ônibus chega ${minutosFalados(minutosAteEmbarque)}. ` +
    `Desça em ${r.desembarque.nome}, a ${metros(r.desembarque.metros)} do seu destino. Você chega em cerca de ${Math.round(r.minutos_total)} minutos.`;
}
