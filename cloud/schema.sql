-- Sariema Notícias: base inicial do armazenamento em nuvem.
-- Execute no SQL Editor do Supabase somente após criar o projeto.
create extension if not exists pgcrypto;

create table if not exists public.sariema_materias (
  id uuid primary key default gen_random_uuid(),
  slug text not null unique,
  titulo text not null,
  status text not null default 'rascunho'
    check (status in ('rascunho','publicado','lixeira','agendada')),
  conteudo jsonb not null default '{}'::jsonb,
  criado_em timestamptz not null default now(),
  atualizado_em timestamptz not null default now()
);

create index if not exists sariema_materias_status_idx
  on public.sariema_materias(status);
create index if not exists sariema_materias_atualizado_idx
  on public.sariema_materias(atualizado_em desc);

alter table public.sariema_materias enable row level security;

-- O navegador não recebe a chave service_role. Todas as operações passam
-- pelo Worker, que valida a sessão Supabase antes de acessar o banco.
revoke all on public.sariema_materias from anon, authenticated;
grant select, insert, update, delete on public.sariema_materias to service_role;

