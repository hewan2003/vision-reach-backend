-- Fixes: "infinite recursion detected in policy for relation profiles"
-- (surfaces to clients as an HTTP 500 from PostgREST, e.g. on GET /rest/v1/profiles).
--
-- Root cause: profiles_select_admin's policy subqueries public.profiles from
-- within a policy ON public.profiles. Evaluating that subquery re-triggers
-- profiles' own SELECT policies (including profiles_select_admin itself),
-- which recurses forever. predictions_select_admin and scan_images_select_admin
-- hit the same recursive chain indirectly, since their subqueries also touch
-- profiles' RLS. This breaks EVERY client that queries these tables -- mobile
-- app login included, not just the admin app.
--
-- Fix: check is_admin via a SECURITY DEFINER function instead of a raw
-- subquery. Functions run as their owner during execution: as long as that
-- owner isn't subject to FORCE ROW LEVEL SECURITY (we never set that), the
-- owner -- and therefore this function's internal query -- bypasses RLS on
-- profiles entirely, breaking the recursive chain.

create or replace function public.is_admin(uid uuid)
returns boolean
language sql
security definer
set search_path = public
stable
as $$
  select coalesce((select p.is_admin from public.profiles p where p.id = uid), false);
$$;

drop policy if exists "profiles_select_admin" on public.profiles;
create policy "profiles_select_admin" on public.profiles
  for select using (public.is_admin(auth.uid()));

drop policy if exists "predictions_select_admin" on public.predictions;
create policy "predictions_select_admin" on public.predictions
  for select using (public.is_admin(auth.uid()));

drop policy if exists "scan_images_select_admin" on storage.objects;
create policy "scan_images_select_admin" on storage.objects
  for select using (
    bucket_id = 'scan-images' and public.is_admin(auth.uid())
  );
