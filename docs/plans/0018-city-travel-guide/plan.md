# Plan: 0018-city-travel-guide

Approved: 2026-12-23 at commit `6c578cb00f70f86aa0e6dbe14c4477ca08c139e6`
Sources: `docs/specs/0001-city-travel-guide.md`, and the requests of 2026-12-23:
- The sections that have 3 photos must show all three. In the Amsterdam guide, some items show fewer.
- In the README, show the guide page thumbnails in one line.
- In the Amsterdam guide, some items don't show the Maps link, such as Albert Cuyp Market, although a Google Maps search finds it. Suggest improvements.

The engineer's answers of 2026-12-23:
- An item that is still short of photos after every search stays, and the terminal lists it (1A).
- The Amsterdam eval wants 3 photos for every item in every run (2A).
- Only a food is searched once more without the city (3A).
- Opus matches the Maps names that code can't (4A).
- The requirements below are approved (5).

Postman: `none — the agent is a terminal app with no HTTP API (approved 2026-12-07)`

## Goal
**Goal:**
- Every item outside tips shows 3 photos, and the terminal lists any that doesn't (FR-008, FR-023).
- A place gets its Maps link when Google spells its name differently (BR-021).
- The README's ten thumbnails sit in one line.

**Out of scope:**
- Two copies of one picture with different bytes, such as Saint-Honoré cake in Paris. BR-014 compares bytes.
- Claude checking each photo.
- The 5 MB limit of a web image.
- Hortus Botanicus's wrong Instagram link, `@sicmoolwon`.
- Maps links for dishes, gifts, events and activities, which get none by design.
- Q-001 to Q-003 stay open.

The requirements below go into the spec through `/codehelm:specify` before S01, as CLAUDE.md asks. A task covers every requirement here.

## Measured before planning (2026-12-23)
- **Photos:** 3 of the 89 cards with photos in `guides/amsterdam-2026-12-23.pdf` have fewer than 3, all in food: Stroopwafel (1), Dutch fries (2) and Kibbeling (2). `guides/amsterdam-2026-12-22.pdf` has none. The change between them is the word "food" in food's photo searches (S03 of plan 0017).
- **Paris, from the cache:** 4 foods are short: Croissant (1), Éclair (1), Mille-feuille (2) and Hot chocolate (1). No item is short in the other sections. Places to eat was not cached.
- **Why:** Tavily gave at most 5 image links per search. Of the 118 links Amsterdam tried, 85 worked. 24 of the 33 that failed were from Instagram, TikTok and Facebook.
- **Fixes tried on the 7 short foods,** 21 Tavily searches, number of usable photos:
  - Without the 3 social sites: Stroopwafel 4, Dutch fries 5, Kibbeling 3, Croissant 2, Éclair 3, Mille-feuille 5, Hot chocolate 1.
  - "<name> food", without the city, social sites still included: 0, 4, 4, 3, 3, 1 and 2, in the same order.
  - 10 pages instead of 1: no more than 5 links, and no better.
  - The photos showed the right food, except one chart of éclair flavors.
- **Maps links:** 36 of Amsterdam's 134 entries have none, restaurants under dishes included. 29 aren't places. For 6 of the other 7, Google returned the right entry and BR-021 rejected its name. The 7th, "Stamppot Amsterdam", isn't among Google's results.
- **Opus on those names:** 15 calls, Amsterdam and part of Paris. It found all 6, plus Montparnasse Tower, and picked none for the other 8, 5 of them controls with the right entry removed.
- **Thumbnails:** on a local test page, ten at 88 px take 2 rows even on a page 900 px wide. At `width="8.5%"` they take 1 row on pages from 340 to 900 px wide, at 29 to 77 px each. GitHub's own page was not tested.

## Test commands
Run the unit, integration and build / lint commands at the same time. They don't depend on each other.
- Unit: `uv run pytest tests/unit`
- Integration: `uv run pytest tests/integration`
- Build / lint: `uv run ruff check .`, `uv run ruff format --check .`, `uv lock --check` and `uv build`
- Evals: `uv run pytest evals`. They call the real services with the keys in `.env` and spend credits.
  - **During a task:** `$env:EVAL_RUNS=1; uv run pytest evals` with the cache on, each case passing 1 of 1 runs. Build the Amsterdam guide first, so the evals replay it. Say what it will cost before starting.
  - **At audit:** `$env:NO_CACHE=1; Remove-Item Env:EVAL_RUNS -ErrorAction Ignore; uv run pytest evals`, each case passing 3 of 3 runs (NFR-003). Expect over 25 minutes and about 400 Tavily searches.
  - **When a run fails:** report the failure and its likely cause, and stop. Don't replay it from the cache until the engineer decides.

