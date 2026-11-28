import axios from "axios";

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

// Uma função tipada por endpoint entra aqui quando o contrato do backend estiver definido.
