-- STROYKIT Content Studio v1.1: same Supabase project as Audience Graph.
-- Additive migration. Does NOT alter or delete nodes, edges, evidence, portrait matrix or video_metrics.
create table if not exists public.studio_projects (
  id uuid primary key default gen_random_uuid(),
  title text not null,
  product_id text not null,
  pain_code text not null,
  problem text not null,
  portrait_refs text[] not null default '{}',
  stage text not null default 'idea' check(stage in ('idea','preproduction','production','publication','analysis')),
  idea jsonb not null default '{}'::jsonb,
  preproduction jsonb not null default '{}'::jsonb,
  production jsonb not null default '{}'::jsonb,
  publication jsonb not null default '{}'::jsonb,
  analysis jsonb not null default '{}'::jsonb,
  cycle integer not null default 1 check(cycle>=1),
  parent_project_id uuid references public.studio_projects(id),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index if not exists studio_projects_updated_idx on public.studio_projects(updated_at desc);
create index if not exists studio_projects_product_idx on public.studio_projects(product_id,pain_code);
create table if not exists public.studio_events (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.studio_projects(id) on delete cascade,
  event_type text not null,
  stage text not null,
  summary text not null,
  snapshot jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);
create index if not exists studio_events_project_idx on public.studio_events(project_id,created_at desc);
alter table public.studio_projects enable row level security;
alter table public.studio_events enable row level security;
grant all on public.studio_projects to service_role;
grant all on public.studio_events to service_role;
-- Clients only access tables through the Basic-auth protected Python server.
-- Existing public.video_metrics uses strategy_id text: Content Studio saves UUID as text there.
