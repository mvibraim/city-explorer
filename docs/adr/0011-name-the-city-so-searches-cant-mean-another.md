# ADR-0011: Name the city in searches by a search name that can't mean another city

Status: Proposed · Date: 2026-12-09 · Plan: `docs/plans/city-travel-guide-any-city/plan.md`

## Context
`find_cities` returns the city's English name, country and language (FR-002). Every search then names the city by its name alone:
- the section searches (`research.searches`), such as "top things to do in {city}";
- the overview search (`writing.OVERVIEW_QUERY`);
- the web photo searches (`photos.add_web_photos`), "<item> <city>";
- the Google Maps lookups (`places.find_place`, `places.add_google_photos`), "<item>, <city>".

A review on 2026-12-09 found two problems:
- **A city that shares its name with a better-known one gets the other city's pages.** For Valencia, Venezuela, "top things to do in Valencia" finds pages about Valencia, Spain. Haiku is told the guide is for Venezuela, but the pages are about Spain. Google's area bias is only a preference, so a Spanish place whose name matches would still get its Maps link.
- **Two cities of one name in one country look the same.** `City.label()` is "Portland, United States" for both Portland, Oregon and Portland, Maine. The traveler can't tell them apart when choosing, and `places.city_place` looks up the same label for both, so both get the same area and cover photos.

## Decision
Chose to give `City` two more fields, filled by the same Opus call that finds the cities:
- **`region`:** the state, province or region, only when another city of this name is in the same country, such as "Maine"; otherwise empty. `label()` shows it when present: "Portland, Maine, United States".
- **`search_name`:** the name to search with. It is the name alone when the city is the best-known city of that name, such as "Amsterdam" or "Valencia" for Valencia, Spain. Otherwise it adds the region or country, such as "Portland, Maine" or "Valencia, Venezuela".

Every web search and Google Maps lookup uses `search_name` (BR-016). The prompts that say which city the guide is for use `label()`. For Amsterdam, `search_name` is "Amsterdam" and `label()` is still "Amsterdam, Netherlands", so its searches and prompts don't change and its cached answers still apply (ADR-0006).

Rejected:
- **Always search with "<city>, <country>",** such as "top things to do in Amsterdam, Netherlands": every city's searches change, and the best-known cities would get different pages for no gain. All of Amsterdam's cached research would be fetched and read again, and its must-include lists checked again (NFR-003).
- **Add the country only when `find_cities` returned several matches:** what the traveler typed doesn't decide whether the web confuses the city. "Portland, Maine" gives one match, but "Portland" alone still finds Oregon's pages.
- **Work out the search name in Python from the list of matches:** Python can't know which city of a name the web means by default. Opus knows that Valencia means Spain and Portland means Oregon.

## Consequences
- A city that isn't the best-known of its name gets pages about itself, and its places get their own Maps entries.
- A search name with a region or country is longer, so some pages that name only the city may rank lower in the search. This affects only the cities that need it.
- `search_name` comes from Opus, like the language does. A wrong answer, such as "Amsterdam, Netherlands" for Amsterdam, would change every search. The city eval checks Amsterdam's answer, and `find_cities` answers are cached with no expiry, so a city keeps the answer it got first.
- `City` has two more required fields, so every test that builds a `City` changes.

Revisit if a best-known city gets a qualified search name, or a lesser one gets pages about its namesake anyway.
