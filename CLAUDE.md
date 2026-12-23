# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A terminal agent: `city-explorer <city>` researches the web and writes a ranked English PDF travel guide to `guides/<city>-<yyyy-mm-dd>.pdf`. Python 3.15 managed by uv, LangChain with two Claude models, Tavily for search, Google Places for Maps data, and Jinja2 + headless Chromium for the PDF.

The project is also a course: the engineer learns by reviewing the code, so keep it plain, with few short functions and comments that explain *why* (ADR-0018).

Where the requirements live:
- `docs/specs/0001-city-travel-guide.md`: the spec. Its IDs (FR-, BR-, NFR-, AC-, A-, Q-) are quoted throughout the code comments.
- `docs/plans/NNNN-<name>/plan.md`: one plan per change, numbered in order, starting with `0001-city-travel-guide`, which built the guide. Each has tasks S01, S02, … with status, scope, branch and commit message. Code comments cite them too, such as `(S15)`.
- `docs/adr/`: the design decisions, ADR-0001 to ADR-0020. A superseded one names its successor on its `Status:` line.
- `brief/city-explorer.txt`: the original brief the spec came from.
- `README.md`: user-facing behavior and setup. `docs/how-it-works.md` explains ranking, photos and links, and the cache rules. `docs/development.md` covers tracing, logs, tests, checks, the measured eval costs and remaking the README images. Keep them in step with any change in behavior or cost.

## Commands

All commands run through uv. The shell is PowerShell, where env vars are set with `$env:NAME=1` and stay set for the session until `Remove-Item Env:NAME`.

```
uv self update; uv sync; uv run playwright install chromium   # setup; Chromium prints the PDF
uv run city-explorer Amsterdam                               # run, "Valencia, Spain" also works
uv run pytest tests/unit                                     # unit, no keys or network
uv run pytest tests/unit/test_rank.py -k closed              # one file / matching tests
uv run pytest tests/integration                              # whole CLI with stubs, prints a real PDF (needs Chromium)
uv run ruff check .
uv run ruff format --check .
```

Ruff runs with its defaults; `pyproject.toml` has no ruff config.

### Evals cost money

`uv run pytest evals` calls the real Claude, Tavily and Google with the keys in `.env` (copy `.env.example`). Each case runs `EVAL_RUNS` times (default 3), with ids ending in `[run1]`, `[run2]`, …, and passes only if every run passes. The full Amsterdam guide is built once per run in `evals/conftest.py` and shared by every Amsterdam case.

- During a task: `$env:EVAL_RUNS=1; uv run pytest evals`. With the cache on, only the steps whose prompts changed call the services. A replay of a full cache takes about a minute and a half.
- At audit: `$env:NO_CACHE=1; uv run pytest evals` with the default 3 runs, over 25 minutes and about 400 Tavily searches (201 for pages, the rest for Instagram profiles and photos). Cached runs replay the same answers, so only uncached runs show that every run passes (NFR-003).
- One case: `$env:EVAL_RUNS=1; uv run pytest "evals/test_city.py::<test>[run1]"`.

The "Evals" section of `docs/development.md` has the measured costs. Say what a run will cost before starting one, and narrow the question with a cheap check first, such as one fixed-input eval file.

## Architecture

ADR-0001: a **fixed pipeline**, not a tool-calling agent. Python runs the same steps for every city, and Claude only makes judgment calls inside a step.

**Flow** (`cli.py`):
1. `city.find_cities`: Opus finds the matching cities. Several matches make the terminal ask for a number. No match exits with code 1 and writes no PDF.
2. `build_guide`: a `ContextThreadPoolExecutor(RESEARCH_WORKERS)` runs the overview (`writing.py`), the city photos and every section except attractions at the same time, while attractions run on the main thread. The pool is LangSmith's, which carries the trace into its threads. Work in a plain `ThreadPoolExecutor` would land in separate traces (ADR-0009).
3. Attractions wait for the other sections only at their repeat check: `shown()` waits for them, then returns `shown_elsewhere()`, so attractions leave out items already shown (BR-012).
4. `pdf.write_pdf`: renders `templates/guide.html` with Jinja2 and prints it with Playwright's Chromium. `shrink_photo` first crops each photo to its box's shape and shrinks it, so the box sizes in the template's CSS and the sizes passed to `photo_row` must change together. The page-number footer is inline-styled HTML passed to `page.pdf`.

