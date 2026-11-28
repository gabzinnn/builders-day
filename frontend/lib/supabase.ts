import { createClient } from "@supabase/supabase-js";

// Só a chave pública (anon). A service role nunca vem para o navegador.
const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
const chave = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;

export const supabase = url && chave ? createClient(url, chave) : null;
