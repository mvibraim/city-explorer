# Plan: 0014-city-travel-guide

Approved: 2026-12-21 at commit `8797d247c7fef865f5f0c3295e0c273245fbeaf9`
Sources: `docs/specs/0001-city-travel-guide.md`, as amended on 2026-12-21 (A-057)

The engineer's answers of 2026-12-21:
- A food whose name is another food's name plus a serving, size, filling or flavor is the same food (1A). In Munich, Leberkäse roll merges into Leberkäse, and Spätzle into Cheese spätzle. This is BR-024 as written, so the spec doesn't change.
- The full uncached evals run at the audit. S02 runs only AC-065's fixed case uncached, 3 times (2A).

Postman: `none — the agent is a terminal app with no HTTP API (approved 2026-12-07)`

## Goal
**Goal:**
- Food shows up to 15 foods, the sweets the city is known for included (FR-011, FR-027).
- Food never shows the same food twice (BR-024).

**Out of scope:**
- Any other section, and the Amsterdam must-include lists.
- Q-001 to Q-003 stay open.

The spec holds every requirement, so this plan adds none. A task covers each one the change needs.

## Measured before planning (2026-12-21, from the cache, no service called)
- Both food searches, their page reads and their name groups are cached for 8 cities: Amsterdam, Barcelona (in Catalan), Madrid, Málaga, Munich, Paris, Rome and Venice. The searches expire 30 days after they were saved, around 2027-01-20.
- With both searches, Amsterdam's must-include foods rank 1st (Stroopwafel), 3rd (Apple pie) and 4th (Bitterballen). Winkel 43 and Rudi's stay first (AC-003, AC-004).
- Madrid ranks Churros with chocolate 1st and Churros 9th. Merging the two by hand and ranking again gave one item, still 1st, and Grilled pig's ear took the 15th place.
- Munich ranks Leberkäse 7th and Leberkäse roll 14th, and Cheese spätzle 11th and Spätzle 16th.
- `group_names` already keeps Bitterballen and Croquettes apart (Amsterdam), and Croissant and Pain au chocolat (Paris).
- A ranking holds 126 to 226 foods.

