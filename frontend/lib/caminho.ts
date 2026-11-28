// Funções puras (sem React, sem Supabase) da volta ao login. Testadas em lib/caminho.test.mjs (npm test).

export type AreaProtegida = { prefixo: string; login: string };

// Telas que exigem sessão e o login de cada uma. A ordem importa: o prefixo mais específico primeiro.
export const AREAS: AreaProtegida[] = [
  { prefixo: "/operador", login: "/operador/login/" },
  { prefixo: "/prefeitura", login: "/prefeitura/login/" },
  { prefixo: "/conta", login: "/conta/entrar/" },
];

const normalizar = (caminho: string) => (caminho.endsWith("/") ? caminho : `${caminho}/`);

const ehDoPrefixo = (caminho: string, prefixo: string) => normalizar(caminho).startsWith(`${prefixo}/`);

// Telas de login nunca são destino de retorno (evita laço) e nunca disparam redirecionamento.
export function ehTelaDeLogin(caminho: string): boolean {
  return AREAS.some((a) => normalizar(caminho) === a.login);
}

// Devolve a área protegida do caminho, ou null se for uma tela pública ou de login.
export function areaDoCaminho(caminho: string): AreaProtegida | null {
  if (ehTelaDeLogin(caminho)) return null;
  return AREAS.find((a) => ehDoPrefixo(caminho, a.prefixo)) ?? null;
}

// Parâmetro de retorno seguro (anti open redirect): só caminho interno que começa com uma única "/", sem
// barra invertida, caracteres de controle ou esquema. Qualquer outra coisa vira null e o login usa o destino padrão.
export function caminhoSeguro(valor: string | null | undefined): string | null {
  if (!valor || valor.length > 300) return null;
  if (!valor.startsWith("/") || valor.startsWith("//")) return null;
  if (/[\\\u0000-\u001f\u007f]/.test(valor)) return null;
  let url: URL;
  try { url = new URL(valor, "http://interno.invalido"); } catch { return null; }
  if (url.origin !== "http://interno.invalido") return null;
  const limpo = url.pathname + url.search + url.hash;
  if (ehTelaDeLogin(url.pathname)) return null;
  return limpo;
}

// Endereço do login que avisa "sessão expirou" e guarda a página de origem em ?volta=.
export function urlDoLogin(area: AreaProtegida, atual: string): string {
  const volta = caminhoSeguro(atual);
  return `${area.login}?expirou=1${volta ? `&volta=${encodeURIComponent(volta)}` : ""}`;
}
