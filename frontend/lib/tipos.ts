import type { Rota } from "./api";

// Formato dos alertas do backend (backend/app/routes/operador.py, `_alerta`) e do eventos.csv/decisoes.csv.
// Identificadores são sempre texto.

export type TipoEvento = "buraco" | "comboio" | "atraso" | "desvio" | "viagem_nao_realizada" | "relato_operacao";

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
  motivo_sem_parecer?: string; // por que a IA não respondeu (ex.: chave não configurada, sem crédito)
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
  motivo?: string; categoria?: string; impacto_min?: number; aviso?: string; // motivo do operador, interpretado; `aviso` vai ao passageiro
  // tipo "ocorrencia": atraso por um motivo, sem tirar ônibus (a IA interpreta e compara com o trânsito medido)
  tipo?: "ocorrencia"; modo?: "replay" | "aovivo"; recomendacao?: "seguir" | "considerar_outra" | "evitar_rota"; justificativa?: string; interpretado_por?: string;
  medicao?: { transito_vezes_o_normal?: number; minutos_a_mais_medidos?: number; viagem_tipica_min?: number };
};

// Bora, o agente do cidadão (POST /bora, público). O servidor não guarda a conversa: o histórico vem a cada pergunta.
export type TurnoBora = { papel: "cidadao" | "bora"; texto: string };
export type PreferenciasBora = { evitar_linhas: string[]; caminhada_max_m: number; prioridade: "mais_rapido" | "menos_caminhada" };
export type OpcaoBora = { servico: string; embarque: string; desembarque: string; minutos_ate_onibus: number; minutos_total: number };
// Blocos visuais da resposta do Bora (backend/app/bora_blocos.py). O modelo só escolhe quais; os números vêm dos dados.
export type EtapaViagem = { modo: "a_pe" | "espera" | "onibus"; rotulo: string; minutos: number; servico?: string };
export type TrechoAPe = { rotulo: string; de: [number, number]; para: [number, number]; metros: number; minutos: number; estimativa: boolean };
export type BlocoBora =
  | { tipo: "rota"; servico: string; minutos_total: number; rota: import("./api").Rota; a_pe: TrechoAPe[]; linha_do_tempo: EtapaViagem[] }
  | { tipo: "comparacao"; titulo: string; unidade: string; itens: { rotulo: string; valor: number }[] }
  | { tipo: "proximos"; stop_id: string; ponto: string; itens: { linha: string; minutos: number }[] }
  | { tipo: "linha"; servico: string; sentidos: { destino: string; pontos: number }[]; onibus_rodando_agora: number; avisos: string[] };

export type RespostaBora = {
  situacao: "ok" | "indisponivel" | "limite" | "texto_reprovado";
  resposta: string;              // texto para ler em voz alta; em "indisponivel" e "limite" já vem a mensagem certa
  pergunta_de_volta: boolean;    // true: o Bora está perguntando algo
  opcoes: OpcaoBora[];           // servico pode ser "371 + 638" quando há baldeação
  rotas: Rota[];                 // mesmo formato de GET /previsao/rotas, com o trecho para o mapa
  passos: Passo[];               // o que o agente consultou
  blocos?: BlocoBora[];          // o que desenhar além do texto (mapa, passo a passo, gráfico, próximos, linha)
  modelo: string; modo: string; fonte: string;
};

// Concordância entre a IA e a operadora (GET /operador/concordancia), só nas decisões das entregas. Os percentuais vêm null quando ainda não há decisão com parecer da IA.
export type Concordancia = {
  decisoes: number; com_parecer_da_ia: number; sem_parecer_da_ia: number;
  aceitou: number; ajustou: number; rejeitou: number;
  concordancia_estrita_pct: number | null;          // aceitou sem mudar nada (a meta da Prefeitura é 85%)
  concordancia_na_recomendacao_pct: number | null;  // concordou em avisar ou não avisar, mesmo ajustando o texto
  meta_prefeitura_pct: number;
  por_tipo: Record<string, { decisoes: number; concordancia_estrita_pct: number | null }>;
  revisor_discordou: number; operadora_deu_razao_ao_revisor: number;
};

