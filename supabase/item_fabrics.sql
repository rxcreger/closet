-- Fabric changes made on item pages. Run once in Supabase > SQL Editor. (Safe to run again.)
create table if not exists public.item_fabrics (
  item_id     text primary key,
  fabrics     text[] not null default '{}',
  updated_at  timestamptz not null default now()
);
-- No policies: only the server (service role key, in /api/fabrics) can read or write it.
alter table public.item_fabrics enable row level security;
