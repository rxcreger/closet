-- Only if you already ran item_categories.sql before Swimwear existed: allow the new category.
alter table public.item_categories drop constraint if exists item_categories_category_check;
alter table public.item_categories add constraint item_categories_category_check
  check (category in ('tops','bottoms','dresses','outerwear','shoes','bags','accessories','swimwear','other'));
