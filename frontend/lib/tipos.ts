// Formato dos alertas do backend (backend/app/routes/operador.py, `_alerta`) e do eventos.csv/decisoes.csv.
// Identificadores são sempre texto.

export type TipoEvento = "buraco" | "comboio" | "atraso" | "desvio" | "viagem_nao_realizada";

export type Passo = { ordem: number; ferramenta: string; entrada: Record<string, unknown>; resumo_saida: string; erro: boolean };

export type Triagem = {
  modelo_triagem: string;
  confianca_triagem: number; // 0 a 1
  recomendacao: "avisar" | "nao_avisar";
  texto_sugerido: string;
  justificativa: string;
  nivel_comunicacao: "nenhum" | "alerta_generico" | "aviso_ativo";
  acao_operacional: "segurar_veiculo" | "verificar_veiculo" | "nenhuma";
};

// Outro modelo tenta derrubar a recomendação da triagem.
export type Revisao = {
  modelo_revisor: string;
  situacao: "ok" | "indisponivel";
  concorda: boolean | null;
  forca: number | null; // 0 a 1
  argumento: string;
  passos: Passo[];
};

export type Decisao = "aceitou" | "rejeitou" | "ajustou";

export type DecisaoRegistrada = {
  decisao_humana: Decisao;
  operador: string;
  decidido_em: string;
  texto_final: string;
};

export type Alerta = {
  id_evento: string;
  detectado_em: string;
  tipo: TipoEvento;
  servico: string;
  id_veiculo: string;
  stop_id: string;
  descricao: string;
  evidencia: string;
  confianca: number; // 0 a 1, do detector
  modelo_detector: string;
  situacao_triagem: "na_fila" | "ok" | "texto_reprovado" | "indisponivel";
  triagem: Triagem | null; // null enquanto a IA não respondeu
  precisa_olho_humano: boolean;
  passos: Passo[]; // "O que o agente investigou"
  revisao: Revisao | null;
  problemas_guarda: string[];
  decisao: DecisaoRegistrada | null;
  caos?: boolean; // só nos alertas provocados pelo modo caos; os outros não têm o campo
};

// Caso do modo caos (POST e GET /operador/caos): ônibus tirados do replay para provocar um buraco.
export type CasoCaos = {
  servico: string; shape_id: string; stop_id: string; ponto: string;
  veiculos_removidos: string[]; inicio: string; volta: number; pedido_por: string;
  buraco_previsto_vezes_o_normal: number; intervalo_normal_min: number;
  buraco_aparece_em_min: number; // em minutos de horário simulado
};

