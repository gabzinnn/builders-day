import axios from "axios";

// Único lugar que fala com o backend (docs/frontend/api.md).
export const api = axios.create({ baseURL: process.env.NEXT_PUBLIC_API_URL, timeout: 15_000 });

api.interceptors.response.use(
  (resposta) => resposta,
  (erro) => {
    const status = erro.response?.status;
    if (status === 429) erro.mensagem = "Muitas consultas. Tente de novo em instantes.";
    else if (status === 404) erro.mensagem = erro.response?.data?.detail ?? "Não encontrado.";
    else erro.mensagem = "Não foi possível falar com o servidor. Tente de novo.";
    console.error(erro);
    return Promise.reject(erro);
  },
);

export type Estado = { ok: boolean; horario_simulado: string; modo: string };
export type Ponto = { stop_id: string; nome: string };
export type Sentido = { shape_id: string; destino: string; pontos: Ponto[] };
export type Chegada = { id_veiculo: string; servico: string; chegada_prevista: string; minutos: number };
export type ChegadasNoPonto = { feita_em: string; stop_id: string; fonte: string; chegadas: Chegada[] };

export async function buscarEstado() {
  return (await api.get<Estado>("/")).data;
}

export type Sugestao = { servico: string; shape_id: string; stop_id: string } | null;

export async function buscarLinhas() {
  return (await api.get<{ linhas: string[]; sugestao: Sugestao }>("/previsao/linhas")).data;
}

export async function buscarSentidos(servico: string) {
  return (await api.get<{ servico: string; sentidos: Sentido[] }>(`/previsao/linhas/${encodeURIComponent(servico)}`)).data.sentidos;
}

export async function buscarChegadas(stopId: string) {
  return (await api.get<ChegadasNoPonto>("/previsao/ponto", { params: { stop_id: stopId, limite: 30 } })).data;
}
