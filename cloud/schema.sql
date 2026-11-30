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

-- ---------------------------------------------------------------------------
-- Quinta parte: estatísticas, banco de mídias e documentos. Só acrescenta.
-- ---------------------------------------------------------------------------
create table if not exists public.sariema_visitas (
  dia date not null,
  pagina text not null check (length(pagina) <= 200),
  n integer not null default 0,
  ultimo timestamptz not null default now(),
  primary key (dia, pagina)
);
alter table public.sariema_visitas enable row level security;
revoke all on public.sariema_visitas from anon, authenticated;
grant select on public.sariema_visitas to service_role;

-- soma uma visita; só aceita página que existe
create or replace function public.sariema_visita(p text) returns void
language sql security definer set search_path = '' as $f$
  insert into public.sariema_visitas as v (dia, pagina, n)
  select (now() at time zone 'America/Sao_Paulo')::date, p, 1
  where p = 'capa'
     or (p ~ '^noticia:[a-z0-9-]{1,180}$' and exists (select 1 from public.sariema_materias m where m.slug = substr(p, 9) and m.status in ('publicado','agendada')))
     or (p ~ '^anuncio:[a-z0-9]{6,16}$' and exists (select 1 from public.sariema_anuncios a where a.id = substr(p, 9)))
     or (p ~ '^tv:[0-9a-f]{12}$' and exists (select 1 from public.sariema_itens i where i.modulo = 'telas' and i.ativo and replace(i.id::text, '-', '') like substr(p, 4) || '%'))
     or (p ~ '^pagina:(anuncie|guia|busca|servicos|sobre|participe|links|leve|eventos|vagas|concursos|licitacoes|farmacias|notas|colunas|videos|podcasts|albuns|edicoes|jornal|cameras|faq|cupons|classificados|legal|futebol|equipes|enquetes|editoria/[a-z-]{2,30}|cidade/[a-z-]{2,40}|regiao/[a-z-]{2,30})$'
         and (select count(*) from public.sariema_visitas x where x.dia = (now() at time zone 'America/Sao_Paulo')::date) < 3000)
  on conflict (dia, pagina) do update set n = v.n + 1, ultimo = now();
$f$;
revoke all on function public.sariema_visita(text) from public, anon, authenticated;
grant execute on function public.sariema_visita(text) to service_role;

update storage.buckets set file_size_limit = 20971520,
  allowed_mime_types = array['image/jpeg','image/png','image/webp','audio/mpeg','video/mp4','application/pdf']
  where id = 'sariema-media';
alter table public.sariema_arquivos drop constraint if exists sariema_arquivos_tipo_check;
alter table public.sariema_arquivos add constraint sariema_arquivos_tipo_check check (tipo in ('image/jpeg','image/png','image/webp','audio/mpeg','video/mp4','application/pdf'));
alter table public.sariema_arquivos drop constraint if exists sariema_arquivos_tamanho_check;
alter table public.sariema_arquivos add constraint sariema_arquivos_tamanho_check check (tamanho between 1 and 20971520);
notify pgrst, 'reload schema';
