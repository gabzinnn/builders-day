// DADOS DE EXEMPLO, só para ver a tela do operador sem o backend ligado.
// Só valem com NEXT_PUBLIC_PREVIEW=1 (nunca definido no deploy). Regra do evento: nada fixo fingindo ser ao vivo.
import type { Agora, Conta, Modo, Rotina } from "./api";
import type { Alerta, CasoCaos } from "./tipos";

export const PREVIEW = process.env.NEXT_PUBLIC_PREVIEW === "1";

const base = { id_veiculo: "", stop_id: "", confianca: 0.8, modelo_detector: "regra-buraco-v1", problemas_guarda: [], decisao: null };

export const alertasExemplo: Alerta[] = [
  {
    ...base, id_evento: "EX-0001", detectado_em: "2026-01-03T14:08:00Z", tipo: "buraco", servico: "371", confianca: 0.88,
    descricao: "Linha 371: 24 min sem ônibus no ponto Madureira. A mediana é de 8 min.",
    evidencia: "Último ônibus a passar: EX-00012 às 13:44:10Z. Mediana de 8 min medida na última hora.",
    situacao_triagem: "ok", precisa_olho_humano: true,
    triagem: { modelo_triagem: "exemplo", confianca_triagem: 0.82, recomendacao: "avisar", nivel_comunicacao: "aviso_ativo", acao_operacional: "verificar_veiculo",
      texto_sugerido: "Linha 371 com intervalo maior que o normal no sentido Praça Tiradentes.", justificativa: "O intervalo é mais que o triplo do normal e não há ônibus previsto nos próximos 5 minutos." },
    passos: [
      { ordem: 1, ferramenta: "intervalo_no_ponto", entrada: { servico: "371", stop_id: "P6" }, resumo_saida: "24 min desde a última passagem; mediana 8 min.", erro: false },
      { ordem: 2, ferramenta: "proximas_chegadas", entrada: { stop_id: "P6" }, resumo_saida: "Nenhum veículo da 371 previsto em 15 min.", erro: false },
    ],
    revisao: { modelo_revisor: "exemplo-revisor", situacao: "ok", concorda: false, forca: 0.7, argumento: "O GPS de dois ônibus da linha ficou fora do ar por 10 min; o buraco pode ser menor do que parece.", passos: [] },
  },
  {
    ...base, id_evento: "EX-0002", detectado_em: "2026-01-03T14:05:00Z", tipo: "comboio", servico: "371", id_veiculo: "EX-00004", confianca: 0.4, modelo_detector: "regra-comboio-v1",
    descricao: "Linha 371: EX-00004 e EX-00005 passaram juntos em 3 pontos. A linha é muito frequente, então andar junto pode ser normal.",
    evidencia: "Passagens com menos de 2 min de diferença em 3 pontos seguidos.",
    situacao_triagem: "ok", precisa_olho_humano: false,
    triagem: { modelo_triagem: "exemplo", confianca_triagem: 0.55, recomendacao: "nao_avisar", nivel_comunicacao: "nenhum", acao_operacional: "nenhuma",
      texto_sugerido: "Linha 371 com ônibus próximos entre si.", justificativa: "Não muda o que o passageiro precisa fazer." },
    passos: [], revisao: null,
  },
  {
    ...base, id_evento: "EX-0003", detectado_em: "2026-01-03T14:01:00Z", tipo: "buraco", servico: "629", confianca: 0.6,
    descricao: "Linha 629: 18 min sem ônibus no ponto Irajá.", evidencia: "Mediana de 7 min.",
    situacao_triagem: "indisponivel", precisa_olho_humano: true, triagem: null, passos: [], revisao: null,
  },
  {
    ...base, id_evento: "EX-0004", detectado_em: "2026-01-03T14:12:00Z", tipo: "buraco", servico: "483", confianca: 0.9, caos: true,
    descricao: "Linha 483: 11 min sem ônibus no ponto Igrejinha. A mediana é de 4 min. (provocado pelo modo caos)",
    evidencia: "Último ônibus a passar: EX-00031 às 14:01:20Z. Mediana de 4 min medida na última hora.",
    situacao_triagem: "ok", precisa_olho_humano: false,
    triagem: { modelo_triagem: "exemplo", confianca_triagem: 0.91, recomendacao: "avisar", nivel_comunicacao: "aviso_ativo", acao_operacional: "verificar_veiculo",
      texto_sugerido: "Linha 483 com intervalo bem maior que o normal no ponto Igrejinha.", justificativa: "O intervalo é quase o triplo do normal e não há ônibus previsto logo." },
    passos: [{ ordem: 1, ferramenta: "intervalo_no_ponto", entrada: { servico: "483" }, resumo_saida: "11 min desde a última passagem; mediana 4 min.", erro: false }],
    revisao: null,
  },
];

