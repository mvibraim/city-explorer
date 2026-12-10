# ADR-0007: Read 10 pages per search, and 6 for a dish's restaurants

Status: Accepted · Date: 2026-12-08 · Plan: `docs/plans/0001-city-travel-guide/plan.md`

## Context
Every search reads up to 15 pages, the most FR-024 allows. A guide makes 20 section searches and 20 restaurant searches (10 dishes, in English and the local language), so Haiku reads up to about 600 pages, half of them only to pick 3 restaurants per dish. The S09 eval run ran out of Anthropic credits on 2026-12-08. An earlier plan measured fewer pages on cached data before cutting. That task was dropped, because it needed the cache (S11–S14) first.

## Decision
Chose to read 10 pages per section search and 6 per restaurant search, without measuring first, because reading is the largest cost and FR-024 only sets a maximum. The overview search keeps its 5 pages. The count is a field of `Section` (`pages`), so each kind of search sets its own. `search.MAX_RESULTS` stays at 15, the spec's maximum.

Rejected:
- **Keep 15 pages:** the reading cost stays as it is.
- **Measure on cached data first:** it waits for the cache tasks.

## Consequences
A guide reads up to about 320 pages instead of about 600: fewer Haiku calls and a shorter run. Tavily charges per search, not per page, so its credits likely don't change. Rankings draw on fewer sources, so items near their section's limit can drop out of a run. In the S05 diagnostic, Dam Square ranked 14th of 15 in attractions, cycling 12th of 15 and Centrum 6th of 6 in neighborhoods. A dish's #1 restaurant now comes from at most 12 pages. Revisit if a must-include item or a #1 restaurant misses a run (NFR-003): raise the count for that kind of search.

## Amendment (2026-12-08)
In S16's eval run, Keukenhof dropped out of attractions. The engineer raised attractions to 15 pages per search, the spec's maximum, and lowered sunset spots, neighborhoods, stadiums and practical tips to 7. With 7, A'DAM Lookout dropped out of sunset spots in the next eval run, so sunset spots went back to 10. In the run after that, the reviewer found 2 weak tips among the 10 shown, one more than the eval allows, so practical tips went back to 10 too. Food, museums, sunset spots, bars and practical tips keep 10, and a dish's restaurants 6. A guide now reads up to about 327 pages. Fewer pages put Centrum (6th of 6 in neighborhoods in the S05 diagnostic) and the tips filter, which needs 10 tips left after dropping weak ones, at more risk. The spec's A-032 later dropped Keukenhof from the Amsterdam test. Attractions keep 15 anyway: 10 is untested since then, and Dam Square and cycling ranked near the limit in the S05 diagnostic.

In the next fresh eval run, Stroopwafel's #1 restaurant changed from Rudi's Original Stroopwafels to Lanskroon, with Rudi's second, so the engineer raised a dish's restaurants to 10 pages per search, like food. A guide now reads up to about 407 pages.
