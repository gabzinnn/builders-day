// Formato esperado da API. Ajustar aqui quando o contrato do backend estiver definido.
// Identificadores são sempre texto (a linha "006" não pode virar 6).
export type Ponto = { stop_id: string; nome: string; lat: number; lng: number };

export type Linha = {
  servico: string;
  nome: string;
  trajeto: [number, number][]; // [lat, lng] ao longo do shape
  pontos: Ponto[];
};

export type PrevisaoOnibus = {
  id_veiculo: string;
  lat: number;
  lng: number;
  a_quantos_pontos: number;
  chegada_prevista: string; // UTC, termina em Z
  status: "no-horario" | "atraso";
};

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
