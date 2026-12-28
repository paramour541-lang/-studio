-- STROYKIT Audience Graph v1.0: factual publication metrics and user-approved change proposals.
-- Run once in Supabase SQL Editor before using the analytics import / proposal endpoints.

create table if not exists public.video_metrics (
  id text primary key,
  platform text not null,
  post_id text not null,
  post_url text not null,
  published_at timestamptz,
  measured_at timestamptz not null,
  source_type text not null check (source_type in ('platform_export','platform_api')),
  source_file text,
  portrait_id text,
  pain_code text check (pain_code is null or pain_code in (
    'Б01 · Финансовые потери','Б02 · Недостаток знаний','Б03 · Риск ошибки','Б04 · Сложность выбора',
    'Б05 · Недолговечность','Б06 · Безопасность','Б07 · Незащищённость дома','Б08 · Приватность',
    'Б09 · Время и силы','Б10 · Функциональность','Б11 · Организация','Б12 · Эстетика',
    'Б13 · Недоверие к качеству','Б14 · Сложность монтажа'
  )),
  product_id text,
  strategy_id text,
  creative_version text,
  attribution_window_days integer check (attribution_window_days is null or attribution_window_days >= 0),
  views bigint check (views is null or views >= 0),
  reach bigint check (reach is null or reach >= 0),
  average_watch_seconds numeric check (average_watch_seconds is null or average_watch_seconds >= 0),
  completion_rate_pct numeric check (completion_rate_pct is null or (completion_rate_pct >= 0 and completion_rate_pct <= 100)),
  likes bigint check (likes is null or likes >= 0),
  comments bigint check (comments is null or comments >= 0),
  shares bigint check (shares is null or shares >= 0),
  saves bigint check (saves is null or saves >= 0),
  profile_visits bigint check (profile_visits is null or profile_visits >= 0),
  link_clicks bigint check (link_clicks is null or link_clicks >= 0),
  orders bigint check (orders is null or orders >= 0),
  revenue numeric check (revenue is null or revenue >= 0),
  currency text,
  raw_metrics jsonb not null default '{}'::jsonb,
  imported_at timestamptz not null default now()
);

create index if not exists video_metrics_measured_at_idx on public.video_metrics (measured_at desc);
create index if not exists video_metrics_product_idx on public.video_metrics (product_id, platform);
create index if not exists video_metrics_strategy_idx on public.video_metrics (strategy_id, creative_version);

create table if not exists public.rule_change_proposals (
  id uuid primary key default gen_random_uuid(),
  title text not null,
  evidence_summary text not null,
  proposed_change text not null,
  expected_effect text not null,
  validation_plan text not null,
  metric_record_ids text[] not null default '{}',
  status text not null default 'pending_user_approval' check (status in ('pending_user_approval','approved_for_implementation','rejected','implemented')),
  created_at timestamptz not null default now(),
  approved_at timestamptz,
  implemented_at timestamptz
);

create index if not exists rule_change_proposals_status_idx on public.rule_change_proposals (status, created_at desc);

alter table public.video_metrics enable row level security;
alter table public.rule_change_proposals enable row level security;
-- The application uses the server-side Supabase service role key. No anon/authenticated
-- policies are created, so the browser cannot access these tables directly.
grant all on public.video_metrics to service_role;
grant all on public.rule_change_proposals to service_role;
