# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A terminal agent: `city-explorer <city>` researches the web and writes a ranked English PDF travel guide to `guides/<city>-<yyyy-mm-dd>.pdf`. Python 3.15 managed by uv, LangChain with two Claude models, Tavily for search, Google Places for Maps data, and Jinja2 + headless Chromium for the PDF.

The project is also a course: the engineer learns by reviewing the code, so keep it plain, with few short functions and comments that explain *why* (ADR-0002).

Where the requirements live:
- `docs/specs/0001-city-travel-guide.md`: the spec. Its IDs (FR-, BR-, NFR-, AC-, A-, Q-) are quoted throughout the code comments.
- `docs/plans/NNNN-<name>/plan.md`: one plan per change, numbered in order, starting with `0001-city-travel-guide`, which built the guide. Each has tasks S01, S02, … with status, scope, branch and commit message. Code comments cite them too, such as `(S15)`.
- `docs/adr/`: the design decisions, ADR-0001 to ADR-0014.
- `brief/city-explorer.txt`: the original brief the spec came from.
- `README.md`: user-facing behavior and setup. `docs/how-it-works.md` explains ranking, photos and links, and the cache rules. `docs/development.md` covers tracing, logs, tests, checks and the measured eval costs. Keep them in step with any change in behavior or cost.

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
- At audit: `$env:NO_CACHE=1; uv run pytest evals` with the default 3 runs, about 25 minutes and 135 Tavily searches. Cached runs replay the same answers, so only uncached runs show that every run passes (NFR-003).
- One case: `$env:EVAL_RUNS=1; uv run pytest "evals/test_city.py::<test>[run1]"`.

The "Evals" section of `docs/development.md` has the measured costs. Say what a run will cost before starting one, and narrow the question with a cheap check first, such as one fixed-input eval file.

## Architecture

ADR-0001: a **fixed pipeline**, not a tool-calling agent. Python runs the same steps for every city, and Claude only makes judgment calls inside a step.

**Flow** (`cli.py`):
1. `city.find_cities`: Opus finds the matching cities. Several matches make the terminal ask for a number. No match exits with code 1 and writes no PDF.
2. `build_guide`: a `ThreadPoolExecutor(RESEARCH_WORKERS)` runs the overview (`writing.py`), the city photos and every section except attractions at the same time, while attractions run on the main thread.
3. Attractions wait for the other sections only at their repeat check: `shown()` waits for them, then returns `shown_elsewhere()`, so attractions leave out items already shown (BR-012).
4. `pdf.write_pdf`: renders `templates/guide.html` with Jinja2 and prints it with Playwright's Chromium. The page-number footer is inline-styled HTML passed to `page.pdf`.

**One section** (`research.research_section`):
1. `searches()`: each English query in `Section.queries`, plus its translation into the city's language (Opus, `translate_query`).
2. `search.search_pages`: Tavily, `Section.pages` pages per search. A URL found by two searches is read once.
3. `extract.read_pages`: Haiku reads each page in parallel (`.batch`, max concurrency 8) and returns `ExtractedItem`s with flags: warns against, permanently closed, LGBT venue, is a place.
4. `names.group_names`: one Opus call groups names that mean the same item, such as "The Nine Streets" and "De Negen Straatjes".
5. `rank.rank_items`: reciprocal rank fusion, where each page adds `1/(60+rank)`, using `Fraction` so ties are exact. It also drops warned, closed and LGBT items, keeps one page per website, and merges a stadium with its tour.
6. Then:
   - Tips: `tips.weak_tips` (Opus) drops weak tips from the top 30.
   - Other sections: `names.same_as_shown` removes repeats (attractions only). Then `places.open_places` adds Google Maps and Instagram links and Google photos, and leaves out places Google lists as closed. `photos.add_web_photos` and `places.add_google_photos` then fill each item up to 3 photos (ADR-0008).

**Food** (`food.py`): dishes are researched like any section. Then each dish gets a one-off `restaurants_section(dish)`, run in parallel, and keeps its top 3 restaurants, which show names and links only.

**Sections are data.** `sections.py` holds each section's queries, item limit, page count, reader `guidance` (inserted into Haiku's prompt) and rule flags (`drops_lgbt_venues`, `drops_traps`, `merges_tours`, `shows_photos`). A rule shared by sections is a flag there, read in `research.py` or `rank.py`. Food and practical tips have their own shape, so code branches on their keys: food's restaurants and what counts as shown (`cli.py`), the tips review (`research.py`), and tips with no photos, as a numbered list (`guide.py`, the template).

