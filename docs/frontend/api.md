# Chamadas à API (sempre axios)

O frontend só fala com o backend (FastAPI no Railway), nunca direto com banco, IA ou API da SMTR ([D-000](../decisoes.md)).

## Regras

- **Toda chamada passa pelo cliente axios de `lib/api.ts`.** Nada de `fetch` ou `axios.get` espalhado em página ou componente.
- Cada endpoint vira uma **função com nome e tipo** em `lib/api.ts`. A página chama `buscarPrevisao(...)`, não monta URL.
- **Antes de pedir um endpoint novo**, veja se uma função de `lib/api.ts` ou uma rota de `backend/app/routes/` já entrega o dado, ou quase. Um parâmetro opcional ou um campo a mais costuma bastar ([boas-praticas.md](../boas-praticas.md#reusar-antes-de-criar)).
- O endereço do backend vem de `NEXT_PUBLIC_API_URL`. Ele é público, então só endereço, nunca chave.
- Os **interceptors** fazem o que se repete: colocar o token do operador, tratar 401 e 403, e trocar erro técnico por mensagem em português.

## Como fica o `lib/api.ts`

```ts
import axios from "axios";
import { supabase } from "./supabase"; // login do operador (Supabase Auth)

export const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL,
  timeout: 10_000,
});

// Antes de cada pedido: se há operador logado, manda o token dele.
api.interceptors.request.use(async (config) => {
  const { data } = await supabase.auth.getSession();
  const token = data.session?.access_token;
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Depois de cada resposta: trata os erros num lugar só.
api.interceptors.response.use(
  (resposta) => resposta,
  (erro) => {
    const status = erro.response?.status;
    if (status === 401) {
      // No código real: tratarNaoAutorizado() (lib/sessao.ts) renova a sessão, repete o pedido e, se falhar, vai ao login da área.
      erro.mensagem = "Sua sessão expirou. Entre de novo.";
    } else if (status === 403) erro.mensagem = "Você não tem permissão para isso.";
    else if (status === 429) erro.mensagem = "Muitas consultas. Tente de novo em instantes.";
    else erro.mensagem = "Não foi possível falar com o servidor. Tente de novo.";
    return Promise.reject(erro);
  },
);

// Um endpoint = uma função tipada.
export type Previsao = { id_veiculo: string; stop_id: string; chegada_prevista: string };

export async function buscarPrevisao(servico: string, stopId: string) {
  const { data } = await api.get<Previsao[]>("/previsao", { params: { servico, stop_id: stopId } });
  return data;
}
```

Os nomes de rota e campos acima são exemplo. Use os do backend e combine qualquer mudança de formato com o Gabriel ([processo.md](../processo.md), mudar endpoint que o frontend usa é decisão grande).

## Na página

- Mostre **carregando**, **erro** (com `erro.mensagem`) e **vazio** ("Nenhum ônibus previsto nos próximos 20 min"). Nunca tela branca.
- Detalhe técnico do erro vai para o `console`, não para a tela.
- Horário chega em UTC (`...Z`). Converta para a hora do Rio só na hora de mostrar:

  ```ts
  new Intl.DateTimeFormat("pt-BR", { timeZone: "America/Sao_Paulo", timeStyle: "short" }).format(new Date(iso));
  ```

- Atualização ao vivo: repita a consulta a cada ~30 s (o que o desafio pede), não a cada segundo. O backend tem limite de requisições.
