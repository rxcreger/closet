-- Jumpsuits became their own category. Run once in Supabase > SQL Editor so category changes to or from it sync.
alter table public.item_categories drop constraint if exists item_categories_category_check;
alter table public.item_categories add constraint item_categories_category_check
  check (category in ('tops','bottoms','dresses','jumpsuits','outerwear','shoes','bags','accessories','swimwear','other'));
