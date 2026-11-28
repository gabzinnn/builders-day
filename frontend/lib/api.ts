import axios from "axios";
import { agoraExemplo, alertasExemplo, casoCaosExemplo, ocorrenciaExemplo, contaExemplo, PREVIEW } from "./preview";
import { tratarNaoAutorizado } from "./sessao";
import { supabase } from "./supabase";
import type { Alerta, CasoCaos, Concordancia, Decisao, PreferenciasBora, RespostaBora, TurnoBora } from "./tipos";

// Único lugar que fala com o backend (docs/frontend/api.md).
export const api = axios.create({ baseURL: process.env.NEXT_PUBLIC_API_URL, timeout: 15_000 });

// Rotas do operador exigem o token do login (Supabase Auth); o guard do backend confere.
api.interceptors.request.use(async (config) => {
  const token = (await supabase?.auth.getSession())?.data.session?.access_token;
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (resposta) => resposta,
  async (erro) => {
    // 401: renova a sessão e repete o pedido uma vez; se não der, lib/sessao.ts manda para o login da área.
    const repetida = await tratarNaoAutorizado(erro, api);
    if (repetida) return repetida;
    const status = erro.response?.status;
    const detalhe = erro.response?.data?.detail; // o backend responde em português e explica o que fazer
    erro.status = status;
    if (status === 401) erro.mensagem = "Sua sessão expirou. Entre de novo.";
    else if (status === 403) erro.mensagem = typeof detalhe === "string" ? detalhe : "Esta conta não tem acesso a esta área.";
    else if (status === 429) erro.mensagem = typeof detalhe === "string" ? detalhe : "Muitas consultas. Tente de novo em instantes.";
    else if (status === 404 || status === 409 || status === 502 || status === 503) erro.mensagem = typeof detalhe === "string" ? detalhe : "Não foi possível fazer isso agora.";
    else erro.mensagem = "Não foi possível falar com o servidor. Tente de novo.";
    console.error(erro);
    return Promise.reject(erro);
  },
);

// "aovivo": GPS atual da SMTR e relógio real. "replay": sábado gravado com horário simulado. A tela sempre mostra qual está ligado.
export type Modo = "aovivo" | "replay";
export type EstadoModo = { horario: string; simulado?: boolean; ultimo_minuto?: string | null; veiculos?: number; erro?: string | null };
export type Estado = { ok: boolean; modo: Modo; modos: Partial<Record<Modo, EstadoModo>> };
// lat, lng, trajeto e a posição do veículo são opcionais: o mapa só aparece quando o backend os manda.
export type Ponto = { stop_id: string; nome: string; lat?: number; lng?: number };
export type Sentido = { shape_id: string; destino: string; pontos: Ponto[]; trajeto?: [number, number][] };
export type Chegada = { id_veiculo: string; servico: string; chegada_prevista: string; minutos: number; lat?: number; lng?: number };
export type ChegadasNoPonto = { feita_em: string; stop_id: string; fonte: string; chegadas: Chegada[] };

export async function buscarEstado() {
  const dados = (await api.get<Estado>("/")).data;
  // Resposta fora do formato (página de erro, HTML, API fora): vira erro tratado na tela, em vez de quebrar a página.
  if (!dados || typeof dados !== "object" || !dados.modos || typeof dados.modos !== "object") {
    throw Object.assign(new Error("estado inválido"), { mensagem: "Não foi possível falar com o servidor agora. Tente de novo em instantes." });
  }
  return dados;
}

export type Sugestao = { servico: string; shape_id: string; stop_id: string } | null;

export async function buscarLinhas(modo: Modo) {
  return (await api.get<{ linhas: string[]; sugestao: Sugestao }>("/previsao/linhas", { params: { modo } })).data;
}

export async function buscarSentidos(servico: string) {
  return (await api.get<{ servico: string; sentidos: Sentido[] }>(`/previsao/linhas/${encodeURIComponent(servico)}`)).data.sentidos;
}

export async function buscarChegadas(stopId: string, modo: Modo) {
  return (await api.get<ChegadasNoPonto>("/previsao/ponto", { params: { stop_id: stopId, limite: 30, modo } })).data;
}

// Operador (Níveis 2 e 3). Exigem login; formato em lib/tipos.ts.
export async function buscarAlertas(): Promise<Alerta[]> {
  if (PREVIEW) return alertasExemplo;
  return (await api.get<Alerta[]>("/eventos")).data;
}

export async function registrarDecisao(idEvento: string, decisao: Decisao, textoFinal: string): Promise<void> {
  if (PREVIEW) return;
  await api.post(`/triagem/${encodeURIComponent(idEvento)}`, { decisao_humana: decisao, texto_final: textoFinal });
}

// Modo caos (só operador, só no replay): tira do replay os ônibus a caminho de um ponto da linha para provocar um buraco.
// O motivo é obrigatório: o backend interpreta e repassa ao passageiro (aviso da linha e status no card da rota).
// "remover": tira os ônibus a caminho de um ponto; "atraso": lança um atraso pelo motivo, sem tirar ônibus (a IA interpreta).
export async function provocarCaos(servico: string, motivo: string, acao: "remover" | "atraso" = "remover", onde: "replay" | "aovivo" = "replay"): Promise<CasoCaos> {
  if (PREVIEW) return acao === "atraso" ? ocorrenciaExemplo(servico, motivo) : casoCaosExemplo(servico, motivo);
  return (await api.post<CasoCaos>(acao === "atraso" ? "/operador/ocorrencia" : "/operador/caos", acao === "atraso" ? { servico, motivo, modo: onde } : { servico, motivo }, { timeout: 40_000 })).data;
}

export async function buscarCaos(): Promise<CasoCaos[]> {
  if (PREVIEW) return [];
  const { data } = await api.get<{ ativos: CasoCaos[]; ocorrencias?: CasoCaos[] }>("/operador/caos");
  return [...(data.ocorrencias ?? []), ...data.ativos];
}

// Avisos que uma pessoa da operação aprovou (aceitou ou ajustou). Nada sem decisão humana chega ao passageiro.
export type Aviso = { id_evento: string; tipo: string; stop_id: string; ponto: string; texto: string; aprovado_em: string; aprovado_por_humano: boolean };

export async function buscarAvisos(servico: string, stopId: string, modo: Modo = "replay") {
  return (await api.get<{ servico: string; modo: string; avisos: Aviso[] }>("/avisos", { params: { servico, stop_id: stopId, modo } })).data.avisos;
}

// Rotas da origem ao destino com os ônibus que estão chegando (GET /previsao/rotas): diretas ou com uma troca de linha.
export type Parada = { stop_id: string; nome: string; lat: number; lng: number; metros: number };
export type OnibusDaRota = {
  id_veiculo: string; lat?: number; lng?: number; chega_embarque: string; minutos_ate_embarque: number;
  chega_destino: string; minutos_no_onibus: number; minutos_total?: number; // minutos_total só nas rotas diretas; nas com troca vale o da rota
  estimado?: boolean; intervalo_min?: number; // sem ônibus visível agora: horário pela frequência medida no GPS (id_veiculo vem vazio)
  atraso_operacao_min?: number; // atraso informado pelo operador, já somado aos horários
  status?: StatusOnibus; // interpretação do backend com o que o detector e o operador registraram até agora
};
export type StatusOnibus = { codigo: "evitar" | "no_horario" | "transito" | "problema_veiculo" | "saiu_tarde" | "relato"; texto: string };
// Um trecho de ônibus: embarcar numa linha e descer. A rota direta tem uma perna; a com troca, duas.
export type Perna = { servico: string; destino: string; shape_id: string; embarque: Parada; desembarque: Parada; trecho: [number, number][]; onibus: OnibusDaRota[] };
export type Rota = {
  trocas: number; servico: string; destino: string; shape_id: string; embarque: Parada; desembarque: Parada;
  caminhada_m: number; minutos_total: number; trecho: [number, number][]; onibus: OnibusDaRota[];
  pernas: Perna[]; troca?: { metros: number; espera_min: number }; explicacao?: string; atraso_operacao_min?: number;
  // Só nas primeiras rotas: o caminho a pé pelas ruas (ate_embarque, troca_1, ate_destino). aproximado = linha reta, o roteador falhou.
  caminhos_a_pe?: Record<string, CaminhoAPe>;
};
export type CaminhoAPe = { coords: [number, number][]; metros: number; segundos: number; fonte: "osrm" | "google" | "reta"; aproximado: boolean };

export async function buscarRotas(origem: { lat: number; lng: number }, destino: { lat: number; lng: number }, modo: Modo) {
  const { data } = await api.get<{ rotas: Rota[]; raio_ampliado?: boolean }>("/previsao/rotas", {
    params: { origem_lat: origem.lat, origem_lng: origem.lng, destino_lat: destino.lat, destino_lng: destino.lng, modo, baldeacao: true },
    timeout: 45_000,   // o planejador com troca pode passar de 15 s na rede inteira (visto no teste de 28/11)
  });
  return { rotas: data.rotas, raioAmpliado: !!data.raio_ampliado }; // raioAmpliado: só achou aceitando andar mais (até 1 km e 1,5 km)
}

// Linhas que passam perto da origem e deixam o mais perto possível do destino (GET /previsao/linhas-perto), mesmo sem rota porta a porta.
export type ParadaAPe = Parada & { minutos_a_pe: number };
export type LinhaPerto = {
  servico: string; shape_id: string; destino: string; embarque: ParadaAPe; desembarque: ParadaAPe;
  minutos_no_onibus: number; minutos_sem_espera: number; onibus_no_ar: number;
};

export async function buscarLinhasPerto(origem: { lat: number; lng: number }, destino: { lat: number; lng: number }, modo: Modo) {
  const { data } = await api.get<{ linhas: LinhaPerto[] }>("/previsao/linhas-perto", {
    params: { origem_lat: origem.lat, origem_lng: origem.lng, destino_lat: destino.lat, destino_lng: destino.lng, modo },
  });
  return data.linhas;
}

// Bora, o agente do cidadão (público, sem login; 6 perguntas por minuto por IP). A posição só vai se a pessoa tocou em "usar minha localização".
export async function perguntarAoBora(corpo: { mensagem: string; historico: TurnoBora[]; preferencias: PreferenciasBora; posicao?: { lat: number; lng: number }; modo: Modo }): Promise<RespostaBora> {
  try {
    return (await api.post<RespostaBora>("/bora", corpo, { timeout: 45_000 })).data; // o agente consulta várias ferramentas: leva mais que as outras rotas
  } catch (e) {
    if ((e as { status?: number }).status === 429) (e as { mensagem?: string }).mensagem = "Muitas perguntas seguidas. Espere um minuto e tente de novo.";
    throw e;
  }
}

// Entregas do evento (só operador): baixa eventos.csv ou decisoes.csv do registro do deploy, nas colunas oficiais e sem os eventos do modo caos.
export async function baixarEntrega(arquivo: "eventos.csv" | "decisoes.csv"): Promise<void> {
  let blob: Blob;
  try {
    blob = (await api.get<Blob>(`/operador/exportar/${arquivo}`, { responseType: "blob" })).data;
  } catch (e) {
    // Com responseType blob, o corpo do erro também é um blob: lê o "detail" em português do backend, se houver.
    const corpo = (e as { response?: { data?: unknown } }).response?.data;
    if (corpo instanceof Blob) { try { const detalhe = JSON.parse(await corpo.text()).detail; if (typeof detalhe === "string") (e as { mensagem?: string }).mensagem = detalhe; } catch { /* corpo sem JSON */ } }
    throw e;
  }
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = arquivo;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export async function buscarConcordancia(): Promise<Concordancia> {
  return (await api.get<Concordancia>("/operador/concordancia")).data;
}


// Conta do passageiro (opcional): rotina e "quando sair". Exige login (Supabase Auth) e consentimento antes de guardar dados.
export type Lugar = { stop_id: string; nome: string };
export type Dia = "seg" | "ter" | "qua" | "qui" | "sex" | "sab" | "dom";
export type Rotina = {
  nome: string; origem: Lugar; destino: Lugar; linha: string | null; dias: Dia[]; hora: string; minutos_ate_o_ponto: number;
  avisar?: boolean; avisos_min?: number[];   // aviso por e-mail: "saia em 5 min", "saia em 3 min" (app/agenda.py no backend)
  baldeacao?: Baldeacao | null;               // segundo ônibus: o destino da rotina vira o ponto onde a pessoa desce para trocar
};
export type Baldeacao = { linha: string; embarque: Lugar; destino: Lugar; minutos_troca: number };
export type Conta = { consentido_em: string; preferencias: Partial<PreferenciasBora>; rotinas: Rotina[]; atualizado_em: string };
export type QuandoSair = {
  nome: string; hoje: boolean; hora_planejada: string; origem: string; frase: string; sair_em_min?: number | null; sair_as?: string;
  problemas?: string[];   // atraso, nenhum ônibus, ocorrência do detector ou aviso da operação na linha
  alternativas?: { linhas: string[]; embarque: string; metros_ate_embarque: number; onibus_em_min: number; minutos_total: number; chega_as: string; trocas: number }[];
  proximo: { servico: string; chega_em_min: number; chegada: string } | null; depois?: { servico: string; chega_em_min: number }[];
  // com baldeação: o segundo ônibus, quando o primeiro chega à troca e quantos min a mais esperaria saindo no ônibus anterior
  troca?: { servico: string; ponto: string; chegada: string; chega_na_troca: string; folga_min: number; sairia_antes_min: number };
};

// null = a conta existe no login, mas ainda não deu o consentimento (o backend responde 404).
export async function buscarConta(): Promise<Conta | null> {
  if (PREVIEW) return contaExemplo.consentido_em ? contaExemplo : null;
  try { return (await api.get<Conta>("/conta")).data; }
  catch (e) { if ((e as { status?: number }).status === 404) return null; throw e; }
}

export async function consentir() {
  if (PREVIEW) { contaExemplo.consentido_em = new Date().toISOString(); return contaExemplo; }
  return (await api.post<Conta>("/conta/consentimento", { aceito: true })).data;
}

export async function salvarRotinas(rotinas: Rotina[]) {
  if (PREVIEW) { contaExemplo.rotinas = rotinas; return { ...contaExemplo }; }
  return (await api.put<Conta>("/conta/rotinas", { rotinas })).data;
}

export type Agora = { modo: Modo; agora: string; hoje: Dia; avisos_por_email?: boolean; rotinas: QuandoSair[] };

export async function buscarQuandoSair(modo: Modo): Promise<Agora> {
  if (PREVIEW) return agoraExemplo(contaExemplo.rotinas, modo);
  return (await api.get<Agora>("/conta/agora", { params: { modo } })).data;
}

// Manda agora, para o e-mail do login, o aviso que o trajeto mandaria (no máximo 3 a cada 10 min).
export async function testarAviso(indice: number, modo: Modo): Promise<{ enviado: boolean; frase: string }> {
  if (PREVIEW) return { enviado: true, frase: "Exemplo: a 371 chega em 9 minutos. Saia em 3 minutos." };
  return (await api.post<{ enviado: boolean; frase: string }>(`/conta/rotinas/${indice}/teste`, null, { params: { modo } })).data;
}

export async function apagarConta() {
  if (PREVIEW) { contaExemplo.consentido_em = ""; contaExemplo.rotinas = []; return; }
  await api.delete("/conta");
}

// Área da Prefeitura (/admin/*): login com o papel "prefeitura" (guard exigir_admin), separado do operador. Somente leitura; toda resposta diz o modo.
export type ModoDados = { modo: Modo; horario_dos_dados: string };
export type BlocoAdmin =
  | { tipo: "texto"; texto: string; formato: "normal" | "boletim" }
  | { tipo: "numero"; rotulo: string; valor: number | null; unidade: string; chave: string; verificado: boolean; variacao_pct: number | null }
  | { tipo: "grafico"; titulo: string; forma: "barras" | "linhas"; unidade: string; alt: string; series: { nome: string; pontos: { rotulo: string; valor: number | null }[] }[] }
  | { tipo: "tabela"; titulo: string; colunas: string[]; linhas: (string | number | null)[][] }
  | { tipo: "mapa"; titulo: string; alt: string; marcadores: { lat: number; lng: number; rotulo: string; peso: number }[] }
  | { tipo: "fontes"; itens: { nome: string; detalhe: string }[] }
  | { tipo: "acao"; rotulo: string; acao: "abrir_fila" | "abrir_ocorrencias" | "exportar_boletim"; alvo: string };
export type RespostaChat = {
  id: string; pergunta: string; criado_em: string; modo: Modo; horario_dos_dados: string; conclusao: string; blocos: BlocoAdmin[];
  consultas: { ferramenta: string; parametros: Record<string, unknown>; resumo: string }[]; sugestoes: string[]; verificado: boolean; roteamento: string; modelo_ia?: string;
};
export type Ocorrencia = {
  id_evento: string; detectado_em: string; hora: string; tipo: string; tipo_nome: string; linha: string; id_veiculo: string; stop_id: string; ponto: string;
  lat: number | null; lng: number | null; descricao: string; evidencia: string; confianca: number; gravidade: "baixa" | "media" | "alta"; causa_provavel: string;
  ia: { situacao: string; modelo: string; recomendacao: string | null; confianca: number | null; texto_sugerido: string; justificativa: string; acao_operacional: string | null };
  revisor: { situacao: string | null; modelo: string; concorda: boolean | null; argumento: string } | null;
  humano: { decisao: string; operador: string; decidido_em: string; texto_final: string } | null;
};
export type Kpis = ModoDados & {
  precisao_2min_pct: number | null; precisao_amostra: number; ocorrencias_do_dia: number; linhas_afetadas: number; concordancia_ia_humano_pct: number | null;
  decisoes: number; meta_concordancia_pct: number; por_hora: { rotulo: string; valor: number }[]; por_tipo: Record<string, number>;
  mapa: { lat: number; lng: number; rotulo: string }[];
};
export type Incidente = { causa_provavel: string; regiao: string; ocorrencias: number; linhas: string[]; inicio: string; fim: string; gravidade: string; lat: number | null; lng: number | null; ids: string[] };
export type Recomendacao = { acao: "reforco" | "desvio" | "aviso"; linha: string; titulo: string; justificativa: string; fontes: string[] };
export type ItemAuditoria = { quando: string; tipo: "decisao" | "chat"; id: string; resumo: string; quem: string; verificado?: boolean };
export type Saude = ModoDados & {
  modo_padrao: Modo; modos: Modo[]; replay_horario: string;
  aovivo: { ultimo_minuto?: string | null; veiculos?: number; erro?: string | null; atraso_do_gps_s: number | null; falhas_24h: number;
    qualidade_ultimo_minuto: { minuto?: string; registros?: number; duplicados?: number; descartados?: number; sem_shape_id?: number; linhas_sem_shape_id?: number } };
};

// Conta de operador criada pela Prefeitura (só nome, e-mail e data; a senha nunca volta).
export type Operador = { id: string; nome: string; email: string; criado_em: string };

export const admin = {
  kpis: async () => (await api.get<Kpis>("/admin/kpis")).data,
  ocorrencias: async (filtros: { linha?: string; tipo?: string; gravidade?: string; ultimas_horas?: number }) =>
    (await api.get<ModoDados & { total: number; ocorrencias: Ocorrencia[] }>("/admin/ocorrencias", { params: filtros })).data,
  incidentes: async () => (await api.get<ModoDados & { incidentes: Incidente[] }>("/admin/incidentes")).data,
  recomendacoes: async () => (await api.get<ModoDados & { recomendacoes: Recomendacao[] }>("/admin/recomendacoes")).data,
  auditoria: async () => (await api.get<ModoDados & { trilha: ItemAuditoria[] }>("/admin/auditoria")).data,
  saude: async () => (await api.get<Saude>("/admin/saude")).data,
  boletim: async () => (await api.get<ModoDados & { texto: string; numeros: Record<string, number> }>("/admin/boletim")).data,
  perguntas: async () => (await api.get<{ perguntas: string[] }>("/admin/chat/perguntas")).data.perguntas,
  operadores: async () => (await api.get<{ operadores: Operador[] }>("/admin/operadores")).data.operadores,
  criarOperador: async (novo: { nome: string; email: string; senha: string }) => (await api.post<Operador>("/admin/operadores", novo)).data,
  perguntar: async (pergunta: string) => (await api.post<RespostaChat>("/admin/chat", { pergunta }, { timeout: 60_000 })).data,
};

// Pontos de ônibus perto de um lugar (GET /previsao/pontos-proximos), do mais perto para o mais longe.
// Metros andando pelas ruas. Com `servico`, só os pontos daquela linha (até 5 km); sem, qualquer linha (até 1,5 km).
export async function buscarPontosProximos(lugar: { lat: number; lng: number }, raio: number, limite = 20, servico?: string) {
  const { data } = await api.get<{ pontos: Parada[] }>("/previsao/pontos-proximos", {
    params: { lat: lugar.lat, lng: lugar.lng, raio: Math.round(Math.min(servico ? 5000 : 1500, Math.max(50, raio))), limite, ...(servico ? { servico } : {}) },
  });
  return data.pontos;
}
