import type { PreferenciasBora, TurnoBora } from "./tipos";

// Limites do backend (backend/app/routes/bora.py): a pergunta tem de 2 a 300 caracteres, cada turno do histórico até 400, e o histórico até 8 turnos.
export const MAX_PERGUNTA = 300;
export const MAX_TURNO = 400;
export const MAX_TURNOS = 8;

export const PREFERENCIAS_PADRAO: PreferenciasBora = { evitar_linhas: [], caminhada_max_m: 600, prioridade: "mais_rapido" };
const CHAVE = "no-ponto:bora:preferencias";
const LINHA = /^[A-Za-z0-9_-]+$/;

export const SUGESTOES = [
  "Quero ir da Praça Seca para a Saens Peña",
  "Como chego na Central do Brasil saindo de Madureira?",
];

// O histórico que vai a cada pergunta: os últimos 8 turnos, cada um cortado em 400 caracteres (a resposta do Bora pode passar disso, e o backend recusa).
export function historicoParaEnviar(turnos: TurnoBora[]): TurnoBora[] {
  return turnos.slice(-MAX_TURNOS).map((t) => ({ papel: t.papel, texto: t.texto.slice(0, MAX_TURNO) }));
}

// "383, 100 xx" -> { linhas: ["383"], invalidas: ["100 xx"] }. Até 10 linhas, só letras, números, _ e -.
export function lerLinhas(texto: string): { linhas: string[]; invalidas: string[] } {
  const partes = texto.split(/[,;\s]+/).map((p) => p.trim()).filter(Boolean);
  return { linhas: [...new Set(partes.filter((p) => LINHA.test(p)))].slice(0, 10), invalidas: partes.filter((p) => !LINHA.test(p)) };
}

// Preferências ficam só neste aparelho (localStorage); se ele não existir (janela privada, bloqueado), vale o padrão.
export function lerPreferencias(): PreferenciasBora {
  try {
    const p = JSON.parse(localStorage.getItem(CHAVE) ?? "null") as Partial<PreferenciasBora> | null;
    if (!p) return PREFERENCIAS_PADRAO;
    return {
      evitar_linhas: Array.isArray(p.evitar_linhas) ? p.evitar_linhas.filter((l) => typeof l === "string" && LINHA.test(l)).slice(0, 10) : [],
      caminhada_max_m: typeof p.caminhada_max_m === "number" ? Math.min(1500, Math.max(100, p.caminhada_max_m)) : 600,
      prioridade: p.prioridade === "menos_caminhada" ? "menos_caminhada" : "mais_rapido",
    };
  } catch { return PREFERENCIAS_PADRAO; }
}

export function guardarPreferencias(p: PreferenciasBora) {
  try { localStorage.setItem(CHAVE, JSON.stringify(p)); } catch { /* guardar é só conveniência */ }
}

export function apagarDadosDoBora() {
  try { localStorage.removeItem(CHAVE); } catch { /* sem localStorage: nada a apagar */ }
}
