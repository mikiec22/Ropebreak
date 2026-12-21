-- Ropebreak: daily reminder notifications + "tomorrow's card" teaser. Run once in Supabase SQL Editor.

-- 1) Let the site save tomorrow's card a day early (so the results screen can tease it).
drop policy if exists "first visitor saves today's game" on public.daily_games;
create policy "first visitor saves today's game" on public.daily_games for insert
  with check (game_day between (now() at time zone 'America/New_York')::date
                          and (now() at time zone 'America/New_York')::date + 1);

-- 2) Push subscriptions. Nobody can read this table directly; the site only adds or removes its own.
create table if not exists public.push_subs (
  endpoint text primary key check (endpoint like 'https://%' and length(endpoint) < 1000),
  p256dh text not null check (length(p256dh) < 200),
  auth text not null check (length(auth) < 100),
  created_at timestamptz not null default now()
);
alter table public.push_subs enable row level security;
revoke all on public.push_subs from anon, authenticated;

create or replace function public.push_sub(e text, p text, a text) returns void
language sql security definer set search_path = public as $$
  insert into push_subs(endpoint, p256dh, auth) values (e, p, a)
  on conflict (endpoint) do update set p256dh = excluded.p256dh, auth = excluded.auth;
$$;
create or replace function public.push_unsub(e text) returns void
language sql security definer set search_path = public as $$
  delete from push_subs where endpoint = e;
$$;
grant execute on function public.push_sub(text, text, text), public.push_unsub(text) to anon, authenticated;

-- 3) The daily sender reads the list with a secret key (stored only in your scheduled task).
create table if not exists public.push_secret (v text not null);
alter table public.push_secret enable row level security;
revoke all on public.push_secret from anon, authenticated;
delete from public.push_secret;
insert into public.push_secret(v) values ('__SECRET__');

create or replace function public.push_list(k text) returns setof public.push_subs
language sql security definer set search_path = public as $$
  select s.* from push_subs s where exists (select 1 from push_secret where v = k);
$$;
create or replace function public.push_drop(k text, e text) returns void
language sql security definer set search_path = public as $$
  delete from push_subs where endpoint = e and exists (select 1 from push_secret where v = k);
$$;
grant execute on function public.push_list(text), public.push_drop(text, text) to anon, authenticated;