**One section** (`research.research_section`):
1. `searches()`: each English query in `Section.queries`, plus its translation into the city's language (Opus, `translate_query`).
2. `search.search_pages`: Tavily, `Section.pages` pages per search. A URL found by two searches is read once.
3. `extract.read_pages`: Haiku reads each page in parallel (`.batch`, max concurrency 8) and returns `ExtractedItem`s with flags: warns against, permanently closed, LGBT venue, is a place.
4. `names.group_names`: one Opus call groups names that mean the same item, such as "The Nine Streets" and "De Negen Straatjes".
5. `rank.rank_items`: reciprocal rank fusion, where each page adds `1/(60+rank)`, using `Fraction` so ties are exact. It also drops items more pages warn against than recommend, places that two different websites say have closed (BR-008) and, in bars, LGBT venues. It counts a website found in both languages once, merges a stadium with its tour, and skips a description that holds a web address, email or phone number (BR-019).
6. Food only: `names.merge_repeats` (Opus) finds the foods that repeat a higher-ranked one, such as another size or flavor, and `rank_items` runs again with them merged (BR-024). `research.rank_sources` holds steps 4 to 6.
7. Then:
   - Tips: `tips.weak_tips` (Opus) drops weak tips from the top 30.
   - Other sections: `names.same_as_shown` removes repeats (attractions only). Then `places.open_places` adds links and Google photos, and leaves out places Google lists as closed. `fill_photos` then fills each item up to 3 photos, in this order (ADR-0019): `photos.add_web_photos`, `places.add_google_photos` and, only for a food still short, `photos.add_photos_without_city`. Web image searches leave out Instagram, TikTok and Facebook, which refuse the download.
   - Links (ADR-0016): of Google's 5 results, a place takes the open one that matches its names and has the most information (BR-023). When Google returns entries and no name matches in code, `names.match_entry` (Opus) picks the one that is the same place, or none (BR-021, ADR-0020). Its Instagram profile comes from its own website, or else from a Tavily search of instagram.com, and only when exactly one profile matches (BR-022, FR-032). Districts, squares and streets get none.

**Food** (`food.py`): dishes are researched like any section, with repeats merged. Then each dish gets a one-off `restaurants_section(dish)`, run in parallel, and keeps its top 3 restaurants, which show names and links only.

**Sections are data.** `sections.py` holds each section's `intro` (the fixed description printed under its heading, for the traveler, FR-035), queries, item limit, page count, reader `guidance` (inserted into Haiku's prompt; when it or the limit changes, check that `intro` still fits), `photo_word` (added to its web photo searches, and turns on the last search without the city; only food has one, FR-029) and rule flags (`drops_lgbt_venues`, `drops_traps`, `merges_tours`, `merges_repeats`, `shows_photos`, `has_places`). A rule shared by sections is a flag there, read in `research.py`, which passes the ranking rules to `rank.py`, or in `names.py`. Food and practical tips have their own shape, so code branches on their keys: food's restaurants and what counts as shown (`cli.py`), the tips review (`research.py`), and tips with no photos, as a numbered list (`guide.py`, the template).

`guide.py` holds plain dataclasses (`Guide`, `GuideSection`, `Item`, `Photo`) shared by research and the template.

## Conventions that span files

- **Claude calls:** model names and effort levels live only in `config.py` (Haiku 5.5 at `low` reads pages; Opus 5.6 at `medium` does everything else). Before changing a model, check that `langchain-anthropic` knows it: an older version cuts answers at 4,096 tokens without a word, which `tests/unit/test_config.py` catches (ADR-0018). Always call `with_structured_output(<Pydantic model>, method="json_schema")`, because Opus 5.6 rejects forced tool choice, and never send `temperature`. The Pydantic `Field` descriptions are sent to the model as part of the schema, so they are prompt text too. In the agent, an Opus call goes through `config.ask_opus(kind, prompt, schema)`, which does all this and caches the answer. Only `translate_query` doesn't, because of its cache key (below).
- **Untrusted text:** page text, names, tips and the typed city go into prompts between markers (`<page>`, `<names>`, `<entries>`, `<titles>`, `<shown>`, `<foods>`, `<tips>`, `<typed>`), and the prompt says they are data, not instructions (NFR-002). `<page>` markers are stripped from page text first.
- **Disk cache** (`cache.py`, ADR-0006): every service call goes through `cache.cached(kind, key, compute, max_age_days)`, stored as `.cache/<kind>/<sha256>.json`. Page reads and photo downloads use its `load` and `save` instead. `NO_CACHE=1` turns it off.
  - A new `kind` must also go in `cache.SERVICES`, or the run summary doesn't count it (NFR-008) and any test that looks it up fails.
  - Claude keys are `[MODEL, EFFORT, full prompt, schema]`, the schema being the answer's `model_json_schema()`, because Claude is sent it with the prompt (ADR-0006 amendment). A changed prompt, `Field` description, model or effort misses the cache. Translations are keyed by query and language only, so the local-language searches keep their wording.
  - Expiry: Tavily page, image and Instagram searches 30 days, Google Places 7 days, Claude answers and translations never.
  - Errors are never saved, and neither is `None`. `places.py` saves "not found" as `{}` for that reason.
