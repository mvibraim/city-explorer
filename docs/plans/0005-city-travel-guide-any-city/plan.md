# Plan: 0005-city-travel-guide-any-city

Approved: 2026-12-09 at commit `62483693132e3858ef06b47e77f6f08ef443d211` (amended twice for the blocked S01: only pages that name the city's region or country are read, BR-018)
Renamed: from `city-travel-guide-any-city` on 2026-12-10, when CodeHelm 4.9.0 began numbering plans. Its task branches and `Task: city-travel-guide-any-city/<task-id>` commits keep the old name.
Sources: `docs/specs/0001-city-travel-guide.md` (FR-002, FR-025 and AC-034 amended; BR-016 to BR-018, AC-033 to AC-036 and A-040 to A-044 added by this plan), the review of 2026-12-09 that checked whether the agent works for any city, and the engineer's request of 2026-12-09
Postman: `none — the agent is a terminal app with no HTTP API (approved 2026-12-07)`

## Goal
**Goal:** The agent works as well for any city as for Amsterdam:
- A city that shares its name with a better-known one gets pages about itself, not the other city's.
- Two cities of one name in one country can be told apart.
- Small cities that travelers visit can be found.
- Names in Japanese, Greek, Cyrillic or any other script match like Latin ones.
- Each city is searched in the language its local pages use.

Amsterdam's searches, prompts and must-include lists don't change.

**Out of scope:**
- A second test city for the whole guide: Q-003 stays open, and the engineer chose no second-city check (2026-12-09). This plan checks other cities only through `find_cities`, unit tests, and diagnostics kept out of the repo.
- Searching more than one local language per city (A-043).
- Rewording the prompts' Amsterdam examples, such as "The Nine Streets" in `names.py`. Each example only shows the form of an answer, and changing one would make every section group its names again, which costs Opus calls with no measured gain.
- The PDF's file name. Two guides for cities of the same name made on the same day share `guides/<city>-<date>.pdf`, and the second replaces the first.
- Google Maps coverage where Google has little data, such as mainland China. There, items show without links, as FR-009 allows.

This plan covers FR-002, FR-025, BR-009, BR-014, BR-016, BR-017, BR-018, AC-010, AC-011, AC-017 and AC-033 to AC-036. No requirement it touches is left uncovered.

## Test commands
- Unit: `uv run pytest tests/unit`
- Integration: `uv run pytest tests/integration`. Runs the CLI end to end with Claude, Tavily and Google stubbed, and prints a real PDF with Chromium.
- Build / lint: `uv run ruff check .` and `uv run ruff format --check .`
- Evals: `uv run pytest evals`. They call the real services with the keys in `.env` and spend credits.
  - **In each task:** first run the city evals alone (`$env:EVAL_RUNS=1; uv run pytest evals/test_city.py`), a few Opus calls and a few cents. Then run every eval with `EVAL_RUNS=1` and the cache on (`$env:EVAL_RUNS=1; uv run pytest evals`), each case passing 1 of 1 runs.
    - Expect `test_amsterdam_tips_are_practical_specific_and_varied[run1]` to fail from the cache, as the engineer accepted in S24–S26 of `0001-city-travel-guide`. This plan doesn't change tips research.
    - Any other failure sets the task to `BLOCKED`.
  - **The Amsterdam check, in each task:** count the files in `.cache/`, leaving out `.cache/cities/`, before and after the full eval run. The count must not change. A new file means one of Amsterdam's searches or prompts changed, which this plan must not do. If it changes, set the task to `BLOCKED` and list the new files' kinds.
  - **At audit:** run the city evals with `NO_CACHE=1` and the default `EVAL_RUNS=3` (`$env:NO_CACHE=1; Remove-Item Env:EVAL_RUNS -ErrorAction Ignore; uv run pytest evals/test_city.py`), each case passing 3 of 3 runs. That is about 30 Opus calls, under $1.
    - The full uncached run (`$env:NO_CACHE=1; uv run pytest evals`, about 35 minutes, 135 Tavily searches and roughly $6–10) is the engineer's choice. If every task's Amsterdam check held, Amsterdam's searches and prompts are the same as at the last audit, so the full run would retest them unchanged.

## Decisions
- [ADR-0011: Name the city in searches by a search name that can't mean another city](../../adr/0011-name-the-city-so-searches-cant-mean-another.md) (S01). New with this plan. Amended twice on 2026-12-09 before it merged: pages that don't name the city's region or country are not read (BR-018).
- [ADR-0001: Build the guide with a fixed research pipeline](../../adr/0001-fixed-research-pipeline.md): the search name and region are filled by the Opus call that already finds the city, with no new step.
- [ADR-0006: Cache the services' answers on disk](../../adr/0006-cache-service-answers-on-disk.md): `find_cities` is keyed by its schema, so each new or reworded `City` field asks Opus again once per city. Amsterdam's other keys don't change, as the Amsterdam check shows.
- [ADR-0010: Research each section with a fixed list of searches](../../adr/0010-searches-for-what-makes-a-city-distinct.md): the lists don't change; only the city's name in them does.

## Tasks
### S01: Name the city so searches can't mean another
- **Status:** `DONE` — 282 unit and integration tests pass, ruff is clean. Valencia diagnostic after the change (check 2): 2 of 20 museum pages name Venezuela and are read, both from the Spanish search; the top 5 are all in Valencia, Venezuela (Casa de los Celis, Casa de La Estrella, Valencia Art Museum, Arturo Michelena Museum, Ateneo de Valencia). The check before the change (check 1) wasn't rerun on `main`; its measurement is in the amendment of 2026-12-09 (all 10 English pages were about Valencia, Spain). City evals 4 of 4 and all evals with `EVAL_RUNS=1` 35 of 36; the one failure is the expected `test_amsterdam_tips_are_practical_specific_and_varied[run1]`. The Amsterdam check held: the eval run added no files to `.cache/` (the only new files, 1 `name_groups` and 2 `page_reads`, are from the Valencia diagnostic).
- **Covers:** FR-002, BR-016, BR-018, AC-010, AC-033, AC-034; ADR-0011
- **Depends on:** none (`main` at `d7ce58a`)
- **Branch:** `feat/city-travel-guide-any-city-s01-search-name`
- **Scope:** every search names the city by `city.name` alone (`research.py:52`, `writing.py:63`, `photos.py:99`, `places.py:121` and `:246`). So Valencia, Venezuela gets pages about Valencia, Spain. `City.label()` is "Portland, United States" for both Portlands, so the chooser shows two identical lines, and `places.city_place` gives both the same area and cover photos.
  - **`city_explorer/city.py`:**
    - `City` gets two required fields:
      - `region`: "The state, province or region, only when another city of this name is in the same country, such as 'Maine' for Portland, Maine; otherwise empty."
      - `search_name`: "The name to search the web with: the city's name alone when it is the best-known city of that name, such as 'Amsterdam', or 'Valencia' for Valencia, Spain; otherwise the name with its region or country, such as 'Portland, Maine' or 'Valencia, Venezuela'."
    - `label()` joins name, region and country, leaving out an empty region: "Portland, Maine, United States", and still "Amsterdam, Netherlands".
    - The prompt doesn't change in this task.
  - **Searches use `city.search_name`** (BR-016), with a comment citing BR-016:
    - `research.searches`: `query.format(city=city.search_name)`.
    - `writing.write_overview`: `OVERVIEW_QUERY.format(city=city.search_name)`.
    - `photos.add_web_photos`: `f"{name} {city.search_name}"`.
    - `places.find_place` and `places.add_google_photos`: `f"{item.english_name}, {city.search_name}"`.
    - `places.city_place` keeps `city.label()`, which now has the region.
  - **Prompts say which city with `city.label()`.** Where a prompt reads "{city}, {country}" (`extract.PROMPT`, `names.PROMPT`, `names.SHOWN_PROMPT`, `tips.PROMPT`, `writing.PROMPT`), it takes `label()` instead. Where it names the city alone, such as "Places outside {city} count", it keeps `city.name`. For Amsterdam every prompt reads exactly as before.
  - **Only pages that name the city's region or country are read** (BR-018, A-044). The search name alone doesn't do it: Tavily ignores ", Venezuela". A rule in the readers' prompts didn't either: Haiku listed items from three pages about Valencia, Spain, two of which say "Spain" or "España".
    - `city.py`: `City.has_namesake() -> bool`, true when `search_name != name`. Its docstring cites BR-016 and BR-018.
    - `city.py`: new `City.page_is_about(text) -> bool`. True when `has_namesake()` is false. Otherwise true when the text contains what `search_name` adds after the name, with ", " stripped, such as "Venezuela" or "Maine", as a whole word, ignoring case. Its docstring cites BR-018.
    - `research.research_section`: reads only the pages that are new and pass `city.page_is_about(p.text)`. Tips, dishes and restaurants go through it too. The progress line counts the pages read (FR-026).
    - `writing.write_overview`: keeps only the pages that pass. When none is left, it raises `ValueError(f"no pages about {city.label()}")` before calling Opus, so `cli` prints it and the guide goes without an overview.
    - Remove `OTHER_CITY_RULE`, `other_city_rule()` and the `{other_city}` slots from `extract.PROMPT` and `writing.PROMPT`. Both prompts read as on `main`, apart from `label()`.
    - Amsterdam and Valencia, Spain have no namesake, so every page is read as before and their cached answers still apply.
  - **The guide's title** stays `city.name` (AC-001).
  - **Unit tests:**
    - Every `City(...)` in `tests/` and `evals/` gets `region=""` and `search_name=` its name, such as `search_name="Amsterdam"`. That is 21 places in 17 files.
    - `tests/unit/test_city.py`: new `test_label_shows_the_region_only_when_there_is_one`.
    - `tests/unit/test_research.py`: new `test_searches_use_the_search_name`. With `search_name="Valencia, Venezuela"`, the English query is "best museums to visit in Valencia, Venezuela".
    - `tests/unit/test_cli.py`: the chooser lists "Portland, Oregon, United States" and "Portland, Maine, United States".
    - `tests/unit/test_places.py`, `test_photos.py` and `test_writing.py`: one test each that the query uses the search name.
    - `tests/unit/test_extract.py`: the prompt for Portland, Maine says "a travel guide to Portland, Maine, United States".
    - `tests/unit/test_city.py`: `has_namesake()` is false for Amsterdam and true for Valencia, Venezuela.
    - Remove `test_the_prompt_skips_pages_about_another_city_of_the_same_name` from `tests/unit/test_extract.py` and `test_overview_prompt_skips_pages_about_another_city_of_the_same_name` from `tests/unit/test_writing.py`.
    - `tests/unit/test_city.py`: `page_is_about` for Valencia, Venezuela is true for "Museums in Valencia, Venezuela", false for "Museums in Valencia, Spain" and true for "VENEZUELA"; for Portland, Maine it is false for "It remained open"; for Amsterdam it is true for any text.
    - `tests/unit/test_research.py`: for Valencia, Venezuela with two stubbed pages, only the one naming Venezuela is read and the progress line says "1 websites read"; for Amsterdam both are read.
    - `tests/unit/test_writing.py`: the overview for Valencia, Venezuela gets only the page naming Venezuela; with no such page, `write_overview` raises and Opus isn't called.
  - **Evals** (`evals/test_city.py`):
    - `test_amsterdam_is_one_dutch_city` also checks `region == ""` and `search_name == "Amsterdam"`.
    - New `test_portland_lists_oregon_and_maine` (AC-033): two cities in the United States with regions Oregon and Maine, and different labels. Maine's search name is "Portland, Maine".
    - `test_valencia_lists_spain_and_venezuela` (AC-010, AC-034) also checks that Spain's search name is "Valencia", and that Venezuela's starts with "Valencia," and isn't "Valencia".
    - Remove `test_a_page_about_another_valencia_gives_nothing` and its constants from `evals/test_merge_and_exclude.py`. The page filter uses no model, so the unit tests check AC-034's skipped page.
  - **Docs:**
    - README "Run": add `uv run city-explorer "Portland, Maine"`, and say that the list shows the state or region when two cities share a country.
    - README "How a section is ranked" and "Maps links and photos": searches and Google lookups name the city by its search name, such as "Valencia, Venezuela", or by its name alone when it is the best-known city of that name.
    - README "How a section is ranked": for a city that shares its name with a better-known one, only pages that name its region or country, such as "Venezuela", are read, and the overview uses only those. Its sections may be shorter or empty.
    - ADR-0011: the decision describes the page filter; Rejected adds the prompt rule, with the measurement; Consequences add that a page naming only "Portland, ME", or "Deutschland" for Germany, is skipped.
    - ADR-0011: `Status: Accepted` with the date.
- **Extra checks:**
  1. **Valencia diagnostic, on `main` before the change.** A throwaway script, kept out of the repo, researches only museums for `City(name="Valencia", country="Venezuela", language="Spanish")` with the cache on. It runs `searches`, `search_pages`, `read_pages`, `group_names` and `rank_items`, and prints the top 5 and the number of pages read.
     - Cost: 2 Tavily searches, 1 translation and 1 grouping by Opus, and up to 20 pages read by Haiku. That is under $0.50.
     - Record the top 5 in the status. Spanish museums, such as IVAM or the Museu de les Ciències, confirm the problem.
  2. **The same diagnostic after the change,** with `search_name="Valencia, Venezuela"`, filtering the pages with `city.page_is_about` as `research_section` does. The searches and translation come from the cache; about 2 Haiku reads and 1 Opus grouping, under $0.10. Record the pages read (2 of 20 expected) and the top items. Passes when no item is from Valencia, Spain; fewer than 5 items, or none, is accepted (A-044). Any item from Valencia, Spain sets the task to `BLOCKED`.
  3. Run the city evals, then every eval with `EVAL_RUNS=1` and the cache on, and do the Amsterdam check (see Test commands). The new schema asks Opus again in the city evals only. That is a few cents.
- **Commit:** `feat: name the city so searches can't mean another`

### S02: Find small cities travelers visit
- **Status:** `DONE` — 282 unit and integration tests pass, ruff is clean. City evals 6 of 6 with `EVAL_RUNS=1` (Dubrovnik and Hallstatt each give one city; Amsterdam, Valencia, Portland and the made-up name are unchanged). All evals with `EVAL_RUNS=1`: 37 of 38; the one failure is the expected `test_amsterdam_tips_are_practical_specific_and_varied[run1]`. The Amsterdam check held: 1012 files in `.cache/` (leaving out `cities/`) before and after the full run. The new evals were written with the prompt change, not run against the old prompt first.
- **Covers:** FR-002, AC-010, AC-011, AC-035
- **Depends on:** S01 (both change `city.py` and `evals/test_city.py`)
- **Branch:** `feat/city-travel-guide-any-city-s02-small-cities`
- **Scope:** `city.PROMPT` says "Include only cities with about 100,000 people or more". The spec never said that (A-041). It turns away Dubrovnik, Lucerne, Bath, Siena, Toledo (Spain), Hallstatt and Colmar, and the terminal says no city was found.
  - **`city_explorer/city.py`**, `PROMPT`: the first rule becomes "Include any city or town that travelers visit, however small. Leave out a place that shares its name with a better-known city when travelers rarely visit it, such as a small town named after a famous city." No example names a city that an eval checks.
  - **Unit tests:** none. The prompt's wording is checked by the evals.
  - **Evals** (`evals/test_city.py`):
    - New `test_small_cities_travelers_visit_are_found` (AC-035), with `pytest.mark.parametrize` over "Dubrovnik" (Croatia) and "Hallstatt" (Austria): exactly one city, in that country.
    - `test_amsterdam_is_one_dutch_city`, `test_valencia_lists_spain_and_venezuela`, `test_portland_lists_oregon_and_maine` and `test_made_up_name_finds_no_city` don't change. They check that small namesakes such as Amsterdam, New York don't come back.
  - **Docs:** README "Run": any city or town travelers visit can be entered, however small.
- **Extra checks:**
  1. Run the city evals with `EVAL_RUNS=1`. The prompt changes, so each case asks Opus once, a few cents. If Amsterdam or Valencia lists a small namesake, reword the rule before the full run.
  2. Run every eval with `EVAL_RUNS=1` and the cache on, and do the Amsterdam check.
- **Commit:** `feat: find small cities travelers visit`

### S03: Compare names in every script
- **Status:** `DONE` — 288 unit and integration tests pass, ruff is clean. Google diagnostic (check 1, before the change): 0 of 6 display names were in a local script. Google answered with Latin names for the Tokyo, Athens and Seoul places ("AFURI Ebisu", "Bar Benfiddich", "Krasopoulio tou Kokkora", "six d.o.g.s", "Mingles", "ZEST SEOUL"), so the Maps part of A-042 matters little with `languageCode: en`; the fix for dropped items stands. City evals 6 of 6 and all evals with `EVAL_RUNS=1`: 37 of 38; the one failure is the expected `test_amsterdam_tips_are_practical_specific_and_varied[run1]`. The Amsterdam check held: 1012 files in `.cache/` (leaving out `cities/`) before and after the full run, so no new `name_groups` file.
- **Covers:** BR-009, BR-014, BR-017, AC-036
- **Depends on:** none (it changes `rank.py` and tests that S01 and S02 don't touch, apart from the `City(...)` lines S01 changes; if both are open, rebase this one on S01)
- **Branch:** `feat/city-travel-guide-any-city-s03-names-in-any-script`
- **Scope:** `rank.normalize` turns a name into ASCII, so every non-Latin letter is dropped and "浅草寺" becomes "". The effects:
  - `places.names_match` and `places.names_equal` can never match on a local name in another script. A place whose Google entry has a Japanese, Greek or Cyrillic name gets no Maps link, Instagram link or Google photos (BR-009, BR-014).
  - An item whose English name has no Latin letters gets an empty key, and `rank_items` drops it without a message (`rank.py:138`).
  - **`city_explorer/rank.py`, `normalize`:** remove accents by dropping combining marks after NFKD, `casefold()`, keep letters and digits of every script, and drop punctuation and `_`. Its docstring gives both examples: "Musée d'Orsay" -> "musee dorsay", and "浅草寺" stays "浅草寺". The comment cites BR-017.
    - Latin names give the same result as before, except letters that NFKD doesn't split, which are now kept: "Straße" becomes "strasse" (before: "strae"), and "ø" is kept.
    - In scripts with vowel signs, such as Devanagari and Thai, the signs are dropped, so "मुंबई" becomes "मबई". Both names being compared lose them the same way, so they still match.
  - **Unit tests:**
    - `tests/unit/test_rank.py`: `normalize` keeps Japanese, Greek and Cyrillic, lowercases Greek and Cyrillic, and gives "musee dorsay" for "Musée d'Orsay" as before.
    - `tests/unit/test_rank.py`: an item whose English name is "浅草寺" is ranked, not dropped (AC-036). `Name("Senso-ji", "浅草寺").title()` is "Senso-ji (浅草寺)".
    - `tests/unit/test_places.py`: a Google entry named "浅草寺" matches an item whose local name is "浅草寺" and gets its Maps link (AC-036). A dish named "ラーメン" takes photos from an entry named exactly "ラーメン", and not from "一蘭 ラーメン" (BR-014).
  - **Evals:** no new case. `evals/matching.py` uses `normalize`; the must-include names are Latin, so they match as before.
  - **Docs:** README "Maps links and photos": names are compared ignoring case, accents and punctuation, in any script.
- **Extra checks:**
  1. **Google diagnostic, before the change.** A throwaway script, kept out of the repo, looks up 6 small restaurants or bars on Google Places, 2 each in Tokyo, Athens and Seoul, by their English name with `languageCode: en`, as `places.find_place` does. It prints each entry's display name.
     - Cost: 6 Text Search calls, a few cents.
     - Record in the status how many display names are in the local script. If none are, the Maps part of A-042 matters less; the task still fixes items being dropped, and isn't blocked.
  2. Run every eval with `EVAL_RUNS=1` and the cache on, and do the Amsterdam check. A name with "ß" or "ø" now has a different key, which could change which names `group_names` sees, and so its prompt. A new `name_groups` file in the check shows this; record which section it came from.
- **Commit:** `feat: compare names in every script`

### S04: Search in the language of the city's local pages
- **Status:** `DONE` — 288 unit and integration tests pass, ruff is clean. Before the change, the new eval failed only for Barcelona (Opus answered Catalan); Brussels, Montreal and London already passed. After it, city evals 10 of 10 with `EVAL_RUNS=1` (Amsterdam is still Dutch; Barcelona gives Spanish). All evals with `EVAL_RUNS=1`: 41 of 42; the one failure is the expected `test_amsterdam_tips_are_practical_specific_and_varied[run1]`. The Amsterdam check held: 1012 files in `.cache/` (leaving out `cities/`) before and after the full run. The eval looks the city up by country, because Barcelona and London also list Barcelona, Venezuela and London, Ontario.
- **Covers:** FR-025, AC-017
- **Depends on:** S02 (both change `city.py` and `evals/test_city.py`)
- **Branch:** `feat/city-travel-guide-any-city-s04-local-language`
- **Scope:** `City.language` is "the city's main local language". For a city with two languages, Opus may pick the one fewer local pages use, such as Catalan for Barcelona, and the second search of every section then finds fewer pages.
  - **`city_explorer/city.py`**, `City.language`'s description: "The language most of the city's local travel pages are written in, named in English, such as 'Dutch' for Amsterdam. 'English' when that is it." The comment cites FR-025 and A-043.
  - `research.searches` still compares with "English", which the description now asks for by name.
  - **Unit tests:** none. The schema's wording is checked by the evals.
  - **Evals** (`evals/test_city.py`): new `test_language_of_local_pages`, with `pytest.mark.parametrize` (A-043): Barcelona gives Spanish, Brussels French, Montreal French, London English. `test_amsterdam_is_one_dutch_city` still checks Dutch.
  - **Docs:** README "How a section is ranked": the local language is the one most of the city's local travel pages are written in, such as Spanish for Barcelona.
- **Extra checks:**
  1. Run the city evals with `EVAL_RUNS=1`. The schema changes, so each case asks Opus once, a few cents. If Amsterdam's language is no longer "Dutch", set the task to `BLOCKED`: every Amsterdam search would change.
  2. Run every eval with `EVAL_RUNS=1` and the cache on, and do the Amsterdam check.
- **Commit:** `feat: search in the language of the city's local pages`

## Risks
- **Opus gives Amsterdam a qualified search name** (S01), such as "Amsterdam, Netherlands". Every Amsterdam search and translation would change, and its research would be fetched and read again. The city eval checks Amsterdam's search name, and the Amsterdam check catches any new file before the full run spends much.
- **A page about the right city is skipped** (S01, BR-018) when it never names the region or country the way the search name writes it, such as "Portland, ME" or "Deutschland". Accepted (A-044).
- **Sections of a namesake city come out short or empty** (S01, A-044) when the web has few pages about it. Accepted: the guide shrinks instead of showing the other city's places.
- **A qualified search name finds fewer pages** (S01). "Valencia, Venezuela" is a rarer phrase than "Valencia", so its sections may read fewer pages. That is still better than reading pages about the other city. The diagnostic records the pages read.
- **Small namesakes come back** (S02). Without the population rule, Opus may list small places such as Amsterdam, New York. The Amsterdam, Valencia and Portland evals check this in 3 runs at audit.
- **Barcelona, Brussels and Montreal are an engineer's call** (S04, A-043). The expected languages in the eval come from A-043, which the engineer approves with this plan. If Opus disagrees, the engineer chooses between the eval and the description.
- **Non-Latin names may still miss Google** (S03). Google may write a name in one script and the page reader in another, such as a romanized name against a Japanese entry. Those items still show without a link, as BR-009 asks.
- **Overfitting to Amsterdam** (Q-003): this plan makes the code city-agnostic where review found it wasn't, but only the diagnostics and the city evals look at other cities. No eval builds a guide for one.
- **Cache expiry:** the cached Google answers were saved on 2026-12-09 and expire after 7 days. A task's eval run after 2026-12-16 asks Google again, about $1 per guide. This doesn't add files, so the Amsterdam check still holds.
- **The observability plan** (`0002-city-travel-guide-observability`) is approved and not started. It changes different files; only the README may conflict. Either plan can go first.