`guide.py` holds plain dataclasses (`Guide`, `GuideSection`, `Item`, `Photo`) shared by research and the template.

## Conventions that span files

- **Claude calls:** model names and effort levels live only in `config.py` (Haiku 5.5 at `low` reads pages; Opus 5.5 at `medium` does everything else). Always call `with_structured_output(<Pydantic model>, method="json_schema")`, because Opus 5.5 rejects forced tool choice, and never send `temperature`. The Pydantic `Field` descriptions are sent to the model as part of the schema, so they are prompt text too.
- **Untrusted text:** page text, names and tips go into prompts between markers (`<page>`, `<names>`, `<titles>`, `<tips>`), and the prompt says they are data, not instructions (NFR-002). `<page>` markers are stripped from page text first.
- **Disk cache** (`cache.py`, ADR-0006): every service call goes through `cache.cached(kind, key, compute, max_age_days)`, stored as `.cache/<kind>/<sha256>.json`. `NO_CACHE=1` turns it off.
  - Claude keys are `[MODEL, EFFORT, full prompt, schema]`, the schema being the answer's `model_json_schema()`, because Claude is sent it with the prompt (ADR-0006 amendment). A changed prompt, `Field` description, model or effort misses the cache. Translations are keyed by query and language only, so the local-language searches keep their wording.
  - Expiry: Tavily searches and images 30 days, Google Places 7 days, Claude answers and translations never.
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
  - Google Places' `httpx` client is replaced by a `MockTransport` that answers `{}`.
  - Tavily image search is stubbed out.
  - `places.forget_answers()` clears the run's memo.
  - The `disk_cache` fixture turns the cache back on in `tmp_path`.
- Modules use `from x import y`, so stub a function **where it is used**, such as `cli.find_cities` or `research.translate_query`, not in its own module. `stub_services` in `tests/integration/test_cli_pdf.py` is the reference example. The integration test reads the PDF back with pypdf.
- Evals come in two kinds:
  - Amsterdam guide cases, using the `amsterdam` fixture.
  - Fixed-input cases, where real models judge planted pages or name lists.
  
  `evals/matching.py` matches expected names against titles, ignoring case and accents, with aliases. `evals/judge.py` is an Opus judge. The tips eval reuses `tips.review_tips`, the reviewer that filters the tips.

## Workflow

- Work follows the CodeHelm flow: specify → plan-tasks → implement → audit (`/codehelm:specify`, `/codehelm:plan-tasks`, `/codehelm:implement`, `/codehelm:audit`).
  - Specs and plans are numbered: `docs/specs/0001-city-travel-guide.md`, and a new plan takes the next free number plus the spec's slug without its number, such as `0008-city-travel-guide`.
  - A change in behavior is first written into the spec on `docs/specify-<spec-slug>`, committed as `docs: specify <spec-slug>`.
  - A new or amended plan goes on `docs/plan-<plan-name>`, committed as `docs: plan <plan-name>`. An amendment made during a task with uncommitted work has no branch of its own: it ships in that task's commit.
  - Each task runs on `<type>/<plan-name>-sNN-<task-name>`, such as `feat/0008-city-travel-guide-s01-<task-name>`, with the commit message the plan gives and a `Task: <plan-name>/<task-id>` trailer.
  - Plans 0001 to 0007 were named before the numbers, so their finished tasks use the unnumbered name in branches and trailers, such as `Task: city-travel-guide/S01`. New work on them uses the numbered name, such as `docs/plan-0001-city-travel-guide`, `feat/0001-city-travel-guide-s27-<task-name>` and `Task: 0001-city-travel-guide/S27`.
  - A task's `Status:` holds only its value: `NOT STARTED`, `READY FOR HUMAN REVIEW` when every check passed, `DONE` once the engineer accepts it, or `BLOCKED — <reason>`. What was measured, such as eval results, times and counts, goes on a `- **Measured:**` line under the status.
  - The audit writes `docs/plans/<plan-name>/verification.md`. No plan has been audited yet.
- PRs target `main`. The local `origin/HEAD` is stale and still points at `docs/specify-city-travel-guide`.
- Docs (README, spec, plan, ADRs) use plain, short-sentence English with spec IDs in parentheses. Match that style.
