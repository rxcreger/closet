-- Color changes made on item pages. Run once in Supabase > SQL Editor.
create table if not exists public.item_colors (
  item_id     text primary key,
  colors      text[] not null default '{}',
  updated_at  timestamptz not null default now()
);
-- No policies: only the server (service role key, in /api/colors) can read or write it.
alter table public.item_colors enable row level security;
