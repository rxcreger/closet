-- Only for a project that already has the item_categories table. For a brand-new Supabase project, use supabase/setup.sql instead.
-- Subcategories and the Jumpsuits category. Run once in Supabase > SQL Editor so category and
-- subcategory changes made on item pages sync across devices.
alter table public.item_categories add column if not exists subcategory text;
alter table public.item_categories drop constraint if exists item_categories_category_check;
alter table public.item_categories add constraint item_categories_category_check
  check (category in ('tops','bottoms','dresses','jumpsuits','outerwear','shoes','bags','accessories','swimwear','other'));

-- Pieces deleted from the closet (so a delete stays deleted on every device). Used by /api/deleted.
create table if not exists public.deleted_items (
  item_id     text primary key,
  deleted_at  timestamptz not null default now()
);
alter table public.deleted_items enable row level security;
