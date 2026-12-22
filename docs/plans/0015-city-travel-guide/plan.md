# Plan: 0015-city-travel-guide

Approved: 2026-12-22 at commit `3ad9fd2a701defa5d61866c0d8e0943fa255b01f`
Sources: `docs/specs/0001-city-travel-guide.md`, as amended on 2026-12-21 (A-058)
Postman: `none — the agent is a terminal app with no HTTP API (approved 2026-12-07)`

## Goal
**Goal:** Food shows up to 16 foods instead of 15 (FR-011, FR-027, BR-024, AC-002).

**Out of scope:**
- Food's searches, pages per search and prompts (A-058).
- Any other section, and the Amsterdam must-include lists.
- Q-001 to Q-003 stay open.

The spec holds every requirement, so this plan adds none. S01 covers each one that changes.

## Measured before planning (2026-12-22, from the cache, with the network blocked)
- After repeats are merged, Amsterdam's 16th food is Hagelslag. The first 15 are the ones the guide shows today.
- Hagelslag's restaurant searches aren't in the cache yet.

## Test commands
- Unit: `uv run pytest tests/unit`
- Integration: `uv run pytest tests/integration`
- Build / lint: `uv run ruff check .`, `uv run ruff format --check .`, `uv lock --check` and `uv build`
- Evals: `uv run pytest evals`. They call the real services with the keys in `.env` and spend credits.
  - **During the task:** `$env:EVAL_RUNS=1; uv run pytest evals` with the cache on, each case passing 1 of 1 runs. Build the Amsterdam guide first (S01's extra checks), so the evals replay it, in about 2 minutes.
  - **At audit:** `$env:NO_CACHE=1; Remove-Item Env:EVAL_RUNS -ErrorAction Ignore; uv run pytest evals`, each case passing 3 of 3 runs (NFR-003). Expect about 189 Tavily searches, at least 110 more for Instagram, and over 25 minutes.
  - **When an uncached run fails:** report the failure and its likely cause, and stop. Don't go on to a cached replay until the engineer decides.

## Decisions
- No new ADR, because this changes one number. Relied on:
  - [ADR-0001: Build the guide with a fixed research pipeline](../../adr/0001-fixed-research-pipeline.md): the limit is data in `sections.py`, so no step changes.
  - [ADR-0006: Cache the services' answers on disk](../../adr/0006-cache-service-answers-on-disk.md): no prompt text changes, so only the 16th food's lookups are new.
  - [ADR-0007: Read 10 pages per search](../../adr/0007-fewer-pages-per-search.md): the 16th food's two restaurant searches read 10 websites each.
  - [ADR-0010: Research each section with a fixed list of searches](../../adr/0010-searches-for-what-makes-a-city-distinct.md): food keeps its two queries.

## Tasks
### S01: Show 16 foods
- **Status:** `DONE`
- **Measured:** 2026-12-22, Amsterdam built with the cache on. 16 foods, none repeated, Hagelslag 16th. Bitterballen, Dutch apple pie and Stroopwafel show; Winkel 43 and Rudi's come first under their dishes. New lookups: 2 Tavily web searches, 1 image search, 1 Instagram search, 3 Google Maps, and 19 Claude calls (16 page reads, 1 translation, 1 name grouping, 1 attractions repeat check). Run time 2 min 0 s, 15 pages, 5,558,423 bytes, index on page 1. README page images 170 to 239 KB each, social preview 370 KB. Evals with `EVAL_RUNS=1`: 51 of 51 passed in 1 min 38 s.
- **Covers:** FR-011, FR-027, BR-024, AC-002, NFR-023, AC-055
- **Depends on:** none (`main` at `3ad9fd2` plus this plan)
- **Branch:** `feat/0015-city-travel-guide-s01-sixteen-foods`
- **Scope:** food shows 15 foods, and the engineer asked for one more (A-058).
  - **`city_explorer/sections.py`:** food's `limit` becomes 16, and its comment cites FR-011 and A-058. `queries`, `guidance` and `pages` don't change.
  - **Comments only:** the example heading becomes "Food (16)" in `city_explorer/templates/guide.html` (today "Food (10)") and `scripts/readme_images.py` (today "Food (15)").
  - **Unit tests:**
    - `tests/unit/test_sections.py`: food's limit is 16 (A-058).
    - `tests/unit/test_food.py`: the limit is 16, 16 dishes show with at most 3 restaurants each, and "nl" is searched 18 times (both food searches, then each of 16 dishes). Rename the test that says 15. The stub already lists 20 dishes.
    - `tests/unit/test_research.py`, AC-065: `stub_food` lists 17 foods instead of 16 (`Food 1` to `Food 15`). The merge is sent 17 titles, 16 show, and `Food 15` takes the free place. With only 16 foods the test would still pass, but it would no longer prove that the next food fills the place.
  - **Eval (`evals/test_food.py`):** at most 16 foods.
  - **Docs:** search the repository first for other places that give the old limit or counts. Leave finished plans and the measured results of earlier tasks as they are.
    - `README.md`: 16 foods.
    - `docs/how-it-works.md`: 16 foods in the limits, 16 dishes with their own restaurant search, and about 36 food searches instead of 34 (4, plus 2 for each of 16 foods).
    - `docs/development.md`, "Evals": 63 Tavily searches for the Amsterdam guide instead of 61, 36 of them for food; about 560 pages read (at most 632) instead of 540 (at most 612); and 189 searches for the 3 uncached runs instead of 183, in both places that give it.
  - **README images:** make them all again with `scripts/readme_images.py` from this task's Amsterdam guide, the social preview included, and update the date under them. Page 1's index and the food heading show the new count (NFR-023).
- **Extra checks:**
  1. Build the Amsterdam guide with the cache on: `uv run city-explorer Amsterdam`. Expect 2 Tavily web searches, up to 20 Haiku page reads and about 3 Opus calls, plus a few photo, Google Maps and Instagram lookups for Hagelslag and its restaurants. Tell the engineer this cost before starting.
  2. In that guide, check that 16 foods show with none repeated, the must-include foods and the #1 restaurants (AC-003, AC-004), and that page 1 still holds the index.
  3. Make the README images and open each one. Each page image stays under 300 KB (NFR-019).
  4. **Hand-off:** the engineer uploads the new `docs/images/social-preview.png` under Settings > General > Social preview.

  Record the 16 foods, the calls asked of each service, the run time, the pages and the PDF's size on the Measured line.
- **Commit:** `feat: show 16 foods`

## Risks
- **The 16th food may differ between uncached runs,** because it ranks low. No test requires it by name.
- **A slower first run.** Each city researches one more food's restaurants, and the guide gets slightly longer. Q-001 sets no limit yet.
- **AC-065 has not passed 3 uncached runs yet,** because plan 0014 skipped that check. The audit still has to show it.
- **`CLAUDE.md`** still gives 135 Tavily searches for the audit. CodeHelm doesn't edit it, so the engineer updates it.
