# Plan: 0017-city-travel-guide

Approved: 2026-12-23 at commit `6c9c098bd6eda3b1e9b614b86821d860a382255c`; amended 2026-12-23 at the same commit (S06, S01)
Sources: `docs/specs/0001-city-travel-guide.md`, and the request of 2026-12-23:
- Add the section "Places to eat", with 10 items: restaurants the traveler must know, cafés, famous restaurants, and good places for dinner or breakfast. It isn't about one food, but about well-rated places to eat, with any kind of food.
- Fix the "Explore on Instagram" link, which opens the feed. Give links to test before adding one to the guide.
- In the Paris guide, Paris-Brest shows photos of a bicycle race instead of the food. Improve this, perhaps by adding the section to the photo search.
- Check whether the project uses Opus 5.6, and use it. This can be the first task.
- An addition of the same day: update every dependency, and the Python version too.

The engineer's answers of 2026-12-23:
- Six Instagram links were tested. They work on a computer, but the Android app opens the feed. So "Explore on Instagram" is removed from the guide.
- A food's photo search adds the word "food" (2A).
- Places to eat are ranked by what the websites recommend, like every other section, with no minimum Google rating (3A).
- "Places to eat" comes right after Food (4A).
- Opus 5.6 needs 30-day data retention, which is no problem for this account (5).
- The requirements below are approved.
- S06 is approved as the first task to run. Python stays on 3.15, the newest stable series.

Postman: `none — the agent is a terminal app with no HTTP API (approved 2026-12-07)`

## Goal
**Goal:**
- Every dependency is at its newest stable version.
- Opus 5.6 makes every judgment and writing call.
- No card has an "Explore on Instagram" chip (FR-033 withdrawn).
- A food's web photos show the food (FR-029).
- A new section, "Places to eat", shows up to 10 places a traveler must know (FR-034).

**Out of scope:**
- The "@handle" chips and how a profile is found (FR-009, FR-032).
- The wording of photo searches in other sections.
- Claude checking each photo. Consider it only if "food" isn't enough.
- A minimum Google rating, prices, bookings and opening hours.
- Haiku 5.5, which still reads the pages.
- Python 3.16. It is an alpha, and its final release is planned for 2027-10-05 (PEP 826).
- Q-001 to Q-003 stay open.

The requirements below go into the spec through `/codehelm:specify` before S02, as CLAUDE.md asks. S06 and S01 change no requirement. A task covers every requirement here.

## Measured before planning (2026-12-23)
- `WRITER_MODEL` in `city_explorer/config.py` is `claude-opus-5-5`.
- The installed `langchain-anthropic` 1.9.1 doesn't know Opus 5.6. Built offline, its request has `max_tokens` 4096 instead of 128000. Attractions' name grouping alone answered with 11.9 KB on 2026-12-10, before counting thinking, so answers could be cut off. Version 1.9.2 doesn't know the model either.
- `langchain-anthropic` 1.9.3 (2026-12-22) knows it: built offline, the request has `max_tokens` 128000, effort `medium`, no `temperature` and no forced tool choice. It also raises an error when Claude stops with `schema_enforcement_failed`. No live call was made.
- The cached image search "Paris-Brest Paris" has 4 images, all of the bicycle race. "Paris-Brest food Paris" gave 3 photos of the pastry.
- "food" was tried on 10 more foods in Paris, Amsterdam, Málaga, Dublin, Venice and Munich. All showed the right food, except one photo of onion rings for Black and tan. Croissant, Stroopwafel and Beer got 1 usable photo each, and Campero 2.
- `uv lock --upgrade` updates 22 packages and removes `orjson`. `langgraph-sdk` then needs `meteorjson` instead, Trail of Bits' patched fork of it, which `langsmith` already brought into `uv.lock` on 2026-12-16.
- The newest Python is 3.15.3, and this machine has 3.15.2. The newest uv is 0.14.0, which this machine has, while `pyproject.toml` and `checks.yml` pin 0.13.
- S06's package and `uv_build` changes were tried on a copy outside the repository, on Python 3.15.2. All 466 unit and 9 integration tests pass, and so do ruff, `uv lock --check` and `uv build`. `uv audit` finds only Pillow's GHSA-rr9w-vmjp-9cg9, which has no fix.

