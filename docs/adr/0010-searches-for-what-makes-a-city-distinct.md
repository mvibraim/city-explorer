# ADR-0010: Research each section with a fixed list of searches, including what makes the city distinct

Status: Accepted · Date: 2026-12-09 · Plan: `docs/plans/0003-city-travel-guide-local-highlights/plan.md` · Supersedes ADR-0005

## Context
ADR-0005 gave each section a fixed list of English searches, each also run in the city's language (FR-024, FR-025). Attractions and neighborhoods got two searches, and every other section one.

In the Amsterdam guide of 2026-12-09, the engineer found no coffeeshops, and only one sky bar among the sunset spots. Replaying the cached research of 2026-12-08 and 2026-12-09 showed why:
- **Attractions:** coffeeshops were on 5 of the 59 pages read and ranked 54th of 425. The 15th attraction shown, Flower Market, ranked 26th, on 11 pages. "Top things to do" and "famous landmarks" lists rarely name what makes a city distinct, such as an activity that is legal there and banned in most places.
- **Sunset spots:** the section drew on only 18 pages. LuminAir, its one sky bar, ranked 5th on 3 pages, nearly tied with three viewpoints. Rooftop bars such as Canvas and Floor17 were on 1 or 2 pages each and ranked 22nd to 37th. A'DAM Lookout, which AC-003 requires, ranked 3rd on 7 pages.

The page reader and the ranking worked as designed: few of the pages found mentioned these things. FR-010 now also asks for what the city is famous for that travelers can find in few other places (A-038), and FR-014 already names high-up bars.

## Decision
Chose to add two searches to the fixed lists. Each search still names only a kind of thing the spec asks for, never a specific place, so it works for any city:
- **Attractions:** "top things to do in {city}", "famous landmarks in {city}" and "unique things {city} is famous for" (FR-010).
- **Sunset spots:** "best places to watch the sunset in {city}" and "best rooftop bars and sky bars to watch the sunset in {city}" (FR-014).
- **Neighborhoods:** "best neighborhoods to explore in {city}" and "where to stay in {city}", as before.
- **Every other section:** keeps its one search.

As before, each search also runs in the city's language (FR-025), and a page (same URL) found by more than one search of a section is read once and counts once.

Rejected:
- **One merged sunset search,** such as "best rooftop bars, sky bars and places to watch the sunset in {city}": rooftop bar pages would push out the viewpoint and seafront pages (FR-014). A'DAM Lookout gets its pages from general sunset lists. The engineer chose two searches (2026-12-09).
- **Two attraction searches,** "what is {city} famous for" and "unique things to do in {city}": two more searches per guide. One merged search matches both kinds of list (engineer, 2026-12-09).
- **A ninth section for local specialties:** this departs from the brief's eight sections (FR-006).
- **Searches that name an item,** such as coffeeshops or the Red Light District: this tunes the agent to Amsterdam (Q-003). ADR-0005 rejected searches that name must-include items for the same reason.
- **Follow-up searches chosen by the model:** this breaks ADR-0001's repeatable runs (as in ADR-0005).
- **More than 15 websites per search:** this breaks FR-024 (as in ADR-0005).

## Consequences
Attractions draw on pages about what the city is known for, and sunset spots on pages about rooftop bars, with no change to reading or ranking.

The costs:
- The place sections run 20 searches per guide instead of 16. A guide makes 45 Tavily searches instead of 41, and Haiku reads up to about 50 more pages: 20 for sunset spots and 30 for attractions (ADR-0007).
- "Famous for" pages also name dishes, museums and neighborhoods. BR-012 removes from attractions the ones shown in another section.
- Rooftop bar pages may push viewpoints such as A'DAM Lookout below sunset spots' limit of 5. The evals check AC-003 in every run.
- Coffeeshops are not a must-include item (A-038), so no eval checks that the new search finds them in every run.

Revisit if a section misses its must-include items, if other cities (Q-003) show that a search favors one kind of item, or if "famous for" pages fill attractions with things a traveler can't do or see.