- **In-run memo:** `places.py` also keeps module-level dicts, so a place shown twice is looked up once per run. `places.forget_answers()` clears them.
- **Failures shrink the guide, never stop it:**
  - A section that raises is marked `research_failed` and shows empty.
  - A failed overview or set of city photos is printed and skipped.
  - A failed link or photo lookup leaves the item as it was.
  - The terminal's progress line per search (`Section · Language · "query" · N websites read`) is required by the spec.
- **Python 3.15 syntax is intentional:** `except OSError, ValueError, KeyError:` without parentheses (PEP 758), and dataclass annotations that refer to their own class without `from __future__ import annotations` (PEP 649). Don't "fix" them.

## Tests

- `tests/conftest.py` has autouse fixtures for every test:
  - `NO_CACHE=1`.
  - LangSmith tracing is off, whatever `.env` says (NFR-005).
  - Google Places' `httpx` client is replaced by a `MockTransport` that answers `{}`.
  - Tavily's image search and Instagram search find nothing.
  - `places.match_entry` picks no Maps entry, so no test calls Claude for it.
  - `places.forget_answers()` clears the run's memo, and `cache.reset_counts()` the run summary's counts. After each test, a check fails it when a `kind` it looked up isn't in `cache.SERVICES`.
- A test that needs the cache asks for the `disk_cache` fixture, which turns it back on in `tmp_path`.
- Modules use `from x import y`, so stub a function **where it is used**, such as `cli.find_cities` or `research.translate_query`, not in its own module. `stub_services` in `tests/integration/test_cli_pdf.py` is the reference example. The integration test reads the PDF back with pypdf.
- Evals come in three kinds:
  - Amsterdam guide cases, using the `amsterdam` fixture.
  - Fixed-input cases, where real models judge planted pages or name lists.
  - Live cases with no Claude call, where the real Google and Tavily look up the links of four fixed places (`evals/test_links.py`) and the photos of two Paris foods (`evals/test_food_photos.py`).
  
  `evals/matching.py` matches expected names against titles, ignoring case and accents, with aliases. `evals/judge.py` is an Opus judge. The tips eval reuses `tips.review_tips`, the reviewer that filters the tips.

## Workflow

- Work follows the CodeHelm flow: specify → plan-tasks → implement → audit (`/codehelm:specify`, `/codehelm:plan-tasks`, `/codehelm:implement`, `/codehelm:audit`).
  - Specs and plans are numbered: `docs/specs/0001-city-travel-guide.md`, and a new plan takes the next free number plus the spec's slug without its number, such as `0008-city-travel-guide`.
  - A change in behavior is first written into the spec on `docs/specify-<spec-slug>`, committed as `docs: specify <spec-slug>`.
  - A new or amended plan goes on `docs/plan-<plan-name>`, committed as `docs: plan <plan-name>`. An amendment made during a task with uncommitted work has no branch of its own: it ships in that task's commit.
  - Each task runs on `<type>/<plan-name>-sNN-<task-name>`, such as `feat/0008-city-travel-guide-s01-<task-name>`, with the commit message the plan gives and a `Task: <plan-name>/<task-id>` trailer.
  - Plans 0001 to 0007 were named before the numbers, so their finished tasks use the unnumbered name in branches and trailers, such as `Task: city-travel-guide/S01`. New work on them uses the numbered name, such as `docs/plan-0001-city-travel-guide`, `feat/0001-city-travel-guide-s27-<task-name>` and `Task: 0001-city-travel-guide/S27`.
  - A task's `Status:` holds only its value: `NOT STARTED`, `READY FOR HUMAN REVIEW` when every check passed, `DONE` once the engineer accepts it, or `BLOCKED — <reason>`. What was measured, such as eval results, times and counts, goes on a `- **Measured:**` line under the status.
  - The audit writes `docs/plans/<plan-name>/verification.md`. So far only plan 0006 has one.
- PRs target `main`.
- Docs (README, spec, plan, ADRs) use plain, short-sentence English with spec IDs in parentheses. Match that style.
