-- Sparkers Health — Complete Supabase PostgreSQL & Storage Schema
-- Run this entire script once in the Supabase Dashboard -> SQL Editor.

-- ========== PROFILES ==========
create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  display_name varchar(100),
  sex char(1) check (sex in ('M','F','O')),
  birth_year smallint check (birth_year between 1900 and 2100),
  language varchar(5) not null default 'en',
  keep_files boolean not null default false,
  created_at timestamptz not null default now()
);

-- ========== ASSESSMENTS ==========
create table if not exists public.assessments (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  disease varchar(16) not null
    check (disease in ('diabetes','heart','kidney','liver','cancer')),
  model_key varchar(32) not null,
  model_version varchar(16) not null,
  source_type varchar(10) not null check (source_type in ('manual','pdf','image')),
  input_values jsonb not null,
  risk_prob real not null check (risk_prob between 0 and 1),
  risk_level varchar(8) not null check (risk_level in ('low','medium','high')),
  reliability varchar(8) not null check (reliability in ('low','medium','high')),
  top_factors jsonb,
  report_date date,
  file_path text,
  file_size_kb integer,
  file_expires_at timestamptz,
  created_at timestamptz not null default now()
);

create index if not exists idx_assess_user_time
  on public.assessments (user_id, created_at desc);

create index if not exists idx_assess_user_disease
  on public.assessments (user_id, disease, created_at desc);

create index if not exists idx_assess_expiry
  on public.assessments (file_expires_at)
  where file_path is not null;

-- ========== FEEDBACK ==========
create table if not exists public.feedback (
  id uuid primary key default gen_random_uuid(),
  assessment_id uuid not null references public.assessments(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  decision varchar(8) not null check (decision in ('accept','modify','reject')),
  corrected_values jsonb,
  comment varchar(500),
  created_at timestamptz not null default now()
);

create index if not exists idx_feedback_assessment
  on public.feedback (assessment_id);

-- ========== MODEL REGISTRY ==========
create table if not exists public.model_registry (
  model_key varchar(32) not null,
  version varchar(16) not null,
  disease varchar(16) not null,
  dataset_name text,
  dataset_url text,
  n_rows integer,
  metrics jsonb,
  thresholds jsonb,
  is_active boolean not null default true,
  trained_at timestamptz not null default now(),
  primary key (model_key, version)
);

-- ========== ROW LEVEL SECURITY ==========
alter table public.profiles enable row level security;
alter table public.assessments enable row level security;
alter table public.feedback enable row level security;
alter table public.model_registry enable row level security;

drop policy if exists "own profile" on public.profiles;
create policy "own profile" on public.profiles
  for all using (auth.uid() = id) with check (auth.uid() = id);

drop policy if exists "own assessments" on public.assessments;
create policy "own assessments" on public.assessments
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

drop policy if exists "own feedback" on public.feedback;
create policy "own feedback" on public.feedback
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

drop policy if exists "registry readable" on public.model_registry;
create policy "registry readable" on public.model_registry
  for select using (true);

-- ========== AUTO-CREATE PROFILE ON SIGN-UP ==========
create or replace function public.handle_new_user()
returns trigger language plpgsql security definer set search_path = public as $$
begin
  insert into public.profiles (id, display_name)
  values (
    new.id,
    coalesce(new.raw_user_meta_data->>'display_name', split_part(new.email, '@', 1))
  );
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- ========== PRIVATE STORAGE BUCKET (2 MB cap, documents and images only) ==========
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
  'reports',
  'reports',
  false,
  2097152,
  array['application/pdf','image/webp','image/jpeg','image/png']
)
on conflict (id) do nothing;

drop policy if exists "reports read own" on storage.objects;
create policy "reports read own" on storage.objects for select
  using (bucket_id = 'reports' and (storage.foldername(name))[1] = auth.uid()::text);

drop policy if exists "reports insert own" on storage.objects;
create policy "reports insert own" on storage.objects for insert
  with check (bucket_id = 'reports' and (storage.foldername(name))[1] = auth.uid()::text);

drop policy if exists "reports delete own" on storage.objects;
create policy "reports delete own" on storage.objects for delete
  using (bucket_id = 'reports' and (storage.foldername(name))[1] = auth.uid()::text);
