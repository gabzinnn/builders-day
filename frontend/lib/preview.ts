// DADOS DE EXEMPLO, só para ver a tela do operador sem o backend ligado.
// Só valem com NEXT_PUBLIC_PREVIEW=1 (nunca definido no deploy). Regra do evento: nada fixo fingindo ser ao vivo.
import type { Alerta } from "./tipos";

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
];