## Requirements
| ID | Requirement, or Given / When / Then | Basis |
|---|---|---|
| FR-008, FR-022 (amended) | Every item in every section except practical tips shows 3 photos. An item shows fewer, or none, only when every source of FR-029 was tried and still left it short. It stays in the guide. | EXPLICIT (request, 2026-12-23); that a short item stays ASSUMPTION (engineer, 2026-12-23) |
| FR-029 (amended) | Web photo searches leave out Instagram, TikTok and Facebook, which refuse the download. A food that is still short after the web and Google Maps is searched once more as "<English name> food". | ASSUMPTION (engineer, 2026-12-23) |
| BR-016 (amended) | The last photo search of a food (FR-029) is the only search that doesn't name the city. | ASSUMPTION (engineer, 2026-12-23) |
| FR-023, AC-013 (amended) | At the end, the terminal lists every item outside tips with fewer than 3 photos, with its count, such as "Food · Kibbeling (2 of 3)". An item with no photo reads "(0 of 3)". | ASSUMPTION (engineer, 2026-12-23) |
| BR-021 (amended) | When Google returns entries for a place and no name matches, Opus picks the entry that is the same place, or none when it isn't sure (BR-009). Another branch, a business inside or next to the place, and a place that only serves the same food are not the same place. The entry it picks counts as the matching one, so BR-008 and BR-023 apply to it. | EXPLICIT (request, 2026-12-23); the use of Opus ASSUMPTION (engineer, 2026-12-23) |
| AC-069 | FR-008, FR-029: **Given** the traveler enters "Amsterdam" **when** any run finishes **then** every item outside practical tips shows 3 different photos. | ASSUMPTION (engineer, 2026-12-23) |
| AC-070 | FR-029, BR-016: **Given** the food Croissant in a Paris guide, with 1 photo after its other sources, **when** its photos are filled **then** the last search is "Croissant food". **Given** a food with 3 photos, or a museum with 1, **then** no such search is made. | ASSUMPTION (engineer, 2026-12-23) |
| AC-071 | BR-021, BR-009: **Given** Google returns only "Albert Cuyp Markt" for Albert Cuyp Market (Albert Cuypmarkt) **when** its links are looked up **then** it gets that entry's Maps link. **Given** Google returns only restaurants of other names for "Stamppot Amsterdam" **then** it gets no link. | ASSUMPTION (engineer, 2026-12-23) |

## Decisions
- New:
  - [ADR-0019: Look for photos on Google Maps and the web, without social sites, and search a food once more without the city](../../adr/0019-skip-social-sites-and-search-food-once-more.md). It supersedes ADR-0008 (S01, S02).
  - [ADR-0020: Let Opus match a place to a Maps entry when no name matches in code](../../adr/0020-opus-matches-maps-names-that-code-cannot.md) (S04).
