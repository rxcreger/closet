-- Subcategories and the Jumpsuits category. Run once in Supabase > SQL Editor so category and
-- subcategory changes made on item pages sync across devices.
alter table public.item_categories add column if not exists subcategory text;
alter table public.item_categories drop constraint if exists item_categories_category_check;
alter table public.item_categories add constraint item_categories_category_check
  check (category in ('tops','bottoms','dresses','jumpsuits','outerwear','shoes','bags','accessories','swimwear','other'));
