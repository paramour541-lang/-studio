-- STROYKIT Problem Bank v0.1. Same Supabase as Audience Graph.
-- Additive: does NOT change profiles, nodes, edges, products or existing studio projects.
create table if not exists public.studio_problem_bank (
  id text primary key,
  product_id text not null,
  pain_code text not null check (pain_code ~ '^Б(0[1-9]|1[0-4])$'),
  situation text not null,
  consequence text not null default '',
  cause_status text not null default 'not_verified' check (cause_status in ('not_verified','documented','technically_verified')),
  human_interest text not null,
  creative_angles jsonb not null default '[]'::jsonb,
  portrait_refs text[] not null default '{}',
  source_type text not null check (source_type in ('matrix','buyer_review','forum','social','technical','publication','editorial')),
  source_url text not null default '',
  source_note text not null default '',
  evidence_status text not null default 'hypothesis' check (evidence_status in ('hypothesis','observed','verified')),
  state text not null default 'candidate' check (state in ('candidate','reviewed','approved','archived')),
  first_seen_at timestamptz not null default now(),
  last_seen_at timestamptz not null default now(),
  occurrence_count integer not null default 1 check (occurrence_count >= 1),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index if not exists studio_problem_bank_product_idx on public.studio_problem_bank(product_id,pain_code);
create index if not exists studio_problem_bank_state_idx on public.studio_problem_bank(state,updated_at desc);
alter table public.studio_problem_bank enable row level security;
grant all on public.studio_problem_bank to service_role;
-- Future authenticated server-side collectors may add observations, never alter portrait matrix.