- Relied on:
  - [ADR-0001: Build the guide with a fixed research pipeline](../../adr/0001-fixed-research-pipeline.md): Opus only makes one more judgment inside a step.
  - [ADR-0006: Cache the services' answers on disk](../../adr/0006-cache-service-answers-on-disk.md): the excluded sites join the image key, and the new Opus answers get their own kind.
  - [ADR-0011: Name the city in searches by a search name that can't mean another city](../../adr/0011-name-the-city-so-searches-cant-mean-another.md): ADR-0019 makes the one exception.
  - [ADR-0016: Take the Maps entry with the most information](../../adr/0016-richest-maps-entry-and-profiles-that-match.md): it still chooses among matching entries.
- Engineering choices, named in task scopes:
  - The last food search comes after Google's exact match, so it runs only when needed (S02).
  - Opus sees the entries of the first search only, and one place per call (S04).
  - The thumbnails share S05 with the new images, because both change the same README lines.

## Tasks
S01, S02 and S03 go in that order. S04 can go at any time. S05 is last.

### S01: Skip social sites in photo searches
- **Status:** `DONE`
- **Measured:** 2026-12-23, Amsterdam with the cache on: 30 new Tavily searches, no Claude call and no new Google lookup, run time 1 min 55 s. All 89 cards with photos have 3; before, Stroopwafel had 1, Dutch fries 2 and Kibbeling 2. 23 cards changed. Wrong among the new photos: food's Dutch cheese shows a stroopwafel, Stamppot shows a restaurant front, and Dutch pancakes shows poffertjes. Doubtful: Warm chocolate cookie shows a cookie cup.
- **Covers:** FR-029
- **Depends on:** the spec amendment merged
- **Branch:** `fix/0018-city-travel-guide-s01-skip-social-sites`
- **Scope:** most of a food's image links are from sites that refuse the download.
  - **`city_explorer/photos.py`:** a constant with `instagram.com`, `tiktok.com` and `facebook.com`, and a comment that says why. `tavily_images` passes it as `exclude_domains`, and `image_urls` adds it to the cache key. The docstring cites ADR-0019.
  - **Other ADR-0008 references in code and tests:** `research.py`, `test_photos.py`, `test_places.py` and `test_research.py` cite ADR-0019.
  - **`tests/unit/test_photos.py`:** the search leaves out the three sites, and an answer saved without them isn't used.
  - **Docs:** `docs/how-it-works.md`, "Maps links and photos".
- **Extra checks:**
  1. Build Amsterdam with the cache on. About 33 new Tavily searches, about $0.26, and no Claude call.
  2. Look at every photo that changed, in every section. List wrong photos, and items that still have fewer than 3, on a Measured line.
- **Commit:** `fix: skip social sites in photo searches`

### S02: Search a food without the city when photos are missing
- **Status:** `DONE`
- **Measured:** 2026-12-23, `evals/test_food_photos.py` with `EVAL_RUNS=1`: it passed in 14 s. Croissant and Hot chocolate each got 3 different photos of the right food. Doubtful: one Croissant photo shows a croissant topped with cookie dough. Only Croissant needed the last search, "Croissant food"; the searches with the city already gave Hot chocolate 3. The whole eval run with the cache on and `EVAL_RUNS=1`: 54 cases passed in 1 min 45 s.
- **Covers:** FR-029, BR-016, AC-070
- **Depends on:** S01
- **Branch:** `fix/0018-city-travel-guide-s02-food-without-city`
- **Scope:** some foods, such as Croissant in Paris, still have fewer than 3 photos after S01.
  - **`city_explorer/photos.py`:** a short function that searches "<English name> <photo word>" for each item with fewer than 3 photos. A failed search leaves the item as it was, with a line in the terminal, like `add_web_photos`.
  - **`city_explorer/research.py`:** calls it after `add_google_photos`, only when the section has a `photo_word`, so only for food.
  - **Tests:** `test_photos.py` and `test_research.py` check AC-070: the query, the order of the sources, no search for a food with 3 photos, and none for a museum.
  - **`evals/test_food_photos.py` (new):** a live case for Croissant and Hot chocolate in Paris. Each gets 3 different photos. It makes up to 6 Tavily searches and 2 Google lookups a run, with no Claude call.
  - **Docs:** `docs/how-it-works.md`, and `docs/development.md` for the eval's cost.
- **Extra checks:** look at the photos of Croissant and Hot chocolate from the live case. List wrong ones on the Measured line.
- **Commit:** `fix: search a food without the city when photos are missing`

### S03: List items with fewer than 3 photos
- **Status:** `DONE`
- **Measured:** 2026-12-23, Amsterdam from the cache: no short item in the terminal, no new call to Claude, Tavily or Google, run time 1 min 14 s. The whole eval run with the cache on and `EVAL_RUNS=1`: 55 cases passed in 1 min 41 s.
- **Covers:** FR-008, FR-022, FR-023, AC-013, AC-069
- **Depends on:** S02
- **Branch:** `feat/0018-city-travel-guide-s03-list-short-items`
- **Scope:** the terminal lists only items with no photo, so nobody sees that Stroopwafel has 1.
  - **`city_explorer/guide.py`:** `items_without_photo` becomes `items_short_of_photos`, and returns lines such as "Food · Kibbeling (2 of 3)".
  - **`city_explorer/cli.py`:** the heading reads "Items with fewer than 3 photos:".
  - **Tests:** the unit and integration tests that use the old list, with 0, 1, 2 and 3 photos.
  - **`evals/test_photos_and_links.py`:** every Amsterdam item outside tips has exactly 3 different photos (AC-069).
  - **Docs:** `README.md`, the photos bullet, and `docs/how-it-works.md`.
- **Extra checks:** build Amsterdam from the cache. The terminal shows no short item. If it shows one, report it and stop.
- **Commit:** `feat: list items with fewer than 3 photos`

### S04: Match Maps names that are spelled differently
- **Status:** `DONE`
- **Measured:** 2026-12-23, Amsterdam with the cache on: 7 Opus calls, 7 Tavily and 3 Google requests, run time 1 min 19 s. New Map links, each opened and at the right address: Albert Cuyp Markt (Albert Cuypstraat 101), Poffertjes Albert Cuyp (Albert Cuypstraat 161), Pancakehouse Upstairs (Grimburgwal 2), A. van Wees Tasting Locality (Herengracht 319), Firma Ad Straathof Marktbakkerij (Ten Katestraat 21) and Le Laboratoire SIX 7 (Haarlemmerstraat 60). Opus picked none for the seventh. No place newly left out: the 3 closed ones were closed before. Some also gained an Instagram link, not checked. The whole eval run with the cache on and `EVAL_RUNS=1`: 65 cases passed in 1 min 51 s.
- **Covers:** BR-021, BR-009, NFR-002, AC-071
- **Depends on:** the spec amendment merged
- **Branch:** `fix/0018-city-travel-guide-s04-match-maps-names`
- **Scope:** Google returns "Albert Cuyp Markt", and the name check rejects it.
  - **`city_explorer/names.py`:** a function that gives Opus the place's names and the numbered names of Google's entries, through `ask_opus("place_match", …)`, and returns the picked entry's index or None. An answer outside the list counts as none. The names go between markers, as data.
  - **`city_explorer/cache.py`:** `place_match` joins Claude's kinds in `SERVICES`.
  - **`city_explorer/places.py`:** `find_place` asks only when the first search returned entries and none matches. The picked entry then goes through the same steps as a matching one. A failed call prints a line and leaves the place without a link. The docstring cites ADR-0020.
  - **`tests/conftest.py`:** a fixture, on for every test, makes the new function pick none, so no test calls Claude.
  - **`tests/unit/test_places.py`, `tests/unit/test_names.py`:** AC-071. No call when a name matches or Google returns nothing. A picked entry that is closed leaves the place out. A failed call keeps the item.
  - **`evals/test_merge_and_exclude.py`:** a fixed-input case with Amsterdam's 6 names, "Stamppot Amsterdam", and controls with the right entry removed, such as Foodhallen and Flower Market. About 10 short Opus calls a run.
  - **Docs:** `docs/how-it-works.md`, and `docs/development.md` for the cost.
- **Extra checks:** build Amsterdam with the cache on: about 7 short Opus calls, a few Google photo downloads and a few Instagram searches. Open the new Map links and check that each is the right place. List them on the Measured line, with any place that disappeared because its entry is closed.
- **Commit:** `fix: match Maps names that are spelled differently`

### S05: Remake the README images in one row
- **Status:** `DONE`
- **Measured:** 2026-12-23, Amsterdam from the cache: no call to Claude, Tavily or Google, no short item, run time 1 min 13 s. All 10 page images and the social preview were opened; the page images are 182 to 240 KB. The whole eval run with the cache on and `EVAL_RUNS=1`: 65 cases passed in 1 min 22 s. The row on GitHub is not checked yet.
- **Covers:** NFR-023, NFR-019, and the thumbnails request of 2026-12-23
- **Depends on:** S01, S02, S03 and S04
- **Branch:** `docs/0018-city-travel-guide-s05-readme-images`
- **Scope:** the food image shows Stroopwafel with one photo, and the ten thumbnails take two rows.
  - Build Amsterdam from the cache, then run `scripts/readme_images.py` as `docs/development.md` says.
  - **`README.md`:** each thumbnail's `width="88"` becomes `width="8.5%"`, and the date under the images changes if the guide's date does.
  - **`docs/development.md`:** one sentence says that the thumbnails share one row, so an eleventh needs a smaller width.
- **Extra checks:** open every image. Each is under 300 KB (NFR-019). After the push, the engineer checks the branch's README on GitHub, on a computer and a phone: one row. The engineer uploads `social-preview.png` on GitHub again.
- **Commit:** `docs: remake the README images in one row`

## Risks
- **A website can refuse a download one day and answer the next,** so the strict photo eval (AC-069) may fail now and then. The terminal's list names the item. If it happens often, ask the engineer whether to allow one short item per run.
- **Every web photo search is asked again once per city,** so photos outside food may change too. S01 looks at them.
- **An activity, event or gift has no last search,** so it can still be short. None is in Amsterdam today.
- **Opus could pick a wrong Maps entry.** The prompt says to pick none when it isn't sure, and the eval's controls check it.
- **An entry Opus picks may be permanently closed.** The place then leaves the guide (BR-008), and the next one takes its slot.
- **On a phone, a thumbnail is about 29 px wide.** It shows little until it is clicked.
- **`CLAUDE.md` will be out of date.** It cites ADR-0008 and says how names match. CodeHelm doesn't edit it, so the engineer updates it after S04.
