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

-- ---------------------------------------------------------------------------
-- Segunda parte: módulos, imagens, usuários e histórico.
-- Só acrescenta; pode rodar de novo sem perder dados.
-- ---------------------------------------------------------------------------
alter table public.sariema_anuncios add column if not exists ativo boolean not null default true;

create table if not exists public.sariema_itens (
  id uuid primary key default gen_random_uuid(),
  modulo text not null,
  dados jsonb not null default '{}'::jsonb,
  ativo boolean not null default true,
  criado_em timestamptz not null default now(),
  atualizado_em timestamptz not null default now()
);
create index if not exists sariema_itens_modulo_idx on public.sariema_itens(modulo, ativo);

create table if not exists public.sariema_arquivos (
  id uuid primary key,
  caminho text not null unique,
  nome text not null default '',
  tipo text not null check (tipo in ('image/jpeg','image/png','image/webp')),
  tamanho integer not null check (tamanho between 1 and 8388608),
  quem text not null default '',
  ativo boolean not null default true,
  criado_em timestamptz not null default now()
);

create table if not exists public.sariema_usuarios (
  email text primary key check (email = lower(email)),
  papel text not null default 'redator' check (papel in ('dono','redator')),
  ativo boolean not null default true,
  criado_em timestamptz not null default now()
);

create table if not exists public.sariema_historico (
  id bigint generated always as identity primary key,
  quando timestamptz not null default now(),
  quem text not null,
  acao text not null,
  alvo text not null default ''
);
create index if not exists sariema_historico_quando_idx on public.sariema_historico(quando desc);

alter table public.sariema_itens enable row level security;
alter table public.sariema_arquivos enable row level security;
alter table public.sariema_usuarios enable row level security;
alter table public.sariema_historico enable row level security;
revoke all on public.sariema_itens, public.sariema_arquivos, public.sariema_usuarios, public.sariema_historico from anon, authenticated;
grant select, insert, update on public.sariema_itens, public.sariema_arquivos, public.sariema_usuarios to service_role;
-- o histórico só recebe linhas: nem a API apaga ou muda o que ficou registrado
revoke update, delete, truncate on public.sariema_historico from service_role;
grant select, insert on public.sariema_historico to service_role;

notify pgrst, 'reload schema';

-- ---------------------------------------------------------------------------
-- Terceira parte: fila do Auto Share. Só acrescenta.
-- ---------------------------------------------------------------------------
create table if not exists public.sariema_fila (
  id uuid primary key default gen_random_uuid(),
  materia uuid not null references public.sariema_materias(id),
  canal text not null check (canal in ('facebook','instagram','story','whatsapp')),
  texto text not null default '',
  arte text not null default '',
  status text not null default 'pendente' check (status in ('pendente','enviando','enviado','erro','cancelado')),
  tentativas integer not null default 0,
  aviso text not null default '',
  resultado text not null default '',
  quem text not null default '',
  criado_em timestamptz not null default now(),
  atualizado_em timestamptz not null default now(),
  unique (materia, canal)
);
create index if not exists sariema_fila_status_idx on public.sariema_fila(status, criado_em);
alter table public.sariema_fila enable row level security;
revoke all on public.sariema_fila from anon, authenticated;
grant select, insert, update on public.sariema_fila to service_role;
notify pgrst, 'reload schema';

-- ---------------------------------------------------------------------------
-- Quarta parte: painel do leitor e enquetes. Só acrescenta.
-- "quem" é um código embaralhado da conexão: não guarda o endereço IP.
-- ---------------------------------------------------------------------------
create table if not exists public.sariema_leitor (
  id uuid primary key default gen_random_uuid(),
  tipo text not null check (tipo in ('sugestao','correcao','assinante','comentario')),
  dados jsonb not null default '{}'::jsonb,
  status text not null default 'novo' check (status in ('novo','visto','aprovado','arquivado')),
  quem text not null default '',
  criado_em timestamptz not null default now()
);
create index if not exists sariema_leitor_tipo_idx on public.sariema_leitor(tipo, status, criado_em desc);
create index if not exists sariema_leitor_quem_idx on public.sariema_leitor(quem);
create table if not exists public.sariema_votos (
  enquete uuid not null references public.sariema_itens(id) on delete cascade,
  quem text not null,
  opcao smallint not null check (opcao between 1 and 5),
  criado_em timestamptz not null default now(),
  primary key (enquete, quem)
);
alter table public.sariema_leitor enable row level security;
alter table public.sariema_votos enable row level security;
revoke all on public.sariema_leitor, public.sariema_votos from anon, authenticated;
grant select, insert, update, delete on public.sariema_leitor to service_role;
grant select, insert on public.sariema_votos to service_role;
notify pgrst, 'reload schema';
