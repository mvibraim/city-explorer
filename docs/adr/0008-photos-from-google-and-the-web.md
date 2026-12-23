# ADR-0008: Look for each item's photos on both Google Maps and the web

Status: Superseded by ADR-0019 · Date: 2026-12-09 · Plan: `docs/plans/0001-city-travel-guide/plan.md`

## Context
Each item now shows up to 3 photos (A-034). Today each kind of item has one photo source (ADR-0003). A place takes its photo from Google Maps, and nothing else is tried when Google has none. A dish, activity or event takes the first web image from one Tavily search for "<English name> <city>", and nothing else is tried when that search has none. One source often has fewer than 3 photos, so the engineer asked for both sources, to raise the chance of finding photos (A-035).

Google's place match accepts names where one contains the other (BR-009). That works for places, but not for a dish. A search for "Stroopwafel, Amsterdam" can return the shop "Van Wonderen Stroopwafels". The names would match, and the dish would show the shop's photos.

## Decision
Chose to fill each item up to 3 photos from a second source, in a fixed order:
- **A place:** its Google Maps photos first, then web images for "<English name> <city>".
- **Any other item:** web images for "<English name> <city>", then for "<local name> <city>" when the local name differs, then the photos of a Google Maps entry whose name is exactly the item's name (BR-014).

Each source adds photos only while the item has fewer than 3. An image already shown for the item, with the same bytes, is skipped.

Rejected:
- **Google first for every item:** a dish or an activity rarely has a Maps entry of its own, so its first search would usually be wasted.
- **The containment match for items that aren't places:** it gives a dish its shop's photos.

## Consequences
Places in a guide take up to 3 Google photo downloads instead of 1. Each dish, activity or event still missing photos after the web costs one more Google Places search, and some cost a second Tavily image search. Google photos are cached for 7 days and web image searches for 30 (ADR-0006), so only the first run after this change pays in full. Web photos can be weaker than Google's, such as logos, maps or small thumbnails. A place's Google photos come first for that reason. More images per item also make the PDF larger. Revisit if a guide's PDF grows too large to share, or if web photos often show the wrong thing.
