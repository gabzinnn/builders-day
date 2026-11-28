-- Conta do passageiro (app/conta.py): rotina e preferências de quem quis criar conta.
-- LGPD (docs/seguranca-lgpd.md): e-mail e senha ficam só no Supabase Auth. Aqui só o id da conta, a data do
-- consentimento explícito, as preferências e a rotina (pontos e horários, sem coordenada do aparelho).
-- Apagar a conta apaga esta linha (cascade) e o usuário do Auth.
-- Aplicar uma vez: psql "$SUPABASE_DB_URL" -f migrations/002_conta_passageiro.sql (idempotente).

create table if not exists public.contas_passageiro (
  user_id        uuid primary key references auth.users on delete cascade,
  consentido_em  text not null,
  preferencias   jsonb not null default '{}'::jsonb,
  rotinas        jsonb not null default '[]'::jsonb check (jsonb_array_length(rotinas) <= 10),
  atualizado_em  text not null
);

-- RLS ligado e nenhuma política: só o backend (service role) lê e grava.
alter table public.contas_passageiro enable row level security;
revoke all on public.contas_passageiro from anon, authenticated;
