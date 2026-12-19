-- Ropebreak: "how everyone else did" answer stats.
-- Paste this whole file into Supabase > SQL Editor > New query, then press Run. Safe to run more than once.

create table if not exists public.answers (
  id bigserial primary key,
  game_day date not null,
  mode text not null check (mode in ('daily','bk')),
  qid text not null check (char_length(qid) <= 80),
  answer text check (answer is null or char_length(answer) <= 80),
  user_id uuid not null default auth.uid(),
  created_at timestamptz not null default now(),
  unique (game_day, mode, qid, user_id)          -- one answer per player per question per day
);
create index if not exists answers_lookup on public.answers (game_day, mode, qid);

alter table public.answers enable row level security;
drop policy if exists "players add their own answer" on public.answers;
create policy "players add their own answer" on public.answers
  for insert to anon, authenticated
  with check (user_id = auth.uid() and game_day between current_date - 1 and current_date + 1);
-- no select policy: individual rows stay private; only the totals below are public

create or replace function public.answer_stats(d date, m text, q text)
returns table (answer text, n bigint)
language sql stable security definer set search_path = public as $$
  select a.answer, count(*)::bigint from public.answers a
  where a.game_day = d and a.mode = m and a.qid = q
  group by a.answer
$$;
grant execute on function public.answer_stats(date, text, text) to anon, authenticated;