## Test commands
- Unit: `uv run pytest tests/unit`
- Integration: `uv run pytest tests/integration`
- Build / lint: `uv run ruff check .`, `uv run ruff format --check .`, `uv lock --check` and `uv build`
- Evals: `uv run pytest evals`. They call the real services with the keys in `.env` and spend credits.
  - **During a task:** `$env:EVAL_RUNS=1; uv run pytest evals` with the cache on, each case passing 1 of 1 runs. Build the Amsterdam guide first (each task's extra checks), so the evals replay it.
  - **At audit:** `$env:NO_CACHE=1; Remove-Item Env:EVAL_RUNS -ErrorAction Ignore; uv run pytest evals`, each case passing 3 of 3 runs (NFR-003). Expect about 183 Tavily searches (147 today, plus 12 per run), at least 110 more for Instagram, and over 25 minutes.
  - **When an uncached run fails:** report the failure and its likely cause, and stop. Don't go on to a cached replay until the engineer decides.

## Decisions
- Relied on:
  - [ADR-0001: Build the guide with a fixed research pipeline](../../adr/0001-fixed-research-pipeline.md): the merge is one more fixed step, where Claude only judges which foods are the same.
  - [ADR-0002: Use Python 3.15, LangChain and two Claude models](../../adr/0002-python-langchain-claude.md): the merge is one Opus call through `ask_opus`.
  - [ADR-0006: Cache the services' answers on disk](../../adr/0006-cache-service-answers-on-disk.md): S01 changes no prompt text. S02 adds a new kind, `food_repeats`.
  - [ADR-0007: Read 10 pages per search](../../adr/0007-fewer-pages-per-search.md): each food search reads 10 websites.
  - [ADR-0010: Research each section with a fixed list of searches](../../adr/0010-searches-for-what-makes-a-city-distinct.md): food gets a second fixed query that names no item. Gifts got theirs the same way in plan 0009, with no new ADR.
- Engineering choices, named in task scopes:
  - Food's `guidance` doesn't change. It already asks for sweets, and changing it would read every food page again (S01).
  - Repeats are found by a second Opus call after the ranking, not by the grouping prompt, because BR-024 keeps the name of the higher-ranked food (S02).
  - That call sees the whole ranking, not only its top, so a low-ranked repeat's mentions count too (S02).
  - A `Section.merges_repeats` flag, true only for food, like `merges_tours` for stadiums (S02).
  - The prompt's examples are not AC-065's foods, so the eval tests the rule and not the example (S02).

## Tasks
### S01: Search for sweets and show 15 foods
- **Status:** `DONE`
- **Measured:** 2026-12-21.
  - **15 foods:** Stroopwafel, Poffertjes, Dutch apple pie, Bitterballen, Stamppot, Raw herring, Dutch fries, Dutch pancakes, Croquettes, Rijsttafel, Pea soup, Oliebollen, Kibbeling, Van Stapele warm chocolate cookie and Dutch cheese. Winkel 43 and Rudi's are first (AC-003, AC-004), and page 1 holds the index.
  - **Build, in two runs:** the first stopped when the Anthropic credit ran out, after 1 min 37 s: Claude 94 asked and 504 from the cache, Tavily 14 and 75, Google 10 and 169. The second finished in 2 min 0 s: Claude 11 asked and 587 from the cache, Tavily 0 and 93, Google 3 and 246.
  - **Guide:** 15 pages, 5.5 MB.
  - **Checks:** 461 unit and integration tests passed, and 50 evals with `EVAL_RUNS=1` in 1 min 40 s.
- **Covers:** FR-011, FR-025, FR-026, FR-027, AC-002, AC-064
- **Depends on:** none (`main` at `8797d24` plus this plan)
- **Branch:** `feat/0014-city-travel-guide-s01-sweets`
- **Scope:** food runs one search, "traditional food to try in {city}", and shows 10 foods, so it misses many of the sweets a city is known for (A-057).
  - **`city_explorer/sections.py`:** food's `queries` gain "best desserts and sweets to try in {city}", and its `limit` becomes 15. A comment cites FR-011 and A-057. `guidance` and `pages` don't change. `research_section` already merges every query's pages into one ranking, so no other code changes.
  - **Unit tests:**
    - `tests/unit/test_sections.py`: food's limit is 15 and it has its two queries. Food leaves the list of sections with one search.
    - `tests/unit/test_food.py`: the two queries, the limit, and at most 15 dishes with at most 3 restaurants each. The stub lists 14 dishes today, so it needs more than 15. Each of the two searches asks for 10 pages.
  - **Integration test (`tests/integration/test_cli_pdf.py`):** the terminal names four food searches, traditional food and sweets, each in English and Dutch (AC-064).
  - **Evals:**
    - `evals/test_food.py`: at most 15 foods.
    - `evals/test_museums.py`, the progress case: the Amsterdam guide's own food searches are two in English and two in Dutch, besides each dish's restaurant searches (AC-064).
  - **Docs:** search the repository first for other places that give the old limit or counts.
    - `README.md`: 15 foods, sweets included.
    - `docs/how-it-works.md`: food's two searches, 15 foods in the limits, 15 dishes with their own restaurant search, and about 34 food searches instead of 22 (4, plus 2 for each of 15 foods).
    - `docs/development.md`, "Evals": 61 Tavily searches for the Amsterdam guide instead of 49, 34 of them for food, the page counts, and 183 searches for the 3 uncached runs instead of 147.
    - `scripts/readme_images.py`: the comment's example becomes "Food (15)".
- **Extra checks:**
  1. Build the Amsterdam guide with the cache on: `uv run city-explorer Amsterdam`. About 5 foods are new to the cache, so expect about 10 Tavily web searches, up to 100 Haiku page reads and about 12 Opus calls, plus Google and Instagram lookups and photos. Tell the engineer this cost before starting.
  2. In that guide, check the 15 foods, the must-include foods and the #1 restaurants (AC-003, AC-004), and that page 1 still holds the index.

  Record the 15 foods, the calls asked of each service, the run time, the pages and the PDF's size on the Measured line.
- **Commit:** `feat: show the sweets a city is known for in food`

### S02: Show the same food once
- **Status:** `NOT STARTED`
- **Measured:** 2026-12-21.
  - **Merges on 8 cached cities:** Churros into Churros with chocolate, Leberkäse roll into Leberkäse and Spätzle into Cheese spätzle. The prompt was tightened once. Doubtful merges left, which the engineer kept: the other risottos into Squid ink risotto (Venice), Cheese sandwich into Dutch cheese, Mollete into Bread with tomato and olive oil, and Fried calamari into Calamari sandwich.
  - **Foods, whole ranking:** Amsterdam 126 to 113, Barcelona 156 to 127, Madrid 144 to 115, Málaga 146 to 118, Munich 214 to 180, Paris 205 to 177, Rome 130 to 116, Venice 147 to 129. The merge took 12 to 32 s.
  - **Build:** 1 min 51 s: Claude 1 asked and 598 from the cache, Tavily 0 and 93, Google 0 and 249. 15 pages, 5.5 MB, 15 foods with none repeated.
  - **Images:** every page image is under 300 KB. The social preview is 348 KB (371 KB before).
  - **Not run:** AC-065's case uncached (extra check 2), skipped on the engineer's request, and the evals with the cache on.
- **Covers:** BR-024, AC-065, NFR-023, AC-055
- **Depends on:** S01 merged
- **Branch:** `feat/0014-city-travel-guide-s02-merge-repeats`
- **Scope:** `group_names` joins the names of one item but keeps similar items apart, so Madrid shows both Churros with chocolate and Churros. Food needs a second step, after the ranking, that merges each repeat into the higher-ranked food and ranks again.
  - **`city_explorer/sections.py`:** a new flag `merges_repeats: bool = False`, true only for food, with a comment that cites BR-024. A dish's one-off restaurants section doesn't set it.
  - **`city_explorer/names.py`:** `merge_repeats(sources, groups, ranked, city)`, traced like the other steps.
    - It sends every ranked food's title, numbered from 1, to Opus with `ask_opus("food_repeats", …)`. The answer is a list of pairs: a repeat's number, and the number of the higher-ranked food it repeats.
    - The prompt states BR-024's rule: the same food under another name, or in another serving, size, filling or flavor, is a repeat. A name made of another listed food's name plus one of these is a repeat too (1A). Foods that only share an ingredient or a type are different, and so is a food known by a name of its own.
    - The titles go between markers, as data and not instructions (NFR-002). The examples are not AC-065's foods.
    - Code ignores a number outside the list and a pair that doesn't point to a higher-ranked food. It follows chains: when C repeats B and B repeats A, all three become A.
    - It returns a copy of `groups` in which every name of a repeat, and of the food it repeats, maps to the higher-ranked food's `Name`. It makes no call for an empty ranking.
  - **`city_explorer/research.py`:** a small `rank_sources(sources, section, city)` holds the grouping and the ranking. With `merges_repeats`, it then calls `merge_repeats` and ranks again. `research_section` calls it, and so does the eval, so both run the same code.
  - **`city_explorer/rank.py`:** no change. `rank_items` already counts a page once per item, at its best rank, and picks the description by BR-019.
  - **`city_explorer/cache.py`:** `food_repeats` joins Claude's kinds in `SERVICES`, so the run summary counts it.
  - **Unit tests:**
    - `tests/unit/test_names.py`: the prompt numbers the foods as data, the higher-ranked name is kept, chains are followed, bad pairs are ignored, and an empty ranking makes no call.
    - `tests/unit/test_research.py`: AC-065 with a stubbed answer. The mentions of both names count together, a page that lists both counts once, and the 16th food takes the free place. A section without the flag makes no call.
    - `tests/unit/test_sections.py`: only food has the flag.
    - `tests/unit/test_food.py` and any other test that ranks foods: stub the new call where it is used. Search first for tests that list the cache's kinds.
  - **Eval (`evals/test_merge_and_exclude.py`):** `test_the_same_food_shows_once`, AC-065's fixed case. Fixed sources go through `rank_sources` with the food section and real Opus. Churros with chocolate shows and Churros doesn't. Croissant, pain au chocolat, bitterballen and croquettes all show.
  - **Docs:**
    - `docs/how-it-works.md`: how food merges repeats ("How a section is ranked"), and the new answer in "The cache".
    - `docs/development.md`: `merge_repeats` in the trace's steps (food only), and its cost in "Evals".
    - The README images and the date under them, made with `scripts/readme_images.py` from this task's Amsterdam guide (NFR-023).
- **Extra checks,** cheapest first:
  1. With a throwaway script, kept out of the repository, run the merge on the 8 cached cities' food rankings: 8 Opus calls, a few cents. Show the engineer every merged pair, and the 15 foods before and after. **Stop** and wait for the engineer's answer before going on.
  2. Run AC-065's case uncached: `$env:NO_CACHE=1; $env:EVAL_RUNS=3; uv run pytest evals/test_merge_and_exclude.py -k same_food`, then remove both variables. That is 6 Opus calls, a few cents. It must pass 3 of 3 runs.
  3. Build the Amsterdam guide with the cache on. Expect 1 Opus call for the merge, and new searches only for the foods that take a freed place. Then make the README images and open each one. Each stays under 300 KB (NFR-019).
  4. **Hand-off:** the engineer uploads the new `docs/images/social-preview.png` under Settings > General > Social preview.

  Record the merged pairs, the 3 runs, the calls asked of each service and the merge's time on the Measured line.
- **Commit:** `feat: show the same food once`

## Risks
- **The first grouping merges the churros itself.** `group_names` could join Churros and Churros with chocolate under a name of its choice and fail AC-065. It kept them apart for Madrid. If it happens, set S02 to `BLOCKED`: that prompt is shared, so changing it asks Claude again for every section.
- **A wrong merge** hides a food the traveler would want, and the merged item may take a description of the other name (A-057). Extra check 1 of S02 shows the merges in 8 cities before the prompt is final.
- **A must-include food or a #1 restaurant drops out.** The new pages change the ranking and may change the English name each dish's restaurant search uses. The evals check AC-003 and AC-004, but only the audit's uncached runs show that every run passes (NFR-003).
- **A failed merge call** empties the food section, as a failed grouping call does today (AC-012).
- **A slower first run.** Food researches 15 foods' restaurants instead of 10, 4 at a time, and attractions wait for it. S01 measures it. Q-001 sets no limit yet.
- **Between S01 and S02,** `main` can still show a food twice, as it can today.
- **`CLAUDE.md`** will be out of date on the food steps and the eval costs. CodeHelm doesn't edit it, so the engineer updates it.
