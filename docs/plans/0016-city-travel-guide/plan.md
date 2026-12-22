# Plan: 0016-city-travel-guide

Approved: 2026-12-22 at commit `b4a50ac`
Sources: the request of 2026-12-22, and NFR-008 and AC-031 in `docs/plans/0002-city-travel-guide-observability/plan.md`
Postman: `none — the agent is a terminal app with no HTTP API (approved 2026-12-07)`

The engineer's answers of 2026-12-22:
- The failing Dependencies check is fixed outside this plan, in its own pull request, as the orjson advisories were on 2026-12-10.
- The guard against an unlisted kind lives in the tests, not in `cache.load`. An error there could empty a guide section over a counting mistake.
- This plan runs no evals, because no prompt, model or search changes.

## Goal
**Goal:** The run summary and the run's trace count Instagram searches as Tavily answers (NFR-008, AC-031).

**Out of scope:**
- What is searched, and what is cached and for how long.
- The summary's format, and separate counts for pages, images and Instagram.
- The ignored Pillow advisory, which has its own pull request.

NFR-008 and AC-031 already ask for every Tavily answer, so this plan adds no requirement and the spec doesn't change.

## Measured before planning (2026-12-22, no service called)
- `instagram_results` in `city_explorer/search.py` caches its answers under the kind `instagram`. `SERVICES` in `city_explorer/cache.py` doesn't list that kind, so `counts()` skips it. The bug dates from S03 of plan 0010 (2026-12-19).
- The last Amsterdam run from the cache showed `Tavily 0 asked, 96 from the cache`. Instagram searches are not in that number. They were about 37 for Amsterdam when measured on 2026-12-19, before food grew to 16 dishes.
- The guard, tried on today's code from outside the repository, failed for the 3 Instagram search tests in `tests/unit/test_search.py` and for no other test. All 474 unit and integration tests passed.

## Test commands
- Unit: `uv run pytest tests/unit`
- Integration: `uv run pytest tests/integration`
- Build / lint: `uv run ruff check .`, `uv run ruff format --check .`, `uv lock --check` and `uv build`
- Evals: none (approved 2026-12-22)

## Decisions
- No new ADR, because this lists one more kind. Relied on:
  - [ADR-0006: Cache the services' answers on disk](../../adr/0006-cache-service-answers-on-disk.md): every service call is looked up in the cache first, so that is where answers are counted.
  - [ADR-0009: Observe runs with LangSmith and a log file](../../adr/0009-observe-runs-with-langsmith-and-a-log-file.md): the summary gives each service's answers, asked and from the cache, in the terminal and on the trace.

## Tasks
### S01: Count Instagram searches in the run summary
- **Status:** `DONE`
- **Measured:** 2026-12-22, Amsterdam from the cache: `Run time 1 min 41 s · Claude 0 asked, 617 from the cache · Tavily 0 asked, 125 from the cache · Google 0 asked, 252 from the cache`. Tavily rose from 96 by 29 (about 37 expected).
- **Covers:** NFR-008, AC-031
- **Depends on:** the pull request `ci: ignore the pillow advisory until a fix is released` merged, because Dependencies is a required check
- **Branch:** `fix/0016-city-travel-guide-s01-count-instagram-searches`
- **Scope:** the Tavily count leaves out every Instagram search, so a run looks cheaper than it was.
  - **`tests/conftest.py`:** the autouse fixture `no_counts` also checks, after each test, that every kind in `cache.lookups` is listed in `cache.SERVICES`. Its message names the missing kind and where to add it. A comment says why: `counts()` skips an unlisted kind without a word. Add this first, and see it fail for the 3 Instagram search tests.
  - **`city_explorer/cache.py`:** `SERVICES` gains `"instagram"` under Tavily. Nothing else changes.
  - **`tests/unit/test_cache.py`:** `("Tavily", "instagram")` joins the cases of `test_a_miss_is_asked_of_its_service_and_a_hit_comes_from_the_cache`.
  - **Docs:** `docs/development.md`, "Run summary": Tavily's count holds the page, image and Instagram searches.
- **Extra checks:**
  1. Build the Amsterdam guide with the cache on: `uv run city-explorer Amsterdam`, about 1 min 30 s. The Tavily count should rise from 96 by about 37, with Claude and Google as in the last run (617 and 252). Expect no service call until about 2026-12-27, when Google's 7-day answers start to expire. After that, tell the engineer the Google cost before starting.

  Record the summary line on the Measured line.
- **Commit:** `fix: count Instagram searches in the run summary`

## Risks
- **The guard only sees kinds that a test uses.** A new kind with no test would still be missed.
- **Earlier counts are too low.** Logs and traces from 2026-12-19 until this fix leave out Instagram searches, so their Tavily figures can't be compared with later ones.
- **`CLAUDE.md`** already says that a new kind must be listed in `cache.SERVICES`, so it stays correct. CodeHelm doesn't edit it.