## Test commands
- Unit: `uv run pytest tests/unit`
- Integration: `uv run pytest tests/integration`
- Build / lint: `uv run ruff check .`, `uv run ruff format --check .`, `uv lock --check` and `uv build`
- Evals: `uv run pytest evals`. They call the real services with the keys in `.env` and spend credits.
  - **During a task:** `$env:EVAL_RUNS=1; uv run pytest evals` with the cache on, each case passing 1 of 1 runs. Build the Amsterdam guide first, so the evals replay it. Say what it will cost before starting.
  - **At audit:** `$env:NO_CACHE=1; Remove-Item Env:EVAL_RUNS -ErrorAction Ignore; uv run pytest evals`, each case passing 3 of 3 runs (NFR-003). Expect over 25 minutes and more than 300 Tavily searches.
  - **When a run fails:** report the failure and its likely cause, and stop. Don't replay it from the cache until the engineer decides.

## Requirements
| ID | Requirement, or Given / When / Then | Basis |
|---|---|---|
| FR-034 | Places to eat: at most 10 restaurants, cafés and places for breakfast or dinner that a traveler must know, famous ones included, with any kind of food. They are ranked like the other sections (BR-001). Each shows a title, a description and up to 3 photos (FR-008), and its "Map" and "@handle" chips when found (FR-009). Two searches, each in English and the local language, each read 10 websites (FR-024, FR-025). | EXPLICIT (request, 2026-12-23); the searches and ranking ASSUMPTION (engineer, 2026-12-23) |
| FR-006, FR-028 (amended) | The guide has ten sections, with "Places to eat" right after food. The index lists all ten, and the opening and the index still fit on page 1. | ASSUMPTION (engineer, 2026-12-23) |
| BR-004, BR-012 (amended) | A place to eat may also show under a food, or in another section such as bars. Attractions leave out the places shown in places to eat. | ASSUMPTION (engineer, 2026-12-23) |
| FR-029 (amended) | The web photo search of a food adds the word "food" between its name and the city, for its English name and its local name. | ASSUMPTION (engineer, 2026-12-23) |
| FR-033 (withdrawn) | No card has an "Explore on Instagram" chip, because Instagram's Android app opens the feed instead of the search. FR-012, BR-009, BR-016 and AC-063 lose their mentions of it. | EXPLICIT (engineer, 2026-12-23) |
| AC-063 (amended) | FR-009, FR-012: **Given** a place with both links **when** the PDF is printed **then** its card shows two separate chips, "Map" and "@<handle>". A dish's card and a gift's card have no chips of their own. A restaurant under a dish reads "Name", then "@<handle>" and "Map". | ASSUMPTION (engineer, 2026-12-23) |
| AC-066 | FR-029, BR-016: **Given** the food Paris-Brest in a Paris guide **when** its web photos are searched **then** the search is "Paris-Brest food Paris". **Given** a museum **then** its search has no added word. | ASSUMPTION (engineer, 2026-12-23) |
| AC-067 | FR-033: **Given** any guide **when** the PDF is printed **then** it has no "Explore on Instagram" text and no link to `instagram.com/explore`. | ASSUMPTION (engineer, 2026-12-23) |
| AC-068 | FR-034: **Given** the traveler enters "Amsterdam" **when** any run finishes **then** places to eat has 1 to 10 items, and an Opus judge finds at most 1 that isn't a place to eat, such as a dish, a food tour or a shop that serves no food. | ASSUMPTION (engineer, 2026-12-23) |

