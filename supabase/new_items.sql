-- Adds saving for newly uploaded pieces (Review item step). Paste into Supabase > SQL Editor and click Run. Safe to run again.
create table if not exists public.new_items (
  item_id     text primary key,
  data        jsonb not null,
  created_at  timestamptz not null default now()
);
alter table public.new_items enable row level security;

-- Public bucket for the photos of new pieces (the site is public and read-only).
insert into storage.buckets (id, name, public) values ('closet-photos', 'closet-photos', true)
on conflict (id) do update set public = true;
