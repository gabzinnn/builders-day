-- Cadastro do passageiro com nome e CPF (aprovado pelo Gabriel em 28/11, pedido do Antonio; docs/seguranca-lgpd.md).
-- Nome e CPF ficam só no Supabase Auth (user_metadata), nunca na nossa tabela. A tela confere tudo antes de enviar,
-- e este gatilho confere de novo no banco: quem chamar a API do Auth direto também não passa com CPF inválido ou repetido.
-- Aplicar uma vez no SQL Editor do Supabase (idempotente). Contas de operador, sem nome e CPF no cadastro, não mudam.

create or replace function public.cpf_valido(cpf text) returns boolean
language plpgsql immutable set search_path = '' as $$
declare
  d text := regexp_replace(coalesce(cpf, ''), '[^0-9]', '', 'g');
  soma int; resto int; i int;
begin
  if length(d) <> 11 or d ~ '^(.)\1{10}$' then return false; end if;      -- 11 dígitos e não todos iguais
  soma := 0;
  for i in 1..9 loop soma := soma + substr(d, i, 1)::int * (11 - i); end loop;
  resto := (soma * 10) % 11; if resto = 10 then resto := 0; end if;
  if resto <> substr(d, 10, 1)::int then return false; end if;           -- 1º dígito verificador
  soma := 0;
  for i in 1..10 loop soma := soma + substr(d, i, 1)::int * (12 - i); end loop;
  resto := (soma * 10) % 11; if resto = 10 then resto := 0; end if;
  return resto = substr(d, 11, 1)::int;                                  -- 2º dígito verificador
end $$;

create or replace function public.confere_cadastro_passageiro() returns trigger
language plpgsql security definer set search_path = '' as $$
declare
  nome text := regexp_replace(btrim(coalesce(new.raw_user_meta_data->>'nome', '')), '\s+', ' ', 'g');
  cpf text := regexp_replace(coalesce(new.raw_user_meta_data->>'cpf', ''), '[^0-9]', '', 'g');
begin
  if not (new.raw_user_meta_data ? 'cpf' or new.raw_user_meta_data ? 'nome') then return new; end if;
  if length(nome) < 5 or length(nome) > 80 or nome !~ '^[[:alpha:]'' .-]+$' or nome !~ ' ' then
    raise exception 'Nome inválido: escreva nome e sobrenome, só com letras.';
  end if;
  if not public.cpf_valido(cpf) then raise exception 'CPF inválido.'; end if;
  if exists (select 1 from auth.users u where u.id <> new.id and u.raw_user_meta_data->>'cpf' = cpf) then
    raise exception 'CPF já cadastrado.';
  end if;
  new.raw_user_meta_data := new.raw_user_meta_data || jsonb_build_object('nome', nome, 'cpf', cpf);   -- guarda limpo
  return new;
end $$;

drop trigger if exists confere_cadastro_passageiro on auth.users;
create trigger confere_cadastro_passageiro
  before insert or update of raw_user_meta_data on auth.users
  for each row execute function public.confere_cadastro_passageiro();
