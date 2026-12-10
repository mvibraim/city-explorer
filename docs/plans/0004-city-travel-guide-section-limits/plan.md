# Plan: 0004-city-travel-guide-section-limits

Approved: 2026-12-09 at commit `d337174730b41abf0f3e5b3756dbedc33e9612f5`
Renamed: from `city-travel-guide-section-limits` on 2026-12-10, when CodeHelm 4.9.0 began numbering plans. Its task branches and `Task: city-travel-guide-section-limits/<task-id>` commits keep the old name.
Sources: `docs/specs/0001-city-travel-guide.md` (FR-010, FR-014 and AC-002 amended and A-039 added by this plan) and the engineer's request of 2026-12-09
Postman: `none — the agent is a terminal app with no HTTP API (approved 2026-12-07)`

## Goal
**Goal:** The guide shows up to 20 touristic attractions and up to 8 sunset spots, instead of the brief's 15 and 5 (A-039).
**Out of scope:**
- The Amsterdam must-include lists (AC-003). LuminAir and Coffeeshops stay out (A-025, A-038, A-039).
- More searches or more pages per search. The extra items come from lower in the same ranking (ADR-0007, ADR-0010).
- The limits of the other sections.

This plan covers FR-010, FR-014 and AC-002, and checks AC-003 again. No requirement it touches is left uncovered.

## Test commands
- Unit: `uv run pytest tests/unit`
- Integration: `uv run pytest tests/integration`. Runs the CLI end to end with Claude, Tavily and Google stubbed, and prints a real PDF with Chromium.
- Build / lint: `uv run ruff check .` and `uv run ruff format --check .`
- Evals: `uv run pytest evals`. They call the real services with the keys in `.env` and spend credits.
  - **In the task:** run them with `EVAL_RUNS=1` and the cache on (PowerShell: `$env:EVAL_RUNS=1; uv run pytest evals`), each case passing 1 of 1 runs.
    - Expect `test_amsterdam_tips_are_practical_specific_and_varied[run1]` to fail from the cache, as the engineer accepted in S24–S26 of `0001-city-travel-guide`. This plan doesn't change tips research.
    - Any other failure sets the task to `BLOCKED`.
  - **At audit:** run them with `NO_CACHE=1` and the default `EVAL_RUNS=3` (PowerShell: `$env:NO_CACHE=1; Remove-Item Env:EVAL_RUNS -ErrorAction Ignore; uv run pytest evals`), each case passing 3 of 3 runs (NFR-003).
    - Estimate: about 35 minutes and 135 Tavily searches, as before, plus about 8 more Google Places lookups with photos per run.

## Decisions
- No new ADR: a limit is data in `sections.py`.
- [ADR-0001: Build the guide with a fixed research pipeline](../../adr/0001-fixed-research-pipeline.md): the limits are section data, read by `research.py`.
- [ADR-0006: Cache the services' answers on disk](../../adr/0006-cache-service-answers-on-disk.md): with the cache on, only Google for the new items and one Opus call to find the attractions shown elsewhere run again. That call's prompt changes because sunset spots show 3 more items.
- [ADR-0007: Read 10 pages per search, and 6 for a dish's restaurants](../../adr/0007-fewer-pages-per-search.md) and [ADR-0010: Research each section with a fixed list of searches, including what makes the city distinct](../../adr/0010-searches-for-what-makes-a-city-distinct.md): searches and page counts don't change.

## Tasks
### S01: Show up to 20 attractions and 8 sunset spots
- **Status:** `DONE`. Measured on 2026-12-09 from the cache. Evals with `EVAL_RUNS=1`: 33 passed, and only `test_amsterdam_tips_are_practical_specific_and_varied[run1]` failed, as expected. The Amsterdam guide has 20 attractions and 8 sunset spots. The PDF went from 11 pages and 12,699,532 bytes to 12 pages and 14,936,002 bytes. LuminAir is 1st in sunset spots and Coffeeshops is 15th in attractions, as ordinary ranked items (A-025 and A-038 only say they are not must-includes). The new attractions are 16 Hortus Botanicus, 17 Oude Kerk, 18 NDSM Wharf, 19 STRAAT Museum and 20 Amsterdamse Bos; the new sunset spots are 6 W Lounge, 7 GAPP and 8 Skinny Bridge. Weak: Coffeeshops and Foodhallen have thin descriptions, and Skinny Bridge is a bridge more than a sunset venue, but all can be done or seen.
- **Covers:** FR-010, FR-014, AC-002, AC-003 (checked again); A-039
- **Depends on:** none (`main` at `d337174`, with local-highlights S03 merged)
- **Branch:** `feat/city-travel-guide-section-limits-s01-raise-limits`
- **Scope:**
  - **`city_explorer/sections.py`:**
    - Attractions: `limit=20  # FR-010, A-039`.
    - Sunset spots: `limit=8  # FR-014, A-039`.
    - Queries, guidance and `pages` don't change.
  - **Unit tests:**
    - `tests/unit/test_sections.py`, `test_section_limits`: expects attractions 20 and sunset spots 8.
    - `tests/unit/test_research.py`, `test_items_shown_elsewhere_are_left_out_before_the_limit`: 22 items with limit 20 (`range(1, 23)`), and expects 20 titles. With 17 items it would still pass, but no longer test that repeats are left out before the limit.
    - `tests/unit/test_research.py`, `test_places_are_checked_on_google_after_repeats_are_left_out`: expects `"limit": 20`.
  - **Evals:** no new case. `test_amsterdam_limits_and_item_content` and `test_amsterdam_sections_include_the_must_haves` read the limits from `SECTIONS`.
  - **Docs:** README.
    - "How a section is ranked" says 20 attractions and 8 sunset spots, and "up to 20" where attractions take the places of items shown elsewhere.
    - "Evals" adds the measured extra Google lookups, and the PDF's page count and size before and after.
- **Extra checks:**
  1. **Before the change,** render the Amsterdam guide on `main` from the cache (`uv run city-explorer Amsterdam`, no service call). Record its page count and PDF size.
  2. Run the evals with `EVAL_RUNS=1` and the cache on.
     - Research replays from the cache. Google looks up about 8 new places with their photos, Tavily searches images for items with fewer than 3 photos, and Opus finds the attractions shown elsewhere once.
     - That is under $1 and a few minutes.
     - If AC-002 or AC-003 fails, set the task to `BLOCKED`.
  3. Render the Amsterdam guide again from the cache, and record in the status:
     - the 20 attractions and 8 sunset spots;
     - whether LuminAir and Coffeeshops are among them;
     - the page count and PDF size, before and after;
     - any new item that is weak, or that a traveler can't do or see.
     
     A section with fewer items than its limit doesn't block the task, because the limits are maximums. Record it.
- **Commit:** `feat: show up to 20 attractions and 8 sunset spots`

## Risks
- **Weaker items at the end:** attractions 16 to 20 and sunset spots 6 to 8 are on fewer pages. A city trait or a place far from the city may get in. Extra check 3 records them.
- **Sunset spots and bars overlap more:** more rooftop bars may show in both sections, which AC-020 allows. BR-012 then leaves them out of attractions.
- **A longer guide:** about 1–2 more pages, up to 24 more photos, and slightly more cost and time per guide.
- **Cache expiry:** the cached Google answers were saved on 2026-12-09 and expire after 7 days. A run after 2026-12-16 asks Google again, about $1 per guide.
- **The observability plan** (`0002-city-travel-guide-observability`) is approved and not started. It changes different files, and only the README may conflict.
