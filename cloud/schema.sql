-- Sariema Notícias: estrutura de conteúdo em nuvem.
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
create index if not exists sariema_materias_status_idx on public.sariema_materias(status);
create index if not exists sariema_materias_atualizado_idx on public.sariema_materias(atualizado_em desc);

create table if not exists public.sariema_anuncios (
  id text primary key,
  empresa text not null,
  vaga text not null check (vaga in ('tv','topo','canto','faixa','estradas','lateral','materia','rodape','clima','guia')),
  arte text not null default '',
  link text not null default '',
  de date not null,
  ate date not null,
  valor integer not null default 0 check (valor >= 0),
  pago text not null default 'nao' check (pago in ('sim','nao')),
  criado_em timestamptz not null default now(),
  atualizado_em timestamptz not null default now(),
  check (ate >= de)
);
create index if not exists sariema_anuncios_periodo_idx on public.sariema_anuncios(de, ate);

create table if not exists public.sariema_config (
  id integer primary key default 1 check (id = 1),
  dados jsonb not null default '{}'::jsonb,
  atualizado_em timestamptz not null default now()
);
insert into public.sariema_config(id, dados) values (1, '{}'::jsonb)
on conflict (id) do nothing;

alter table public.sariema_materias enable row level security;
alter table public.sariema_anuncios enable row level security;
alter table public.sariema_config enable row level security;
revoke all on public.sariema_materias, public.sariema_anuncios, public.sariema_config from anon, authenticated;
grant select, insert, update, delete on public.sariema_materias, public.sariema_anuncios, public.sariema_config to service_role;

-- Bucket público para exibição de artes no portal. Upload e alteração só pela API
-- usando service_role, guardada como segredo no Worker.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('sariema-media', 'sariema-media', true, 8388608,
        array['image/jpeg','image/png','image/webp'])
on conflict (id) do update set
  public = excluded.public,
  file_size_limit = excluded.file_size_limit,
  allowed_mime_types = excluded.allowed_mime_types;