export const casoCaosExemplo = (servico: string, motivo = ""): CasoCaos => ({
  servico, shape_id: "exemplo", stop_id: "P6", ponto: "Igrejinha", veiculos_removidos: ["EX-01234", "EX-05678", "EX-09999"],
  inicio: "2026-01-03T14:01:30Z", volta: 1, pedido_por: "você (exemplo)", buraco_previsto_vezes_o_normal: 3.1, intervalo_normal_min: 4, buraco_aparece_em_min: 5.4,
  motivo, categoria: "ocorrência na operação", impacto_min: 8, aviso: `Linha ${servico}: 3 ônibus saíram de circulação por ocorrência na operação (motivo informado pela operação: “${motivo}”). Isso deve aumentar a espera perto de Igrejinha em cerca de 8 min.`,
});

// Atraso lançado sem tirar ônibus (exemplo, sem IA).
export const ocorrenciaExemplo = (servico: string, motivo: string): CasoCaos => ({
  ...casoCaosExemplo(servico, motivo), tipo: "ocorrencia", veiculos_removidos: [], stop_id: "", ponto: "", categoria: "problema mecânico no ônibus",
  impacto_min: 15, recomendacao: "evitar_rota", interpretado_por: "regras-motivo-v1", justificativa: "Estimativa por regra da categoria (exemplo).",
  aviso: `Linha ${servico}: problema mecânico no ônibus (motivo informado pela operação: “${motivo}”). Deve atrasar cerca de 15 min; evite esta rota se puder.`,
});

// Rotina de exemplo, guardada só na memória da aba (some ao recarregar).
export const contaExemplo: Conta = { consentido_em: "", preferencias: {}, rotinas: [], atualizado_em: "" };

export const agoraExemplo = (rotinas: Rotina[], modo: Modo): Agora => ({
  modo, agora: "2026-01-03T13:15:00Z", hoje: "sab", avisos_por_email: true,
  rotinas: rotinas.map((r, i) => ({
    nome: r.nome, hoje: r.dias.includes("sab"), hora_planejada: r.hora, origem: r.origem.nome, sair_em_min: [3, 12][i % 2], sair_as: ["10:18", "10:27"][i % 2],
    proximo: { servico: r.linha ?? "371", chega_em_min: [9, 18][i % 2], chegada: ["10:24", "10:33"][i % 2] },
    depois: [{ servico: r.linha ?? "371", chega_em_min: 24 }],
    problemas: i === 0 ? [`O próximo ônibus da ${r.linha ?? "371"} só passa às 10:24, 12 min depois do seu horário (${r.hora}).`] : [],
    alternativas: i === 0 ? [{ linhas: ["383"], embarque: "Rua Cândido Benício", metros_ate_embarque: 180, onibus_em_min: 4, minutos_total: 41, chega_as: "10:56", trocas: 0 },
      { linhas: ["2336", "SP805"], embarque: "Praça Seca", metros_ate_embarque: 60, onibus_em_min: 6, minutos_total: 47, chega_as: "11:02", trocas: 1 }] : [],
    frase: `Exemplo: ${r.nome}: a ${r.linha ?? "371"} chega no ponto ${r.origem.nome} em cerca de ${[9, 18][i % 2]} minutos. Saia em ${[3, 12][i % 2]} minutos.`,
  })),
});
