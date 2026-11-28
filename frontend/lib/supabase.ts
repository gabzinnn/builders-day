import { createClient } from "@supabase/supabase-js";

// Só a chave pública (anon). A service role nunca vem para o navegador.
const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
const chave = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;

export const supabase = url && chave ? createClient(url, chave) : null;

// Operador = conta com app_metadata.papel = "operador" (só a service role muda isso). A tela usa para redirecionar;
// quem barra de verdade é o guard do backend (403).
export const ehOperador = (usuario: { app_metadata?: Record<string, unknown> } | null | undefined) => usuario?.app_metadata?.papel === "operador";
export const SEM_ACESSO = "/operador/login?sem-acesso=1";

// Prefeitura = conta com app_metadata.papel = "prefeitura": visão geral, relatórios e cadastro de operadores. Não é operador.
export const ehPrefeitura = (usuario: { app_metadata?: Record<string, unknown> } | null | undefined) => usuario?.app_metadata?.papel === "prefeitura";
export const SEM_ACESSO_PREFEITURA = "/prefeitura/login?sem-acesso=1";
