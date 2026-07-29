-- VisionReach initial schema: profiles, predictions, RLS, and the backend's
-- own Postgres role for the direct SQLAlchemy connection.
--
-- Run this once via the Supabase SQL editor (or `psql <superuser-connection-string> -f 0001_init.sql`).
-- This file is the source of truth for the schema going forward -- future
-- changes should land in 0002_*.sql, 0003_*.sql, etc, applied in order.

-- ---------------------------------------------------------------------------
-- profiles: 1:1 extension of auth.users, maps to src/types.ts's UserProfile
-- ---------------------------------------------------------------------------
create table public.profiles (
  id          uuid primary key references auth.users(id) on delete cascade,
  first_name  text not null default '',
  last_name   text not null default '',
  email       text not null,
  phone       text not null default '',
  dob         date,
  avatar      text not null default '',
  is_admin    boolean not null default false,
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now()
);

-- auto-create a profile row whenever a new auth user signs up, pulling
-- first_name/last_name/phone from the signUp() call's `options.data` metadata
create or replace function public.handle_new_user()
returns trigger as $$
begin
  insert into public.profiles (id, email, first_name, last_name, phone)
  values (
    new.id,
    new.email,
    coalesce(new.raw_user_meta_data->>'first_name', ''),
    coalesce(new.raw_user_meta_data->>'last_name', ''),
    coalesce(new.raw_user_meta_data->>'phone', '')
  );
  return new;
end;
$$ language plpgsql security definer;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- ---------------------------------------------------------------------------
-- predictions: one row per prediction attempt, maps to AnalysisResult /
-- DrAssessment / GlcAssessment in src/types.ts
-- ---------------------------------------------------------------------------
create table public.predictions (
  id                  uuid primary key default gen_random_uuid(),
  user_id             uuid not null references public.profiles(id) on delete cascade,
  scan_type           text not null check (scan_type in ('dr', 'glaucoma')),
  class_index         int not null,
  label               text not null,
  confidence          numeric(6,5) not null,
  recommendation      text not null,
  outcome             text not null,
  patient_id          text not null,
  exam_date           text not null,
  image_path          text not null,
  image_content_type  text not null,
  created_at          timestamptz not null default now()
);

create index predictions_user_id_idx on public.predictions(user_id, created_at desc);

-- ---------------------------------------------------------------------------
-- Row-level security
-- ---------------------------------------------------------------------------
alter table public.profiles enable row level security;
alter table public.predictions enable row level security;

create policy "profiles_select_own" on public.profiles
  for select using (auth.uid() = id);

create policy "profiles_update_own" on public.profiles
  for update using (auth.uid() = id);

-- admins can read every profile (needed by the admin app's predictions list, which joins profiles)
create policy "profiles_select_admin" on public.profiles
  for select using (
    exists (select 1 from public.profiles p where p.id = auth.uid() and p.is_admin)
  );

create policy "predictions_select_own" on public.predictions
  for select using (auth.uid() = user_id);

create policy "predictions_select_admin" on public.predictions
  for select using (
    exists (select 1 from public.profiles p where p.id = auth.uid() and p.is_admin)
  );

-- Deliberately NO insert/update/delete policy for the "authenticated" role on
-- predictions. With RLS enabled and no matching policy, authenticated/anon
-- clients get zero rows affected (effectively denied) on INSERT/UPDATE/DELETE.
-- Only the backend's direct Postgres connection (backend_service role, below)
-- or the service_role key can write, so predictions can only ever be created
-- through a real inference call in backend/main.py.

-- ---------------------------------------------------------------------------
-- Storage RLS for the scan-images bucket (create the bucket itself via the
-- Supabase dashboard/Storage UI first, as "Private")
-- ---------------------------------------------------------------------------
create policy "scan_images_select_own" on storage.objects
  for select using (
    bucket_id = 'scan-images'
    and (storage.foldername(name))[1] = auth.uid()::text
  );

create policy "scan_images_select_admin" on storage.objects
  for select using (
    bucket_id = 'scan-images'
    and exists (select 1 from public.profiles p where p.id = auth.uid() and p.is_admin)
  );

-- No insert/update/delete storage policy either -- uploads only happen via
-- the backend's service-role Storage client (backend/storage.py).

-- ---------------------------------------------------------------------------
-- backend_service: the Postgres role the FastAPI backend connects as
-- directly via SQLAlchemy (see backend/db/engine.py). BYPASSRLS mirrors the
-- trust already given to the service_role key over REST -- this is the same
-- fully-trusted server-side actor, just over a different transport. Because
-- RLS is bypassed, every user-scoped query issued through this role MUST
-- filter by user_id explicitly in Python (see backend/db/crud.py) -- Postgres
-- provides no safety net for this connection.
-- ---------------------------------------------------------------------------
create role backend_service with login password '<CHANGE ME - generate a strong password>' bypassrls;
grant usage on schema public to backend_service;
grant select, insert, update on public.profiles, public.predictions to backend_service;
