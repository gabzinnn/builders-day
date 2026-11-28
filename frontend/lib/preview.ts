// DADOS DE EXEMPLO, só para ver as telas sem o backend.
// Só valem com NEXT_PUBLIC_PREVIEW=1 (nunca definido no deploy). Regra do evento: nada fixo fingindo ser ao vivo.
import type { Alerta, Linha, PrevisaoOnibus } from "./tipos";

export const PREVIEW = process.env.NEXT_PUBLIC_PREVIEW === "1";
export const AGORA_EXEMPLO = "2026-01-03T14:10:00Z";

const trajeto: [number, number][] = [
  [-22.8895, -43.3482], [-22.8921, -43.3391], [-22.8948, -43.3290], [-22.8960, -43.3175],
  [-22.8985, -43.3060], [-22.8952, -43.2940], [-22.8990, -43.2810], [-22.9020, -43.2690],
  [-22.9000, -43.2540], [-22.9030, -43.2400], [-22.9055, -43.2260], [-22.9068, -43.2110],
  [-22.9060, -43.1960], [-22.9065, -43.1830],
];
const nomes = ["Praça Seca", "Av. Nelson Cardoso", "Tanque", "Rua Cândido Benício", "Madureira", "Largo do Campinho",
  "Cascadura", "Engenho de Dentro", "Méier", "Todos os Santos", "Rocha", "São Cristóvão", "Central do Brasil", "Praça Tiradentes"];

export const linhasExemplo: Linha[] = [
  {
    servico: "371",
    nome: "Praça Seca - Praça Tiradentes",
    trajeto,
    pontos: trajeto.map(([lat, lng], i) => ({ stop_id: `EX-${String(i + 1).padStart(3, "0")}`, nome: nomes[i], lat, lng })),
  },
];

export function previsoesExemplo(stopId: string): PrevisaoOnibus[] {
  const alvo = Number(stopId.slice(3)) - 1;
  const aqui = (i: number): [number, number] => trajeto[Math.max(0, Math.min(trajeto.length - 1, i))];
  return [
    { dist: 2, min: 4, status: "no-horario", id: "EX-00001" },
    { dist: 5, min: 11, status: "no-horario", id: "EX-00002" },
    { dist: 9, min: 19, status: "atraso", id: "EX-00003" },
  ]
    .filter((o) => alvo - o.dist >= 0)
    .map((o) => {
      const [lat, lng] = aqui(alvo - o.dist);
      return {
        id_veiculo: o.id, lat, lng, a_quantos_pontos: o.dist, status: o.status as "no-horario" | "atraso",
        chegada_prevista: new Date(new Date(AGORA_EXEMPLO).getTime() + o.min * 60_000).toISOString(),
      };
    });
}

export const alertasExemplo: Alerta[] = [
  {
    id_evento: "EX-0001", detectado_em: "2026-01-03T14:08:00Z", tipo: "buraco-intervalo", servico: "371", id_veiculo: null,
    descricao: "Intervalo maior que o normal no sentido Praça Tiradentes.",
    evidencia: "24 min sem ônibus no ponto Madureira; programado: 10 min.", confianca: 0.88, modelo_detector: "regra-intervalo-v1",
    triagem: { modelo_triagem: "exemplo", confianca_triagem: 0.82, recomendacao: "avisar",
      texto_sugerido: "Linha 371 com intervalo maior que o normal no sentido Praça Tiradentes.", justificativa: "O intervalo é mais que o dobro do programado." },
  },
  {
    id_evento: "EX-0002", detectado_em: "2026-01-03T14:05:00Z", tipo: "comboio", servico: "371", id_veiculo: "EX-00004",
    descricao: "Dois ônibus da linha 371 quase juntos.",
    evidencia: "EX-00004 e EX-00005 a menos de 1 min de distância por 6 pontos seguidos.", confianca: 0.74, modelo_detector: "regra-comboio-v1",
    triagem: { modelo_triagem: "exemplo", confianca_triagem: 0.55, recomendacao: "nao_avisar",
      texto_sugerido: "Linha 371 com ônibus próximos entre si.", justificativa: "Não muda o que o passageiro precisa fazer." },
  },
];
