-- Brand changes made on item pages. Run once in Supabase > SQL Editor.
create table if not exists public.item_brands (
  item_id     text primary key,
  brand       text not null default '' check (char_length(brand) <= 60),
  updated_at  timestamptz not null default now()
);
-- No policies: only the server (service role key, in /api/brands) can read or write it.
alter table public.item_brands enable row level security;
