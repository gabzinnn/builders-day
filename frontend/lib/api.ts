import axios from "axios";
import { linhasExemplo, PREVIEW, previsoesExemplo } from "./preview";
import type { Linha, PrevisaoOnibus } from "./tipos";

// Único lugar que fala com o backend (docs/frontend/api.md).
export const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL,
  timeout: 10_000,
});

api.interceptors.response.use(
  (resposta) => resposta,
  (erro) => {
    const status = erro.response?.status;
    if (status === 401) erro.mensagem = "Sua sessão acabou. Entre de novo.";
    else if (status === 403) erro.mensagem = "Você não tem permissão para isso.";
    else if (status === 429) erro.mensagem = "Muitas consultas. Tente de novo em instantes.";
    else erro.mensagem = "Não foi possível falar com o servidor. Tente de novo.";
    console.error(erro);
    return Promise.reject(erro);
  },
);

// Rotas abaixo são o formato esperado; ajustar quando o backend definir o contrato.
export async function buscarLinhas(): Promise<Linha[]> {
  if (PREVIEW) return linhasExemplo;
  return (await api.get<Linha[]>("/linhas")).data;
}

export async function buscarPrevisoes(servico: string, stopId: string): Promise<PrevisaoOnibus[]> {
  if (PREVIEW) return previsoesExemplo(stopId);
  return (await api.get<PrevisaoOnibus[]>("/previsao", { params: { servico, stop_id: stopId } })).data;
}
