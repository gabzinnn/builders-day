"use client";

// Atalho para o Bora: um onibuszinho fixo no canto de baixo à esquerda (o botão de acessibilidade fica à direita).
// Ao passar o cursor (ou focar pelo teclado), o ônibus "anda": balança, as rodas giram, sai um vento atrás,
// e abre o balão "Fale com a nossa IA". No celular não há cursor: o selo "IA" fica sempre à vista.
// Com movimento reduzido no sistema, nada se mexe; o balão aparece direto.
export function BotaoBora({ onAbrir }: { onAbrir: () => void }) {
  return (
    <button type="button" onClick={onAbrir} aria-label="Fale com a nossa IA: abrir o Bora, o assistente de rotas"
      className="bora-fab group fixed bottom-4 left-4 z-[1900] flex items-center gap-3 rounded-full focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-azul-noite">
      <span className="relative grid size-16 place-items-center rounded-full bg-amarelo-sol shadow-lg ring-4 ring-white transition-transform duration-300 group-hover:scale-105 group-focus-visible:scale-105 motion-reduce:transition-none">
        <span aria-hidden="true" className="bora-vento absolute left-1 top-1/2 flex -translate-y-1/2 flex-col gap-1">
          <span className="block h-0.5 w-3 rounded bg-azul-noite/60" /><span className="block h-0.5 w-2 rounded bg-azul-noite/60" /><span className="block h-0.5 w-3 rounded bg-azul-noite/60" />
        </span>
        <svg viewBox="0 0 48 32" className="bora-onibus h-8 w-12" aria-hidden="true">
          <rect x="3" y="3" width="40" height="21" rx="5" fill="var(--azul-rio)" />
          <rect x="7" y="7" width="7" height="7" rx="1.5" fill="#fff" opacity=".95" />
          <rect x="16" y="7" width="7" height="7" rx="1.5" fill="#fff" opacity=".95" />
          <rect x="25" y="7" width="7" height="7" rx="1.5" fill="#fff" opacity=".95" />
          <path d="M35 7h3.5a2 2 0 0 1 2 2v5H35z" fill="#fff" opacity=".95" />
          <rect x="3" y="17" width="40" height="2" fill="var(--azul-noite)" opacity=".35" />
          <circle cx="42" cy="20" r="1.4" fill="var(--amarelo-sol)" />
          <g className="bora-roda" style={{ transformOrigin: "13px 25px" }}><circle cx="13" cy="25" r="4.2" fill="var(--azul-noite)" /><path d="M13 21.5v7M9.5 25h7" stroke="#fff" strokeWidth="1.2" /></g>
          <g className="bora-roda" style={{ transformOrigin: "34px 25px" }}><circle cx="34" cy="25" r="4.2" fill="var(--azul-noite)" /><path d="M34 21.5v7M30.5 25h7" stroke="#fff" strokeWidth="1.2" /></g>
        </svg>
        <span aria-hidden="true" className="absolute -right-1 -top-1 rounded-full bg-azul-noite px-1.5 py-0.5 text-[10px] font-bold leading-none text-white ring-2 ring-white">IA</span>
      </span>
      <span aria-hidden="true"
        className="bora-balao pointer-events-none relative hidden rounded-cartao rounded-bl-none bg-azul-noite px-4 py-2 text-left text-white shadow-lg sm:block">
        <b className="block text-sm">Fale com a nossa IA</b>
        <span className="text-xs text-azul-claro">O Bora acha a sua rota conversando</span>
      </span>
    </button>
  );
}
