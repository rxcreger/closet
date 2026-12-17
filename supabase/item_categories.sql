-- Category changes made on item pages. Run once in Supabase > SQL Editor.
create table if not exists public.item_categories (
  item_id     text primary key,
  category    text not null check (category in ('tops','bottoms','dresses','outerwear','shoes','bags','accessories','swimwear','other')),
  updated_at  timestamptz not null default now()
);
-- No policies: only the server (service role key, in /api/categories) can read or write it.
alter table public.item_categories enable row level security;
