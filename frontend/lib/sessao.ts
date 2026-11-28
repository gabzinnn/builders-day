import type { AxiosError, AxiosInstance, InternalAxiosRequestConfig } from "axios";
import { areaDoCaminho, caminhoSeguro, urlDoLogin } from "./caminho";
import { PREVIEW } from "./preview";
import { supabase } from "./supabase";

// Ponto único da sessão expirada (docs/frontend/seguranca.md): o interceptor do axios, o vigia do layout e as telas
// protegidas chamam daqui. Tudo no navegador (site estático: sem middleware). Nunca registra token, e-mail nem CPF.

let indo = false;     // só um redirecionamento por vez
let saindo = false;   // saída de propósito (botão Sair): não é "sessão expirada"

export function marcarSaidaVoluntaria() { saindo = true; }
export function marcarEntrada() { saindo = false; indo = false; }

// Manda para o login da área em que a pessoa está, com o aviso e a página de volta. Não faz nada em tela pública,
// em tela de login (evita laço) nem em saída voluntária. Devolve true se redirecionou.
export function irParaLogin(): boolean {
  if (typeof window === "undefined" || PREVIEW || indo || saindo) return false;
  const area = areaDoCaminho(window.location.pathname);
  if (!area) return false;
  indo = true;
  const atual = window.location.pathname + window.location.search;
  supabase?.auth.signOut({ scope: "local" }).catch(() => {});   // limpa o que sobrou da sessão vencida
  window.location.replace(urlDoLogin(area, atual));
  return true;
}

// Confere a sessão ao abrir uma tela protegida. Devolve a sessão, ou null (e já redireciona) se não houver.
export async function exigirSessao() {
  if (!supabase) { irParaLogin(); return null; }
  const { data } = await supabase.auth.getSession();
  if (!data.session) { irParaLogin(); return null; }
  return data.session;
}

// Interceptor de resposta: em 401 renova a sessão e repete o pedido uma vez; se não der, vai para o login.
// Devolve a resposta do pedido repetido, ou null para o chamador seguir com o erro normal.
type ConfigRepetida = InternalAxiosRequestConfig & { _renovou?: boolean };

export async function tratarNaoAutorizado(erro: AxiosError, api: AxiosInstance) {
  const config = erro.config as ConfigRepetida | undefined;
  if (erro.response?.status !== 401 || !config) return null;
  if (config._renovou || !supabase) { irParaLogin(); return null; }   // já tentamos renovar: acabou
  config._renovou = true;
  try {
    const { data, error } = await supabase.auth.refreshSession();
    if (!error && data.session) return await api.request(config);   // o interceptor de pedido põe o token novo
  } catch (e) {
    if ((e as AxiosError)?.response) throw e;   // o pedido repetido respondeu: deixa o erro dele seguir
  }
  irParaLogin();
  return null;
}

// Depois do login: volta para a página de origem (?volta=) só se for caminho interno seguro; senão, o destino padrão.
export function destinoAposLogin(padrao: string): string {
  if (typeof window === "undefined") return padrao;
  return caminhoSeguro(new URLSearchParams(window.location.search).get("volta")) ?? padrao;
}

export function sessaoExpirouNaUrl(): boolean {
  return typeof window !== "undefined" && new URLSearchParams(window.location.search).has("expirou");
}

export const AVISO_SESSAO_EXPIROU = "Sua sessão expirou, entre de novo.";
