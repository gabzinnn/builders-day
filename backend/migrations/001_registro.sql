-- Registro de eventos, triagens e decisões (app/registro.py) no Supabase.
-- eventos e decisoes têm as colunas exatas de eventos.csv e decisoes.csv (docs/desafio/modelos-de-entrega).
-- Horários ficam como texto ISO UTC terminando em Z, igual aos CSVs.
-- Aplicar uma vez: psql "$SUPABASE_DB_URL" -f migrations/001_registro.sql (idempotente).
-- LGPD: o único dado pessoal é "operador", um rótulo curto ("Ana (time)"), nunca o e-mail.

create table if not exists public.eventos (
  id_evento       text primary key check (length(id_evento) <= 64),
  detectado_em    text not null,
  tipo            text not null check (length(tipo) <= 32),
  servico         text not null check (length(servico) <= 32),
  id_veiculo      text check (length(id_veiculo) <= 32),
  stop_id         text check (length(stop_id) <= 32),
  descricao       text not null,
  evidencia       text not null,
  confianca       numeric not null check (confianca between 0 and 1),
  modelo_detector text not null
);

-- Saída completa do agente (parecer, passos, revisão). Interna: não vai para CSV.
create table if not exists public.triagens (
  id_evento text primary key references public.eventos on delete cascade,
  dados     jsonb not null
);

create table if not exists public.decisoes (
  id_evento         text primary key references public.eventos on delete cascade,
  avaliado_em       text,
  modelo_triagem    text,
  confianca_triagem numeric check (confianca_triagem between 0 and 1),
  recomendacao      text,
  texto_sugerido    text,
  justificativa     text,
  decisao_humana    text not null check (decisao_humana in ('aceitou', 'rejeitou', 'ajustou')),
  operador          text not null check (length(operador) <= 64),
  decidido_em       text not null,
  texto_final       text check (length(texto_final) <= 1000)
);

-- RLS ligado e nenhuma política: anon e authenticated não leem nem gravam nada.
-- Só o backend acessa, com a service role (que ignora RLS). O navegador fala só com o backend.
alter table public.eventos  enable row level security;
alter table public.triagens enable row level security;
alter table public.decisoes enable row level security;
revoke all on public.eventos, public.triagens, public.decisoes from anon, authenticated;
