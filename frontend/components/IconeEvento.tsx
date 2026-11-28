// Ícones de frontend/identidade/icones/, em linha para herdarem a cor do texto.
const desenhos = {
  "ao-vivo": (<><circle cx="12" cy="12" r="2.5" /><path d="M7.8 7.8a6 6 0 0 0 0 8.4M16.2 7.8a6 6 0 0 1 0 8.4M5 5a10 10 0 0 0 0 14M19 5a10 10 0 0 1 0 14" /></>),
  atraso: (<><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3.5 2" /></>),
  "buraco-intervalo": (<><circle cx="4.5" cy="12" r="2.5" /><circle cx="19.5" cy="12" r="2.5" /><path d="M9.5 12h.5M14 12h.5" /></>),
  comboio: (<><rect x="2.5" y="7" width="8.5" height="9" rx="2" /><rect x="13" y="7" width="8.5" height="9" rx="2" /><path d="M5 19v-1M9 19v-1M15 19v-1M19 19v-1M2.5 11.5H11M13 11.5h8.5" /></>),
  "mudanca-itinerario": (<><path d="M4 19c0-9 16-5 16-14" /><path d="M15.5 5H20v4.5" /><path d="M4 5v4M4 12v.5" /></>),
  ponto: (<><path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z" /><circle cx="12" cy="9.5" r="2.5" /></>),
  veiculo: (<><rect x="5" y="3" width="14" height="15" rx="3" /><path d="M5 11h14M8 21v-3M16 21v-3M8.5 14.5h.5M15 14.5h.5" /></>),
  "viagem-nao-saiu": (<><circle cx="12" cy="12" r="9" /><path d="M5.6 5.6l12.8 12.8" /></>),
} as const;

export type NomeIcone = keyof typeof desenhos;

export function IconeEvento({ nome, className = "size-4 shrink-0 text-cinza-texto" }: { nome: NomeIcone; className?: string }) {
  return (
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" className={className}>
      {desenhos[nome]}
    </svg>
  );
}
