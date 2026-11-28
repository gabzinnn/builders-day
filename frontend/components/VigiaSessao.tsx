"use client";

import { useEffect } from "react";
import { exigirSessao, irParaLogin, marcarEntrada } from "@/lib/sessao";
import { supabase } from "@/lib/supabase";

// Vigia global (montado no layout): ao abrir qualquer tela protegida confere a sessão e, se ela vencer enquanto a
// pessoa está na página (SIGNED_OUT), manda para o login. Em tela pública não faz nada. Não renderiza nada.
export function VigiaSessao() {
  useEffect(() => {
    exigirSessao();
    const { data } = supabase?.auth.onAuthStateChange((evento, sessao) => {
      if (evento === "SIGNED_IN") marcarEntrada();
      if (evento === "SIGNED_OUT" || (evento === "TOKEN_REFRESHED" && !sessao)) irParaLogin();
    }) ?? { data: null };
    return () => data?.subscription.unsubscribe();
  }, []);
  return null;
}
