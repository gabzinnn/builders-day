// Formato esperado dos alertas. Ajustar quando o detector (Nível 2) e a triagem (Nível 3) definirem o contrato.

export type Alerta = {
  id_evento: string;
  detectado_em: string;
  tipo: "atraso" | "viagem-nao-saiu" | "mudanca-itinerario" | "comboio" | "buraco-intervalo";
  servico: string;
  id_veiculo: string | null;
  descricao: string;
  evidencia: string;
  confianca: number; // 0 a 1, do detector
  modelo_detector: string;
  triagem: {
    modelo_triagem: string;
    confianca_triagem: number;
    recomendacao: "avisar" | "nao_avisar";
    texto_sugerido: string;
    justificativa: string;
  };
};

export type Decisao = "aceitou" | "rejeitou" | "ajustou";
