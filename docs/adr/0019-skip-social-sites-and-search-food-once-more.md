# ADR-0019: Look for photos on Google Maps and the web, without social sites, and search a food once more without the city

Status: Accepted · Date: 2026-12-23 · Plan: `docs/plans/0018-city-travel-guide/plan.md`

Supersedes ADR-0008. Its sources, their order and its exact-name rule stay.

## Context
Every item outside tips has to show 3 photos (FR-008, FR-022). In the Amsterdam guide of 2026-12-23, 3 of 89 cards showed fewer, all in food: Stroopwafel (1), Dutch fries (2) and Kibbeling (2). In the cached Paris research, 4 foods were short.

Tavily gives at most 5 image links per search, also when it is asked for 10 pages. Since foods are searched with the word "food" (A-059), many of those links are from Instagram, TikTok and Facebook. These sites refuse the download, so the links are wasted.

Measured on 2026-12-23 on the 7 short foods, with one Tavily search each:
- **Without the 3 social sites:** 5 of the 7 got 3 or more photos. Croissant got 2 and Hot chocolate 1.
- **Without the city,** as "Croissant food" and "Hot chocolate food": 3 and 2 photos.
- The photos showed the right food, except one chart of éclair flavors.

## Decision
Chose to fill each item up to 3 photos in this order. Each step adds photos only while the item has fewer than 3, and an image already shown, with the same bytes, is skipped (BR-014):
- **A place:** its Google Maps photos, then web images for "<English name> <city>".
- **Any other item:** web images for "<English name> <city>", then for "<local name> <city>" when the local name differs, then the photos of a Google Maps entry whose name is exactly the item's name (BR-014).
- **A food that is still short:** web images for "<English name> food".

A food's searches with the city keep the word "food" before it (FR-029). Every web image search leaves out `instagram.com`, `tiktok.com` and `facebook.com`, with Tavily's `exclude_domains`.

The last food search is the one exception to ADR-0011 and BR-016, which name the city in every search. A food looks the same wherever it was photographed. A canal cruise or a gift may not, so other items get no such search.

Rejected:
- **Ask Tavily for 10 pages instead of 1:** it still gives at most 5 image links, from the same sites.
- **Drop the word "food":** Paris-Brest would show a bicycle race again (A-059).
- **Leave out an item with fewer than 3 photos:** the guide could lose Stroopwafel, a must-include food (AC-003).

## Consequences
Every web image search is asked again once per city, because the excluded sites are part of the cache key (ADR-0006): about 33 Tavily searches for Amsterdam. Some photos outside food may change. A food that is still short costs one more Tavily search. No search can promise 3 photos, because a website can refuse a download on any day, so an item that is still short stays and the terminal lists it (FR-023). Revisit if another site often refuses downloads, or if the search without the city shows wrong foods.
