# Plan: 0008-city-travel-guide

Approved: 2026-12-10 at commit `b3a04f0b163120cca9e8212b6526774db5c0f647`
Sources: the code review of 2026-12-10, which measured the uncached Buenos Aires run of that morning, and the engineer's request of 2026-12-10 to plan its five proposals. Their answers of 2026-12-10:
- The engineer edits `CLAUDE.md`, with the text in this plan (1A).
- A page that fails to read is not counted as read (2A).
- S01's gain is measured with one uncached eval run after the change (3A).
- Name grouping asks only for groups of two or more names, checked cheapest first (4A).
- AC-047, AC-048 and AC-049 are approved (5).

`docs/specs/0001-city-travel-guide.md` is unchanged.
Postman: `none — the agent is a terminal app with no HTTP API (approved 2026-12-07)`

## Goal
**Goal:** Faster, cheaper and clearer runs that make the same guide:
- Attractions are researched while the other sections are, not after them.
- A page that fails to read is reported, not dropped in silence.
- Cached Opus calls share one helper, so the cache key rule lives in one place.
- Name grouping asks Opus only for groups of two or more names.

**Out of scope:**
- Any change to the spec, or a maximum run time or cost. Q-001 and Q-002 stay open.
- The cache keys of translations and page reads (ADR-0006).
- Turning the branches on the `food` and `tips` keys into flags. The `CLAUDE.md` rule is reworded instead.
- Editing `CLAUDE.md`. The engineer updates it:
  - **Now,** with this plan, because no task changes these lines:
    - **Line 66**, after the list of flags: "A rule shared by sections is a flag there, read in `research.py` or `rank.py`. Food and practical tips have their own shape, so code branches on their keys: food's restaurants and what counts as shown (`cli.py`), the tips review (`research.py`), and tips with no photos, as a numbered list (`guide.py`, the template)."
    - **Lines 75–76:** "Claude keys are `[MODEL, EFFORT, full prompt, schema]`, the schema being the answer's `model_json_schema()`, because Claude is sent it with the prompt (ADR-0006 amendment). A changed prompt, `Field` description, model or effort misses the cache. Translations are keyed by query and language only, so the local-language searches keep their wording."
  - **With S01:** lines 50–51 (see S01's extra checks).
  - **With S03:** line 72 (see S03's extra checks).

This plan's requirements are kept here, not in the spec, because they are about run time, failure reporting and cost, not what the traveler gets. They continue the numbering after NFR-019 and AC-046. Every requirement here is covered by a task.

## Test commands
- Unit: `uv run pytest tests/unit`
- Integration: `uv run pytest tests/integration`. Runs the CLI end to end with Claude, Tavily and Google stubbed, and prints a real PDF with Chromium.
- Build / lint: `uv run ruff check .` and `uv run ruff format --check .`
- Evals: `uv run pytest evals`. They call the real services with the keys in `.env` and spend credits.
  - **In each task:** `$env:EVAL_RUNS=1; uv run pytest evals` with the cache on, each case passing 1 of 1 runs.
    - S01 to S03 change no prompt, so this replays from the cache and calls no service. The exception is Google answers older than 7 days, which are asked again, about $1 per guide. S04 runs cheaper checks first (see its extra checks).
    - Expect `test_amsterdam_tips_are_practical_specific_and_varied[run1]` to fail from the cache, as the engineer accepted in S24–S26 of `0001-city-travel-guide`. Any other failure sets the task to `BLOCKED`.
  - **The Amsterdam check, in S01 to S03:** count the files in `.cache/` before and after the eval run. The count must not change, except one new file in `.cache/overview/` in S03. A new file means a prompt or a key changed, which these tasks must not do. If it happens, set the task to `BLOCKED` and list the new files' kinds.
  - **At audit:** `$env:NO_CACHE=1; Remove-Item Env:EVAL_RUNS -ErrorAction Ignore; uv run pytest evals`, each case passing 3 of 3 runs (NFR-003). It takes about 31 minutes and 135 Tavily searches, and costs roughly $6–10. It is needed because S04 changes the grouping prompt.
  - **When an uncached run fails:** report the failure and its likely cause, and stop. Don't go on to a cached replay until the engineer decides.

## Requirements
| ID | Requirement, or Given / When / Then | Basis |
|---|---|---|
| NFR-020 | Attractions are researched while the other sections are. They wait for those sections only to leave out the items they show (BR-012). The guide's content doesn't change. | EXPLICIT (request of 2026-12-10) |
| NFR-021 | A page the reader fails to read is reported, not dropped in silence: the terminal names the section, the page and the error, and the log holds the traceback (NFR-007). | EXPLICIT (request of 2026-12-10) |
| NFR-022 | Name grouping asks Opus only for groups of two or more names. | EXPLICIT (request of 2026-12-10) |
| AC-047 | NFR-020, BR-012: Given stubbed sections that take time, when the guide is built, then attractions' searches start before the other sections finish. Their repeat check starts only after every other section has finished, and gets all those sections' titles except tips. Given a full cache, when the Amsterdam guide is built on `main` and on the branch, then the two PDFs have the same text. | ASSUMPTION (approved 2026-12-10) |
| AC-048 | NFR-021, FR-026: Given a search whose second page fails to read, when the section is researched, then the terminal shows one "page read failed" line with that page's URL and the error. The progress line says "1 websites read", the log holds the traceback, the failed read isn't saved in the cache, and the first page's items rank as before. | ASSUMPTION (approved 2026-12-10) |
| AC-049 | NFR-022, BR-003, BR-010: Given names where some mean the same item, when they are grouped, then Opus's answer holds only groups of two or more names, and a name in no group keeps the page reader's English and local names. Given the three fixed-input grouping evals and the Amsterdam evals, when they run, then every case passes. | ASSUMPTION (approved 2026-12-10) |

## Decisions
- No new ADR. The tasks rely on these:
- [ADR-0001: Build the guide with a fixed research pipeline](../../adr/0001-fixed-research-pipeline.md): a section's steps and their order don't change. Only when attractions start changes (S01).
- [ADR-0002: Use Python 3.15, LangChain and two Claude models](../../adr/0002-python-langchain-claude.md): `ask_opus` keeps `with_structured_output(..., method="json_schema")` and sends no `temperature`. Model names and effort levels stay in `config.py` (S03).
- [ADR-0006: Cache the services' answers on disk](../../adr/0006-cache-service-answers-on-disk.md), with its amendment of 2026-12-09: S03 keeps every key as it is. S04 changes the grouping prompt and schema, so every grouping is asked again once.
- [ADR-0009: Observe runs with LangSmith traces and a local log file](../../adr/0009-observe-runs-with-langsmith-and-a-log-file.md): failures go through `say`, so the log holds their traceback (S02). The trace keeps one step per section (S01).
- Engineering choices, named in task scopes:
  - `research_section` takes `shown` as a function, which may wait for the other sections (S01).
  - `read_pages` returns `None` for a page that fails (S02, 2A).
  - The overview cache is cleared once, because its saved answer changes shape (S03).
  - `group_names` needs no code change, because a name missing from the groups already ranks under the reader's names (S04).

## Tasks
### S01: Research attractions alongside the other sections
- **Status:** `DONE`
- **Measured:** 2026-12-10.
  - 340 unit and 8 integration tests pass, and ruff is clean.
  - Cached evals with `EVAL_RUNS=1`: 41 of 42, the one failure being the expected tips case. `.cache/` stayed at 2538 files.
  - Same guide (check 1): two plain builds differed in two "Photos:" credit lines, because web images are downloaded again on every build. With both builds given the same downloads, the texts of `main` and the branch are the same.
  - Uncached run (check 2): 38 of 42 in 8 min 15 s, the guide built in 6 min 57 s. Failed:
    - `test_amsterdam_food_includes_the_must_haves`: Apple pie missing.
    - `test_amsterdam_first_restaurants`: follows from it, with no Apple pie dish to check.
    - `test_a_page_about_another_valencia_gives_nothing`: Haiku listed 2 items from the fixed page.
    - `test_amsterdam_tips_are_practical_specific_and_varied`: 2 weak tips, at most 1 allowed.
  - Rate limits (check 3): none of the run's traced calls ended in an error.
  - The engineer accepted the 4 failures as run-to-run variation (2026-12-10). They were not rerun.
- **Covers:** NFR-020, AC-047, BR-012, FR-026 (progress lines interleave, as in S15 of `0001-city-travel-guide`)
- **Depends on:** none (`main` at `b3a04f0`)
- **Branch:** `perf/0008-city-travel-guide-s01-attractions-alongside`
- **Scope:** attractions start only after every other section finishes (`cli.py:90`). But only their repeat check, `same_as_shown` (`research.py:101`), needs those sections. In the uncached Buenos Aires run of 2026-12-10, which took 10 min 31 s:
  - the other sections took 3 min 51 s;
  - then attractions' searches and reads took 2 min 38 s, and their name grouping 2 min 50 s;
  - then the repeat check took 6 s, and Google, photos and the PDF 65 s.

  The changes:
  - **`city_explorer/research.py`:**
    - `research_section(section, city, shown: Callable[[], list[str]] | None = None)`. When `shown` is given, it is called once, just before `same_as_shown`. It returns the titles other sections show, and may wait for them.
    - The docstring says so, citing BR-012.
  - **`city_explorer/cli.py`:**
    - `research_part(part, city, shown=None)` passes `shown` on.
    - `build_guide` submits the overview, the city photos and the other sections to the pool, as now, and keeps the sections' futures. Inside the same `with` block, it runs `research_part(attractions, city, shown)` on the main thread. `shown()` does `wait(others)` (from `concurrent.futures`), then returns `shown_elsewhere(guide)`.
    - `research_part` catches every error, so the futures never raise. The docstring replaces "Attractions go last".
  - **Unit tests:**
    - `tests/unit/test_cli.py`:
      - Replace `test_attractions_start_after_every_other_section_finishes` with `test_attractions_start_before_the_other_sections_finish` and `test_attractions_check_repeats_only_after_every_other_section_finishes` (AC-047).
      - `test_researched_sections_fill_the_guide` checks that all eight are researched, not that attractions come last.
      - The fakes of `research_section` take `shown=None` and call `shown()` when given, as the real one does. There are 7 here and 1 in `tests/unit/test_log.py`. `test_attractions_get_the_items_shown_in_other_sections` and `test_attractions_leave_out_dishes_and_restaurants` record `shown()`.
    - `tests/unit/test_research.py`:
      - The two tests that pass `["Rijksmuseum"]` pass `lambda: ["Rijksmuseum"]`.
      - New `test_shown_is_asked_once_after_ranking`.
  - **Docs:**
    - `docs/how-it-works.md` line 158: attractions are researched alongside the other sections, and leave out what those show once they are done.
    - `docs/development.md` lines 180–183: the time measured in this task.
- **Extra checks:**
  1. **Same guide, free:**
     - With the cache full, build the Amsterdam guide on `main` with `uv run city-explorer Amsterdam`, and copy the PDF aside, because the next build overwrites it.
     - Build it again on the branch.
     - A throwaway script, kept out of the repo, extracts each PDF's text with pypdf. The texts must be the same (AC-047).
     - Build on `main` first, so that any expired Google answers are refreshed before the branch build replays them.
  2. **Uncached run (3A):**
     - Run `$env:NO_CACHE=1; $env:EVAL_RUNS=1; uv run pytest evals --durations=5`. It takes about 10 minutes and costs roughly $2–3.
     - Record in Measured the whole run's time and the guide's build time: the setup of the first Amsterdam case in the durations list.
     - Then run `Remove-Item Env:NO_CACHE`.
     - S01 changes no prompt, so a must-include miss here is run-to-run noise. Report it and stop.
  3. **Rate limits:** the uncached run shows no section failing from a rate limit. If one fails, set the task to `BLOCKED`.
  4. **Hand-off:** give the engineer this text for `CLAUDE.md` lines 50–51: "2. `build_guide`: a `ThreadPoolExecutor(RESEARCH_WORKERS)` runs the overview (`writing.py`), the city photos and every section except attractions at the same time, while attractions run on the main thread. 3. Attractions wait for the other sections only at their repeat check: `shown()` waits for them, then returns `shown_elsewhere()`, so attractions leave out items already shown (BR-012)."
- **Commit:** `perf: research attractions alongside the other sections`

### S02: Report pages that fail to read
- **Status:** `DONE`
- **Measured:** 2026-12-10.
  - 341 unit and 8 integration tests pass, and ruff is clean.
  - Cached evals with `EVAL_RUNS=1`: 41 of 42, the one failure being the expected tips case. `.cache/` stayed at 2538 files.
- **Covers:** NFR-021, AC-048, FR-026, NFR-007
- **Depends on:** S01 (both change `research.py` and `tests/unit/test_research.py`)
- **Branch:** `fix/0008-city-travel-guide-s02-failed-page-reads`
- **Scope:** `extract.read_pages` turns a failed Haiku read into `[]` with no message (`extract.py:142`). The progress line still counts the page as read (`research.py:85`). If the API fails, such as when the credit ran out on 2026-12-08, a section comes out thin or empty with no reason given, and the log has no traceback (ADR-0009).
  - **`city_explorer/extract.py`, `read_pages`:**
    - It returns `list[list[ExtractedItem] | None]`, with `None` for a page that fails.
    - For each such page it calls `say(f"{section.heading} · page read failed: {page.url}: {error}", error)`, so the log holds the traceback (NFR-007).
    - A failed read is still never saved.
    - The docstring says so.
  - **`city_explorer/research.py`, `research_section`:**
    - It keeps only the pages that were read, and their lists.
    - The progress line counts those (FR-026), and they become the sources.
  - **Unit tests:**
    - `tests/unit/test_extract.py`: `test_a_page_that_fails_gives_an_empty_list` becomes `test_a_page_that_fails_gives_none_and_says_so`. It checks the page's URL and the error in the terminal line (capsys), and that the log record carries the error (caplog). `test_a_failed_read_is_not_saved` stays.
    - `tests/unit/test_research.py`: new `test_a_page_that_fails_is_not_counted_as_read` (AC-048). With two pages and the second failing, the line says "1 websites read", and the first page's items rank as before.
    - The stub of `read_pages` in `tests/integration/test_cli_pdf.py` keeps returning lists, so it needs no change.
  - **Docs:** `docs/how-it-works.md` line 100: a page that fails to read is named in the terminal and isn't counted as read.
- **Extra checks:** none
- **Commit:** `fix: report pages that fail to read`

### S03: Ask Opus through one cached helper
- **Status:** `DONE`
- **Measured:** 2026-12-10.
  - 341 unit and 8 integration tests pass, and ruff is clean.
  - Cached evals with `EVAL_RUNS=1`: 41 of 42, the one failure being the expected tips case.
  - `.cache/overview/` held 3 files, not 2: Amsterdam, Buenos Aires and Munich. All were moved out before the eval run.
  - The Amsterdam check: `.cache/` went from 2535 to 2536 files. The one new file is the Amsterdam overview, under the same name as before, so its key didn't change.
- **Covers:** none (ADR-0002, ADR-0006)
- **Depends on:** none (`main` at `b3a04f0`)
- **Branch:** `refactor/0008-city-travel-guide-s03-ask-opus`
- **Scope:** the same cached Opus call is written four times, each with its own `ask` and its own key: `city.py:81-90`, `tips.py:99-107`, `writing.py:52-59` and `names.py:146-155`. ADR-0006's amendment had to fix the keys in each place.
  - **`city_explorer/config.py`:** new `ask_opus[T: BaseModel](kind: str, prompt: str, schema: type[T]) -> T`.
    - It calls `writer_model().with_structured_output(schema, method="json_schema").invoke(prompt).model_dump()` through `cache.cached(kind, key, call)`.
    - The key is `[WRITER_MODEL, WRITER_EFFORT, prompt, schema.model_json_schema()]`, the same as today's.
    - It returns `schema.model_validate(...)`.
    - Its docstring says why the schema is in the key (ADR-0006).
  - **Callers:**
    - `city.find_cities` returns `ask_opus("cities", prompt, CityMatches).cities`.
    - `names.group_names` and `names.same_as_shown` call `ask_opus` with `NameGroups` and `Repeats`.
    - `tips.review_tips` returns `ask_opus("tips_review", prompt, TipsReview)`.
    - `writing.overview_from_pages` returns `ask_opus("overview", prompt, Overview).text`.
    - Remove the four `ask` functions, their key lines and the imports they no longer need. The docstrings say "cached by `ask_opus` (ADR-0006)".
    - `research.translate_query` and `extract.read_pages` keep their own keys: translations by query and language, and page reads in a batch.
  - **Unit tests:**
    - The Opus stubs move to `monkeypatch.setattr(config, "writer_model", ...)`, in `tests/unit/test_city.py` (2), `test_names.py` (1), `test_tips.py` (2), `test_writing.py` (1) and `test_judgment_cache.py` (`counting_writer`).
    - `test_the_key_holds_the_model_and_effort` patches `config.WRITER_EFFORT`.
    - No new test: `test_judgment_cache.py` already checks caching, the model and effort in the key, and the schema in the key for every caller.
  - **Docs:** none. `docs/how-it-works.md` already describes the keys as they stay.
- **Extra checks:**
  1. Before the eval run, delete `.cache/overview/` (2 files). The overview was saved as a plain string, and is now saved as `{"text": ...}`. An old file would fail to validate, and the guide would skip its overview. Rebuilding it costs one Opus call, a few cents.
  2. **The Amsterdam check:** the only new file after the eval run is the one in `.cache/overview/`. Any other new file means a key changed: set the task to `BLOCKED`.
  3. **Hand-off:** give the engineer this sentence to add to `CLAUDE.md` line 72: "Cached Opus calls go through `config.ask_opus(kind, prompt, schema)`, which builds the key; only page reads (batched, `extract.py`) and translations (`research.py`) build their own."
- **Commit:** `refactor: ask Opus through one cached helper`

### S04: Ask Opus only for groups of two or more names
- **Status:** `DONE`
- **Measured:** 2026-12-10.
  - 343 unit and 8 integration tests pass, and ruff is clean.
  - Single-name groups removed from the saved answers (check 1): 1 of 105 top titles changes, "BIMHUIS" to "Bimhuis".
  - The Amsterdam attractions grouping (check 2), 821 names:
    - `main`: 438 groups, 304 of them with one name, 38.7 KB, 174 s.
    - Branch: 127 groups, none with one name, 11.9 KB, 84 s.
  - The three fixed-input grouping evals (check 3): 3 of 3.
  - Cached evals with `EVAL_RUNS=1` (check 4): 42 of 42, the tips case included, in 2 min 53 s. A replay afterwards also passed 42 of 42.
  - New files in `.cache/` from check 4: `page_reads` 35, `name_groups` 18, `place-photos` 6, `places` 4, `images` 2, `search` 2, `tips_review` 2, `same_as_shown` 1, `translation` 1.
  - Amsterdam has the same 10 dishes. "Herring" is now "Raw herring", and "Croquettes" is now "Croquette".
- **Covers:** NFR-022, AC-049, BR-003, BR-010, BR-013
- **Depends on:** S03 (both change `names.py`)
- **Branch:** `perf/0008-city-travel-guide-s04-groups-of-two-or-more`
- **Scope:** the prompt says "Put every number in exactly one group", so Opus writes out every name again. In the Buenos Aires run of 2026-12-10, attractions sent 747 names and got back 399 groups in a 41.7 KB answer. 275 of those groups had a single name. The call took 2 min 50 s, the slowest step of the run. Every section shows the same pattern.
  - **`city_explorer/names.py`:**
    - `PROMPT`: "Put every number in exactly one group." becomes "List only groups of two or more names, and put a number in at most one group."
    - `NameGroups.groups`: "The groups of two or more names that mean the same item; leave out a name that means no other."
    - `NameGroup.members`: "The numbers of the names in this group, two or more."
    - The module docstring says only groups of two or more names come back.
    - No code change: a name missing from the groups already ranks under the page reader's names (`rank.py:121-123`).
  - **Unit tests** (`tests/unit/test_names.py`):
    - New `test_prompt_asks_only_for_groups_of_two_or_more`: the rule is in the prompt, and "exactly one group" isn't.
    - New `test_a_name_in_no_group_is_left_out_of_the_map`.
  - **Evals:** two fixed cases look up a name that stands alone, which would now raise `KeyError`. They use `groups.get(...)`:
    - `test_one_activity_under_different_names_is_one_group` (Vondelpark);
    - `test_a_stadium_and_its_tour_are_one_group` (Olympic Stadium).
  - **Docs:**
    - `docs/how-it-works.md` lines 108–111: a name that matches no other keeps the name the page reader gave it.
    - `docs/development.md`: the grouping cost measured in this task.
- **Extra checks,** cheapest first. Any must-include miss sets the task to `BLOCKED`.
  1. **Free, on `main` before the change:**
     - A throwaway script, kept out of the repo, replays the Amsterdam research of every section from the cache: `searches`, `search_pages`, `read_pages`, `group_names` and `rank_items`.
     - For each section, it compares the top titles from today's groups with the top titles when the single-name groups are removed.
     - Record in Measured how many shown titles change, and which.
  2. **Timing:**
     - A throwaway script times the Amsterdam attractions `group_names` call, on `main` and on the branch. The searches and reads come from the cache, with `NO_CACHE=1` set only around `group_names`.
     - That is 2 Opus calls, well under $1.
     - Record the names sent, the groups returned, the answer's size and the seconds.
  3. **The three fixed-input grouping evals:** `$env:EVAL_RUNS=1; uv run pytest evals -k "names_become_one_item or under_different_names or stadium_and_its_tour_are_one_group"`. A few cents.
  4. **Every eval with `EVAL_RUNS=1` and the cache on:**
     - Every grouping is asked again, about 18 Opus calls, plus the later steps whose prompts change, such as the tips review and the repeat check. This costs less than one guide.
     - Record the new files in `.cache/` by kind.
     - The tips eval may pass or fail differently from the cache.
- **Commit:** `perf: ask Opus only for groups of two or more names`

## Risks
- **More Claude calls at once (S01).** Attractions read 8 pages at a time while the other sections do. The uncached Buenos Aires run of 2026-12-10 showed no rate-limit retries at today's level, and LangChain retries a rate-limited call. S01's uncached run checks this.
- **A miss in the uncached run (S01).** S01 changes no prompt, so a must-include miss would be run-to-run noise, not the change. It is reported, and the engineer decides.
- **The overview cache (S03).** If `.cache/overview/` isn't deleted, the guide skips its overview and prints "Overview · writing failed". Only the engineer's cache has these files; CI has no cache.
- **Single items renamed (S04).** A name that matches no other now shows as Haiku wrote it, not as Opus renamed it, and Google is searched with that name. Check 1 measures this before the change, and the evals catch must-include misses.
- **A smaller gain (S04).** Opus may still return some single-name groups. They are harmless, as today, but save less. Check 2 measures it.
- **The tips eval (S04).** The tips' grouping prompt changes, so their ranking and review may change. The failure accepted from the cache may come out differently.
- **Cache expiry.** Google answers saved on 2026-12-09 and 2026-12-10 expire after 7 days. A cached eval run after that asks Google again, about $1 per guide, and rewrites the same files, so the Amsterdam check still holds.
- **Order.** S01 → S02, and S03 → S04. S03 can start at any time.
