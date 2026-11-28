import type { Rota } from "./api";
import { textoDistancia } from "./geo";

// Minutos que faltam até um horário ISO, pelo relógio do modo (o simulado no replay). Nunca negativo.
export const minutosAte = (iso: string, agora: number) => Math.max(0, (new Date(iso).getTime() - agora) / 60_000);

export type Criterio = "rapida" | "primeiro" | "pouca-caminhada" | "menos-trocas";

export const CRITERIOS: { id: Criterio; nome: string }[] = [
  { id: "rapida", nome: "Mais rápida" },
  { id: "primeiro", nome: "Chega primeiro" },
  { id: "pouca-caminhada", nome: "Menos caminhada" },
  { id: "menos-trocas", nome: "Sem troca" },
];

const valor: Record<Criterio, (r: Rota) => number> = {
  rapida: (r) => r.minutos_total,
  primeiro: (r) => r.onibus[0].minutos_ate_embarque,
  "pouca-caminhada": (r) => r.caminhada_m,
  "menos-trocas": (r) => r.trocas * 1000 + r.minutos_total, // sem troca primeiro; dentro de cada grupo, a mais rápida
};

export const ordenar = (rotas: Rota[], c: Criterio) => [...rotas].sort((a, b) => valor[c](a) - valor[c](b));

// Em que critérios esta rota é a melhor da lista (vira uma etiqueta no cartão). "Sem troca" não vira etiqueta.
export function vitorias(rotas: Rota[], rota: Rota): Criterio[] {
  return CRITERIOS.map((c) => c.id).filter((c) => c !== "menos-trocas" && ordenar(rotas, c)[0] === rota);
}

const minutosFalados = (m: number) => (m < 1 ? "agora" : `em ${Math.round(m)} ${Math.round(m) === 1 ? "minuto" : "minutos"}`);
const metros = (m: number) => textoDistancia(m).replace(" m", " metros").replace(" km", " quilômetros");

// Texto para o botão Ouvir: números como a pessoa entende ("em 5 minutos"), nada de 00:05:00.
export function falaDaRota(r: Rota, minutosAteEmbarque: number): string {
  const [a, b] = r.pernas;
  const comeco = `Pegue a linha ${a.servico}, rumo a ${a.destino}, no ponto ${a.embarque.nome}, a ${metros(a.embarque.metros)} de você. O ônibus chega ${minutosFalados(minutosAteEmbarque)}. `;
  const fim = `Você chega em cerca de ${Math.round(r.minutos_total)} minutos.`;
  if (!b) return `${comeco}Desça em ${a.desembarque.nome}, a ${metros(r.desembarque.metros)} do seu destino. ${fim}`;
  const anda = b.embarque.metros > 0 ? `Ande ${metros(b.embarque.metros)} até o ponto ${b.embarque.nome} e ` : "No mesmo ponto, ";
  return `${comeco}Desça em ${a.desembarque.nome} e troque de ônibus. ${anda}pegue a linha ${b.servico}, rumo a ${b.destino}. ` +
    `Desça em ${b.desembarque.nome}, a ${metros(b.desembarque.metros)} do seu destino. ${fim}`;
}
