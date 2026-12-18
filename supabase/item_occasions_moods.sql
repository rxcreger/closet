-- Occasion and mood changes made on item pages. Run once in Supabase > SQL Editor. (Safe to run again.)
create table if not exists public.item_occasions (
  item_id     text primary key,
  occasions   text[] not null default '{}',
  updated_at  timestamptz not null default now()
);
create table if not exists public.item_moods (
  item_id     text primary key,
  moods       text[] not null default '{}',
  updated_at  timestamptz not null default now()
);
-- No policies: only the server (service role key, in /api/occasions and /api/moods) can read or write them.
alter table public.item_occasions enable row level security;
alter table public.item_moods enable row level security;
