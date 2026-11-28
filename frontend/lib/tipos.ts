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
