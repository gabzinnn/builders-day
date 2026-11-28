// O onibuszinho do Bora: o mesmo desenho no botão fixo do canto (BotaoBora) e no topo da conversa (Bora).
// As rodas têm a classe bora-roda: giram quando o botão do canto recebe o cursor (globals.css).
export function OnibusBora({ className = "h-8 w-12" }: { className?: string }) {
  return (
    <svg viewBox="0 0 48 32" className={className} aria-hidden="true">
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
  );
}

// O rosto do Bora na conversa: o onibuszinho num círculo amarelo, ao lado de cada fala dele.
export function AvatarBora() {
  return (
    <span aria-hidden="true" className="mt-0.5 grid size-9 shrink-0 place-items-center rounded-full bg-amarelo-sol shadow-sm ring-2 ring-white">
      <OnibusBora className="h-5 w-7" />
    </span>
  );
}
