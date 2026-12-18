-- Tag and size changes made on item pages. Run once in Supabase > SQL Editor. (Safe to run again.)
create table if not exists public.item_tags (
  item_id     text primary key,
  tags        text[] not null default '{}',
  updated_at  timestamptz not null default now()
);
create table if not exists public.item_sizes (
  item_id     text primary key,
  size        text not null default '' check (size in ('', 'XXS', 'XS', 'S', 'M', 'L', 'XL', '0', '1', '2', '3', '4', '5', '6', '7', '8', '9', '10')),
  updated_at  timestamptz not null default now()
);
-- No policies: only the server (service role key, in /api/tags and /api/sizes) can read or write them.
alter table public.item_tags enable row level security;
alter table public.item_sizes enable row level security;
