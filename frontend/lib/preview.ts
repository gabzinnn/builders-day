// DADOS DE EXEMPLO, só para ver a tela do operador sem o detector e a triagem prontos.
// Só valem com NEXT_PUBLIC_PREVIEW=1 (nunca definido no deploy). Regra do evento: nada fixo fingindo ser ao vivo.
import type { Alerta } from "./tipos";

export const PREVIEW = process.env.NEXT_PUBLIC_PREVIEW === "1";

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
