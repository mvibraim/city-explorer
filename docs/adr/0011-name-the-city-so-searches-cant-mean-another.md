# ADR-0011: Name the city in searches by a search name that can't mean another city

Status: Accepted · Date: 2026-12-09 · Plan: `docs/plans/0005-city-travel-guide-any-city/plan.md`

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

The search name alone doesn't keep the other city's pages out (A-044), so a page is read only when it names the city's region or country (BR-018). `City.has_namesake()` is true when `search_name` differs from `name`. Only then does `City.page_is_about(text)` check the page: the text must contain what the search name adds after the name, such as "Venezuela" or "Maine", as a whole word, ignoring case.
- `research.research_section` reads only the pages that pass, so sections, tips, dishes and restaurants all skip the others.
- `writing.write_overview` writes from only the pages that pass. When none is left, it raises before calling Opus, and the guide goes without an overview.

Without a namesake, every page passes, so Amsterdam's and Valencia, Spain's pages, prompts and cached answers don't change.

Rejected:
- **The search name alone:** measured on 2026-12-09, "best museums to visit in Valencia, Venezuela" returned 10 English pages, all about Valencia, Spain. Tavily ignored ", Venezuela" (A-044).
- **A rule in the readers' prompts:** Haiku's prompt said "The guide is for {label}. If the page is clearly about another place named {city}, list nothing", and the overview prompt said the same. Measured on 2026-12-09 for Valencia, Venezuela's museums, Haiku still listed items from three pages about Valencia, Spain, two of which say "Spain" or "España". Of the 20 pages, only the 2 about Venezuela name Venezuela, so the text check keeps exactly those (A-044).
- **Tavily's `country` boost** for these cities: it only favors pages from a country and doesn't filter, so the other city's pages can still come back. It was not tested.
- **Always search with "<city>, <country>",** such as "top things to do in Amsterdam, Netherlands": every city's searches change, and the best-known cities would get different pages for no gain. All of Amsterdam's cached research would be fetched and read again, and its must-include lists checked again (NFR-003).
- **Add the country only when `find_cities` returned several matches:** what the traveler typed doesn't decide whether the web confuses the city. "Portland, Maine" gives one match, but "Portland" alone still finds Oregon's pages.
- **Work out the search name in Python from the list of matches:** Python can't know which city of a name the web means by default. Opus knows that Valencia means Spain and Portland means Oregon.

## Consequences
- A city that isn't the best-known of its name gets pages about itself, and its places get their own Maps entries.
- Such a city may get a short or empty section when the web has few pages about it. The guide shrinks instead of showing the other city's places.
- A page about the right city is skipped when it never names the region or country the way the search name writes it, such as a page that says only "Portland, ME", or "Deutschland" for Germany. Such a city gets a shorter guide, not a wrong one (A-044).
- Skipped pages are never read, so a city with a namesake costs fewer Haiku reads.
- A search name with a region or country is longer, so some pages that name only the city may rank lower in the search. This affects only the cities that need it.
- `search_name` comes from Opus, like the language does. A wrong answer, such as "Amsterdam, Netherlands" for Amsterdam, would change every search. The city eval checks Amsterdam's answer, and `find_cities` answers are cached with no expiry, so a city keeps the answer it got first.
- `City` has two more required fields, so every test that builds a `City` changes.

Revisit if a best-known city gets a qualified search name, or a lesser one shows items from its namesake anyway.