AC-001, AC-002 and AC-023 take the ten sections and the limit of 10 in the same amendment.

## Decisions
- New: [ADR-0018: Use Python 3.15, LangChain, Claude Opus 5.6 and Claude Haiku 5.5](../../adr/0018-claude-opus-5-6-and-haiku-5-5.md). It supersedes ADR-0002 (S01).
- Relied on:
  - [ADR-0001: Build the guide with a fixed research pipeline](../../adr/0001-fixed-research-pipeline.md): places to eat run the same steps as every other section.
  - [ADR-0006: Cache the services' answers on disk](../../adr/0006-cache-service-answers-on-disk.md): the model is part of each Opus key, so S01 asks for every Opus answer again. Translations and page reads stay cached.
  - [ADR-0007: Read 10 pages per search](../../adr/0007-fewer-pages-per-search.md): the new searches read 10 pages each.
  - [ADR-0008: Look for each item's photos on both Google Maps and the web](../../adr/0008-photos-from-google-and-the-web.md): the sources and their order don't change, only the words a food is searched with.
  - [ADR-0010: Research each section with a fixed list of searches](../../adr/0010-searches-for-what-makes-a-city-distinct.md): the new section gets two fixed searches that name no place, as gifts and food did.
  - [ADR-0017: Check every pull request that changes code, and skip pull requests that change only docs](../../adr/0017-skip-checks-on-doc-only-pull-requests.md): uv stays pinned to one series, the same in CI and in the build. S06 moves the series from 0.13 to 0.14. The decision to pin doesn't change, so the ADR isn't superseded.
- Engineering choices, named in task scopes:
  - `Guide.search_name` goes, because only the Explore chip used it. `City.search_name` stays (S02).
  - The added word is data, `Section.photo_word`, empty for every section but food (S03).
  - The updates ship apart from the model change, so a problem can be traced to one of them (S06).
  - The minimum versions in `pyproject.toml` rise only where the code needs it. `uv.lock` sets what is installed (S06, S01).
  - No retry when Opus stops without a valid answer. The call raises, nothing is cached, and the section shows as failed, like any other error (S01).

## Tasks
The order is S06, S01, then S02 to S04 in any order, then S05.

### S06: Update every dependency
- **Status:** `DONE`
- **Measured:** Python 3.15.3. 466 unit and 9 integration tests pass, and so do ruff, `uv lock --check`, `uv build` and `uv audit`. 51 of 51 evals passed, 1 run each, cache on. The Amsterdam build: "Run time 1 min 40 s · Claude 0 asked, 617 from the cache · Tavily 0 asked, 125 from the cache · Google 1 asked, 252 from the cache". Against the guide of 2026-12-22: the same 15 pages, text apart from the date and photo credits, links and layout. Two dish photos differ: web photos are downloaded on every run, and Wikimedia answered 429 (rate limit) for Hagelslag's, so Google was asked once for another.
- **Covers:** the request of 2026-12-23; NFR-009 and NFR-010 (plan 0006) must still hold
- **Depends on:** this plan merged
- **Branch:** `chore/0017-city-travel-guide-s06-update-dependencies`
- **Scope:** 22 packages are behind, and uv is a series behind in the build and in CI.
  - **`uv.lock`:** `uv lock --upgrade`. Expect `langchain-anthropic` 1.9.3, `langchain` 1.7.1, `anthropic` 2.25.0, `langgraph` 1.3.6, `langsmith` 0.18.2, `playwright` 1.66.1, `pypdf` 7.4.2 and `ruff` 0.17.8, or newer. `orjson` is gone. A package that is new to the lock is named in the pull request, with who publishes it.
  - **`pyproject.toml`:** `uv_build>=0.14,<0.15`.
  - **`.github/workflows/checks.yml`:** the six `version:` lines of `setup-uv` become `">=0.14,<0.15"`. The four `PYSEC-2026-4403` to `PYSEC-2026-4406` flags go, with their comment. Pillow's flag stays. Both actions are already at their newest version.
  - **Python:** no file changes. `.python-version` says 3.15, so CI takes the newest 3.15 it finds. On this machine, `uv python upgrade 3.15` and then `uv sync` move to 3.15.3.
  - **Docs:** `docs/development.md`, "Checks": the ignored advisories lose the `orjson` line.
  - A code change is made only if an update needs one, and the pull request says why.
- **Extra checks:**
  1. `uv run playwright install chromium` before the integration tests, because Playwright 1.66.1 needs Chromium build 1260.
  2. `uv audit --preview-features audit-command --ignore-until-fixed GHSA-rr9w-vmjp-9cg9` passes.
  3. Build Amsterdam with the cache on: `uv run city-explorer Amsterdam`, about 1 min 40 s. Claude and Tavily are asked 0 times. A Claude call means that an update changed a cache key: set the task to `BLOCKED` and list the new files' kinds. Google's 7-day answers may have expired: say what they cost before starting.
  4. Compare the PDF with `guides/amsterdam-2026-12-22.pdf`: the same items, page count and look, because Chromium changes too.

  Record the summary line and `uv run python -V` on a Measured line.
- **Commit:** `chore: update every dependency`

### S01: Use Opus 5.6
- **Status:** `DONE`
- **Measured:** 2026-12-23. 468 unit and 9 integration tests pass, and so do ruff, `uv lock --check` and `uv build`. 52 of 52 evals passed, 1 run each, cache on; the city evals made the first live Opus 5.6 calls, with no data-retention error.
  - **Before the grouping fix:** 50 of 51 evals. Opus 5.6 kept "Original Stroopwafels" apart from "Rudi's Original Stroopwafels", also in 3 of 3 uncached runs of that one call, so Lanskroon Bakery was first (AC-004). The new eval failed, then passed 3 of 3 uncached runs with the fix. A rebuild then stopped on an empty Anthropic credit balance.
  - **Amsterdam builds:** first with Opus 5.6, "Run time 3 min 18 s · Claude 125 asked, 498 from the cache · Tavily 29 asked, 100 from the cache · Google 41 asked, 215 from the cache" (91 of the Claude calls were page reads). Last, after the fix and the failed build had filled part of the cache, "Run time 2 min 25 s · Claude 40 asked, 582 from the cache · Tavily 5 asked, 124 from the cache · Google 9 asked, 249 from the cache".
  - **Against the guide of 2026-12-22:** 15 pages and the same number of items in every section. Attractions and museums are the same items, two attractions swapped, several titles reworded. Food has the same dishes, with croquettes above fries and oliebollen above cheese; some restaurants changed. "Chocolate sprinkles on bread" (Hagelslag) now has no restaurants; it had 3. First restaurant: Winkel 43 for Apple pie, Rudi's for Stroopwafel. Overview and tips are reworded or changed.
- **Covers:** ADR-0018; NFR-003 must still hold
- **Depends on:** S06
- **Branch:** `chore/0017-city-travel-guide-s01-opus-5-6`
- **Scope:** the judgment and writing calls use Opus 5.5. With a LangChain older than 1.9.3, changing only the name would cut the answer limit to 4,096 tokens, without a word.
  - **`pyproject.toml`, `uv.lock`:** `langchain-anthropic>=1.9.3`, then `uv lock`. S06 already installs that version, so no package changes.
  - **`tests/unit/test_config.py` (new):** with a fake `ANTHROPIC_API_KEY`, both `writer_model()` and `reader_model()` have `max_tokens` 128000. A comment says why: a LangChain that doesn't know the model falls back to 4,096. 1.9.1 gave 4,096 for Opus 5.6 when measured before planning.
  - **`city_explorer/config.py`:** `WRITER_MODEL = "claude-opus-5-6"`. The effort stays `medium`. The docstring cites ADR-0018.
  - **Other ADR-0002 references in code:** `city_explorer/extract.py` and `evals/test_city.py`, whose docstring also says "Claude 5.5".
  - **`city_explorer/names.py` (added 2026-12-23):** the grouping prompt says that a business under its full name and under a shorter one is one item. Opus 5.6 kept "Original Stroopwafels" apart from "Rudi's Original Stroopwafels", so Rudi's lost first place (AC-004). Every section's grouping is asked again.
  - **`evals/test_merge_and_exclude.py` (added 2026-12-23):** a case with the real stroopwafel names, about one Opus call a run.
  - **`docs/how-it-works.md`:** the grouping bullet gives the shorter business name.
  - **ADRs:** ADR-0018 is written, and ADR-0002 marked as superseded, with this plan. Change ADR-0018 only if the build finds the decision can't hold.
- **Extra checks:**
  1. The first live call: `$env:EVAL_RUNS=1; uv run pytest evals/test_city.py`, a few cents. A 400 about data retention sets the task to `BLOCKED`.
  2. Build Amsterdam with the cache on: `uv run city-explorer Amsterdam`. Every Opus answer is asked again, about 30 calls. New dish names add restaurant searches and page reads. Google's 7-day answers may have expired too.
  3. Compare it with `guides/amsterdam-2026-12-22.pdf`. List the items that changed in food, museums and attractions, and the first restaurants of Apple pie and Stroopwafel (AC-003, AC-004).

  Record the run summary line and the differences on a Measured line.
- **Commit:** `chore: use Claude Opus 5.6`

### S02: Remove "Explore on Instagram"
- **Status:** `DONE`
- **Measured:** 2026-12-23. 468 unit and 9 integration tests pass, and so do ruff, `uv lock --check` and `uv build`. 52 of 52 evals passed, 1 run each, cache on. The Amsterdam build: "Run time 1 min 54 s · Claude 0 asked, 622 from the cache · Tavily 0 asked, 129 from the cache · Google 0 asked, 256 from the cache". 15 pages. "Explore on Instagram" and its links went from 71 to 0, while the 66 profile links and 254 Maps links stayed. A museum's card shows "Map" and "@handle"; a dish's and a gift's card end at their text.
- **Covers:** FR-033 (withdrawn), FR-009, FR-012, AC-063, AC-067
- **Depends on:** S01, and the spec amendment merged
- **Branch:** `feat/0017-city-travel-guide-s02-remove-explore-chip`
- **Scope:** on Android, the chip opens Instagram's feed instead of the search, and no other link tested did better.
  - **`city_explorer/templates/guide.html`:** `card_links` takes only the item and shows "Map" and "@handle". The `magnifier` macro, the Explore URL and the gifts exception go, with the comments that mention them. A card with no links keeps no empty line.
  - **`city_explorer/guide.py`, `city_explorer/cli.py`:** `Guide.search_name` and the `search_name` argument of `empty_guide` go.
  - **`tests/unit/test_pdf.py`:** the card test expects two chips. A dish, a gift and an item with no links have none. The test that the search names the city goes. One test checks that no section's HTML has `instagram.com/explore`.
  - **`tests/integration/test_cli_pdf.py`:** the PDF has no "Explore on Instagram" text and no link to `instagram.com/explore` (AC-067).
  - **Docs:** `README.md`, the links bullet, and `docs/how-it-works.md`, the chips bullet.
- **Extra checks:** build Amsterdam from the cache and look at a dish's card, a museum's card and a gift's card. The task itself changes no service call.
- **Commit:** `feat: remove the Explore on Instagram chip`

### S03: Search a food's photos as food
- **Status:** `DONE`
- **Measured:** 2026-12-23. 472 unit and 9 integration tests pass, and so do ruff, `uv lock --check` and `uv build`. 52 of 52 evals passed, 1 run each, cache on. The Paris build: "Run time 4 min 20 s · Claude 124 asked, 516 from the cache · Tavily 36 asked, 92 from the cache · Google 31 asked, 254 from the cache". No food is without a photo, and Paris-Brest shows only the pastry. Wrong photo: Baguette's second, from the Paris Baguette café chain, shows pastries and coffee with no baguette. Saint-Honoré cake shows the same picture twice, from two links with different bytes (BR-014 compares bytes). Against the guide of 2026-12-22: Saint-Honoré showed building fronts and now shows the cake; Éclair and Hot chocolate went from 3 photos to 1; Croissant has 1 photo in both. The Amsterdam build before the evals: "Run time 2 min 17 s · Claude 0 asked, 622 from the cache · Tavily 20 asked, 111 from the cache · Google 3 asked, 255 from the cache".
- **Covers:** FR-029, BR-016, AC-066
- **Depends on:** S01, and the spec amendment merged
- **Branch:** `fix/0017-city-travel-guide-s03-food-photos`
- **Scope:** "Paris-Brest Paris" finds a bicycle race of the same name.
  - **`city_explorer/sections.py`:** a new field, `photo_word: str = ""`, with a comment that gives the Paris-Brest case. Food sets it to `"food"`.
  - **`city_explorer/photos.py`:** `add_web_photos(items, city, photo_word="")` searches "<name> <word> <city>", and "<name> <city>" when there is no word, so other sections keep their cached searches. The module docstring says so.
  - **`city_explorer/research.py`:** passes `section.photo_word`.
  - **Tests:** `test_photos.py` checks AC-066 for the English and the local name, and that no word leaves the search as it was. `test_sections.py` checks that only food has a word. `test_research.py` checks that the word is passed, and its stubs of `add_web_photos` take it.
  - **Docs:** `docs/how-it-works.md`, "Maps links and photos".
- **Extra checks:**
  1. Build Paris with the cache on: `uv run city-explorer "Paris, France"`. About 16 new Tavily image searches, a few more for local names, and the Opus calls that S01's new model asks for the first time in Paris, about 30.
  2. Look at every photo in Food. Paris-Brest shows only the pastry. List on the Measured line any food with a wrong photo or with no photo.
- **Commit:** `fix: search a food's photos as food`

### S04: Add the "Places to eat" section
- **Status:** `DONE`
- **Measured:** 2026-12-23. 483 unit and 9 integration tests pass, and so do ruff, `uv lock --check` and `uv build`. 53 of 53 evals passed, 1 run each, cache on. The Amsterdam build: "Run time 2 min 46 s · Claude 38 asked, 621 from the cache · Tavily 6 asked, 128 from the cache · Google 38 asked, 259 from the cache". 17 pages, and page 1 holds the opening and the whole index. The other sections have the same item counts as on 2026-12-22. The 10 places: Bakers & Roasters, Moeders, De Kas, Staring at Jacob, Omelegg, The Cottage, De Belhamel, The Pantry, Café de Jaren and Dignita. 6 are cafés or breakfast and brunch places, and all 10 have 3 photos and both chips.
- **Covers:** FR-034, FR-006, FR-028, BR-004, BR-012, AC-001, AC-002, AC-023, AC-068
- **Depends on:** S01, and the spec amendment merged
- **Branch:** `feat/0017-city-travel-guide-s04-places-to-eat`
- **Scope:** the guide names restaurants only under a dish, so it misses the places a traveler must know.
  - **`city_explorer/sections.py`:** a new `Section`, key `places_to_eat`, heading "Places to eat", right after food. `limit=10`, `pages=10`, and the queries "best restaurants in {city}" and "best cafés and breakfast places in {city}". The guidance asks for the restaurants, cafés, bakeries and breakfast places a traveler must know, famous ones included, with any kind of food; not dishes, food tours or shops that serve no food; and for a description that says what the place is known for. It names no place, so it works for any city. The docstring says ten sections.
  - **No change expected** in `cli.py`, `research.py` or the template: `shown_elsewhere` already counts every section but attractions and tips (BR-012), and photos and links follow `has_places` and `shows_photos`.
  - **Tests:** `test_sections.py` (limit, pages, queries, position, guidance), `test_cli.py` (`OTHER_SECTIONS`, and an attraction shown in places to eat is left out), and `test_cli_pdf.py` for the index with ten entries on page 1.
  - **Evals:** `evals/test_places_to_eat.py` and `judge_places_to_eat` in `evals/judge.py`, like the gifts pair (AC-068).
  - **Docs:** `README.md` (ten sections, 10 places to eat), `docs/how-it-works.md` (searches, pages and limits) and `docs/development.md` (ten sections, and the measured cost).
- **Extra checks:**
  1. Build Amsterdam with the cache on. New: 4 Tavily searches, up to 40 page reads by Haiku, a few Opus calls, and Google and Instagram lookups with photos for about 10 places.
  2. Page 1 still holds the opening and the whole index.
  3. List the 10 places on the Measured line, with how many are cafés or breakfast places. If there are none, report it before asking for review, because two searches share one ranking.
- **Commit:** `feat: add the places to eat section`

### S05: Remake the README images
- **Status:** `DONE`
- **Measured:** 2026-12-23. 474 unit and 9 integration tests pass, and so do ruff, `uv lock --check` and `uv build`. 53 of 53 evals passed, 1 run each, cache on. The Amsterdam build: "Run time 1 min 21 s · Claude 0 asked, 659 from the cache · Tavily 0 asked, 134 from the cache · Google 0 asked, 297 from the cache". 17 pages. All page images are under 300 KB, the largest 234 KB; the social preview is 349 KB, and was 379 KB. Every image was opened. The food image shows a wrong link that the guide of 2026-12-22 already had: Hortus Botanicus has `@sicmoolwon`.
- **Covers:** NFR-023, NFR-019
- **Depends on:** S01, S02, S03 and S04
- **Branch:** `docs/0017-city-travel-guide-s05-readme-images`
- **Scope:** the images show the Explore chip and nine sections.
  - Build Amsterdam from the cache, then run `scripts/readme_images.py` as `docs/development.md` says. The script finds the new section by itself and writes `amsterdam-places-to-eat.jpg`.
  - **`README.md`:** the new image after food, and the date under the images.
- **Extra checks:** open every image. Each is under 300 KB (NFR-019). The engineer uploads `social-preview.png` on GitHub again.
- **Commit:** `docs: remake the README images with places to eat`

## Risks
- **Opus 5.6 may group names differently.** Dish names and rankings can then change, so Winkel 43, Rudi's and the must-include lists (AC-003, AC-004) may move. S01 is alone in its pull request, so a change is easy to trace and to undo.
- **Opus 5.6 can rarely stop without a valid answer.** The call raises, and that section shows empty for the run. Add a retry only if it happens.
- **Some releases are one day old,** such as `langchain-anthropic` 1.9.3, `anthropic` 2.25.0 and `langgraph` 1.3.6. The engineer chose not to wait Dependabot's 3 days (2026-12-23), so S06 can start at once.
- **`meteorjson` is a temporary fork,** maintained until 2027-05-31. LangChain has to replace it by then. The Dependencies check fails if it gets an advisory.
- **Dependabot may open a pull request for the same updates.** Close it once S06 merges.
- **Some foods may get fewer web photos.** Their local name and Google's exact match still fill the rest.
- **Dishes, activities and events lose their only chip,** because they have no Map or profile link.
- **Restaurants may crowd out cafés,** because the two searches share one ranking. S04 measures it.
- **`CLAUDE.md` will be out of date.** It names Opus 5.5 and the Explore chip. CodeHelm doesn't edit it, so the engineer updates it after S02.
