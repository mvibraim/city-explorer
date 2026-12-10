# Plan: 0002-city-travel-guide-observability

Approved: 2026-12-09 at commit `b041d3a` (first approved at `a65e69f`)
Renamed: from `city-travel-guide-observability` on 2026-12-10, when CodeHelm 4.9.0 began numbering plans. Its task branches and `Task: city-travel-guide-observability/<task-id>` commits keep the old name.
Sources: `docs/specs/0001-city-travel-guide.md` (unchanged) and the engineer's request of 2026-12-09. Amended on 2026-12-09, approved by the engineer, for the drift after the local-highlights, section-limits, any-city and CI plans merged. Amended again on 2026-12-09, after S03, to add S05 (agent environments), approved by the engineer. S05 reviewed and amended the same day, approved by the engineer: ADR-0013, a session's environment set with `$env:`, a unit test on `.env.example`, a check for a bad setting, and S05 after S04.
Postman: `none — the agent is a terminal app with no HTTP API (approved 2026-12-07)`

## Goal
**Goal:** The engineer can see what happens when the agent runs, so problems can be debugged. Each run is one LangSmith trace that follows the pipeline step by step and shows which answers came from the cache. Each run also writes a local log file with full error details, and ends with a summary of its run time and service calls. Traces are filed under a LangSmith agent environment, such as local or production.
**Out of scope:** any change to research, prompts, ranking or the PDF. Recording eval scores as LangSmith experiments is left to a later plan. Measuring the Claude cost of an uncached guide (Q-002) is left to the engineer; after S04, one traced run shows it. This plan's requirements are kept here, not in the spec, because they serve the engineer, not the traveler. They continue the spec's numbering. The spec's own items continue at AC-032 to AC-036, and the CI plan took NFR-009 to NFR-013 and AC-037 to AC-042, so S05 takes NFR-014 and AC-043, and the next free IDs are NFR-015 and AC-044.

## Test commands
- Unit: `uv run pytest tests/unit`
- Integration: `uv run pytest tests/integration`. Runs the CLI end to end with Claude, Tavily and Google stubbed, and prints a real PDF with Chromium.
- Build / lint: `uv run ruff check .`, `uv run ruff format --check .`, `uv lock --check` and `uv build`
- Evals: `uv run pytest evals`, each case passing 1 of 1 runs with the cache on (PowerShell: `$env:EVAL_RUNS=1; uv run pytest evals`).
  - This plan changes no prompt, so the run replays from the cache: no Claude, Tavily or Google call, free, about 1–2 minutes.
  - Expect 41 of 42. `test_amsterdam_tips_are_practical_specific_and_varied[run1]` fails from the cache, as the engineer accepted in S24–S26 of `0001-city-travel-guide`. Any other failure sets the task to `BLOCKED`.
  - At audit, run the same cached command. The uncached 3-of-3 run (NFR-003) belongs to the `0001-city-travel-guide` audit, because this plan doesn't change what the AI does.
  - With tracing on, an eval run also sends traces to LangSmith: one per Amsterdam guide, plus one per top-level traced step or Claude call in the fixed-input cases. S01 records the number.

Each task's pull request also passes the seven required checks on GitHub: Lint, Format, Unit tests, Integration tests, Build, Dependencies and CodeQL. They run with no keys and no `.env` (ADR-0012).

## Requirements
| ID | Requirement, or Given / When / Then | Basis |
|---|---|---|
| NFR-004 | With tracing on, each run is one LangSmith trace. Its steps are the city lookup, each section (searches, page reads, grouping, ranking, Maps and photos), the overview and the PDF. Each Claude call and Tavily search shows its input, output, tokens and time. An answer taken from the cache is marked as cached. | ASSUMPTION (approved 2026-12-09) |
| NFR-005 | Tracing is on only when `.env` turns it on, and never in unit or integration tests. With tracing off, or with LangSmith unreachable, the guide is written as today. | ASSUMPTION (approved 2026-12-09) |
| NFR-006 | No API key and no photo data goes into a trace or a log file. | ASSUMPTION (approved 2026-12-09) |
| NFR-007 | Each run writes a log file under `logs/` with the terminal's lines, each with its time and thread, and the full traceback of any failed step. | ASSUMPTION (approved 2026-12-09) |
| NFR-008 | At the end of a run, the terminal shows the run time and, for each service (Claude, Tavily, Google), the answers asked of it and the answers taken from the cache. The run's trace holds the same figures. | ASSUMPTION (approved 2026-12-09) |
| AC-027 | NFR-004, NFR-006: Given tracing on in `.env`, when `city-explorer Amsterdam` runs, then LangSmith shows one trace for the run. It holds the city lookup, the guide, each of the eight sections with the steps inside it, each dish's restaurants as `Food · <dish>`, the overview, the city photos and the PDF. The sections researched in parallel sit inside the run's trace, not in traces of their own. No input, output or error in the trace contains image data or an API key. | ASSUMPTION (approved 2026-12-09) |
| AC-028 | NFR-004: Given a full cache and tracing on, when the Amsterdam guide is built again, then the trace shows the same steps. Each step answered from the cache shows how many of its answers came from it, and no Claude call appears. | ASSUMPTION (approved 2026-12-09) |
| AC-029 | NFR-005: Given tracing off, when a guide is built, then nothing is sent to LangSmith and the PDF is written as before. Given tracing on in `.env`, when the unit and integration tests run, then nothing is traced. Given tracing on and LangSmith unreachable, when a guide is built, then the PDF is written and the exit code is 0. | ASSUMPTION (approved 2026-12-09) |
| AC-030 | NFR-006, NFR-007: Given a section whose research raises, when the run ends, then the terminal shows its one-line "research failed" message as before, and the run's log file holds that line with its time and thread, followed by the full traceback. The log file holds no API key. | ASSUMPTION (approved 2026-12-09) |
| AC-031 | NFR-008: Given any run, when the PDF is saved, then the terminal shows the run time and, for Claude, Tavily and Google, the answers asked and the answers taken from the cache. The run's trace holds the same figures as metadata. | ASSUMPTION (approved 2026-12-09) |
| NFR-014 | With tracing on, each run's trace is filed under the `city-explorer` agent in LangSmith, in the environment that `LANGSMITH_AGENT_ENVIRONMENT` names: `local`, `development`, `staging` or `production`. | ASSUMPTION (approved 2026-12-09) |
| AC-043 | NFR-014: Given tracing on and `.env` set as `.env.example` shows, when `city-explorer Amsterdam` runs, then its trace shows under the agent's `local` environment. Given the same `.env` and `$env:LANGSMITH_AGENT_ENVIRONMENT="staging"`, when it runs again, then its trace shows under `staging`. Given `LANGSMITH_PROJECT` is also set, when it runs, then nothing is traced, the terminal shows LangSmith's warning, the PDF is saved and the exit code is 0. | ASSUMPTION (approved 2026-12-09) |

## Decisions
- [ADR-0009: Observe runs with LangSmith traces and a local log file](../../adr/0009-observe-runs-with-langsmith-and-a-log-file.md) (S01–S04)
- [ADR-0013: File traces under a LangSmith agent environment](../../adr/0013-file-traces-under-a-langsmith-agent-environment.md) (S05)
- [ADR-0001: Build the guide with a fixed research pipeline](../../adr/0001-fixed-research-pipeline.md): the trace's steps follow the pipeline's functions.
- [ADR-0002: Use Python 3.15, LangChain and two Claude models](../../adr/0002-python-langchain-claude.md): LangChain sends each Claude call and Tavily search to LangSmith.
- [ADR-0006: Cache the services' answers on disk](../../adr/0006-cache-service-answers-on-disk.md): `cache.load` marks cached answers (S02) and counts them (S04).
- [ADR-0012: Check every pull request with GitHub Actions, without keys or paid services](../../adr/0012-check-pull-requests-without-keys.md): the checks run the tests with no `.env`, and Build fails on a stale `uv.lock`.

## Tasks
### S01: Trace each run as one LangSmith trace
- **Status:** `DONE`. Measured on 2026-12-09:
  - 286 unit and 8 integration tests pass; ruff, `uv lock --check` and `uv build` pass. Cached evals: 41 of 42, the accepted tips failure.
  - Extra check 1: `evals/test_city.py` uncached, 10 of 10 passed. It sent 10 traces, with 10 Opus calls, each with tokens and time, tagged `eval` and `run1`.
  - Extra check 2: a cached Amsterdam run took 91 s, the same as with tracing off. One trace of 24 steps, as AC-027 lists them. `.cache/` stayed at 1,039 files.
  - Extra check 3: that trace holds no `data:image` and none of the 4 keys in `.env` (LangSmith's included). It holds 399 `<image>` placeholders.
  - Extra check 4: with LangSmith unreachable, the PDF was saved and the exit code was 0. The end of the run waited 43 s, and the terminal showed LangSmith's warnings.
  - Extra check 5: with no `.env` and a blank `LANGSMITH_API_KEY`, all 294 tests pass and tracing is off.
  - A full cached eval run (`EVAL_RUNS=1`) with tracing on sent 12 traces.
- **Covers:** NFR-004 (the run, city lookup, sections, overview, city photos, PDF), NFR-005, NFR-006 (traces), AC-027 (all but the steps inside a section, which S02 adds), AC-029
- **Depends on:** none (`main` at `2edceee`)
- **Branch:** `feat/city-travel-guide-observability-s01-langsmith-traces`
- **Scope:** LangChain already sends each Claude call and Tavily search to LangSmith when `.env` turns tracing on. This task adds the steps around them, so one run is one trace (ADR-0009). `langsmith` 0.16.9 is already installed as a dependency of LangChain.
  - **`pyproject.toml`:** add `langsmith>=0.16`, because the code now imports it. Then run `uv lock` and commit `uv.lock`, or the Build check fails (AC-039).
  - **`.env.example`:** a LangSmith block with:
    - `LANGSMITH_TRACING=false`;
    - `LANGSMITH_API_KEY=`, with where to create a key;
    - `LANGSMITH_PROJECT=city-explorer`;
    - a commented-out `LANGSMITH_ENDPOINT=https://eu.api.smith.langchain.com` for EU accounts.
  - **`config.py`:** after `load_dotenv()`, `langsmith.configure(client=Client(anonymizer=...))`. The anonymizer comes from `langsmith.anonymizer.create_anonymizer` and replaces the pattern `data:image/[^\s"']+` with `<image>` (NFR-006).
    - It applies to every run, LangChain's included, because LangChain's tracer uses the same global client.
    - Photos travel as base64 data URIs (`guide.Photo.data_uri`), about 52 MB per guide, so they must never leave the machine.
    - API keys aren't in any traced input: LangChain keeps its keys secret, and the Google key is read inside `places.py`. Extra check 3 confirms this.
    - The client is built when `config.py` is imported, so it must work with no LangSmith key: CI runs the tests with no `.env` (ADR-0012). Extra check 5 confirms this.
  - **Steps** (`@traceable`):
    - `cli.main`: the run, the top of the trace. After the city is chosen, it adds the city's label as metadata (`get_current_run_tree()`, which is None when tracing is off). The run's time includes the traveler's choice when the name is ambiguous.
    - `city.find_cities`.
    - `cli.build_guide`: inside the run's trace for the CLI, and the top of its own trace in evals, which call it directly.
    - `writing.write_overview`, `places.city_photos` and `pdf.write_pdf`.
  - **Sections:** each section is a step named after its heading, such as "Museums", through `with langsmith.trace(part.section.heading, inputs={"city": city.name}):` inside the `try` of `cli.research_part`.
    - A section's error shows on its step, then the `except` outside the `with` marks it as research failed, as today (AC-012).
    - In `food.research_food`, each dish's restaurants are a step named `Food · <dish>`, the same way, inside `restaurants(dish)`.
  - **Thread pools:** `cli.build_guide` and `food.research_food` use `langsmith.utils.ContextThreadPoolExecutor` instead of `concurrent.futures.ThreadPoolExecutor`. It copies the trace's context into each thread, so the parallel sections (S15) stay inside the run's trace. LangChain's `.batch` already does this for page reads.
  - **`tests/conftest.py`:** a session-scoped autouse fixture calls `langsmith.configure(enabled=False)`, so no test traces, whatever `.env` says (NFR-005). It works in every thread, unlike an environment variable, which LangSmith reads once and caches.
  - **`evals/conftest.py`:**
    - An autouse fixture runs each case inside `langsmith.tracing_context(tags=["eval", f"run{eval_run}"], metadata={"eval_case": request.node.name})`, so a failing case can be found in LangSmith.
    - The `amsterdam` fixture builds the guide inside its own `tracing_context(metadata={"eval_case": "amsterdam guide"})`, so the guide's trace isn't named after the first case that asked for it.
    - To run the evals without tracing, set `$env:LANGSMITH_TRACING="false"`, because `load_dotenv` doesn't override a variable already set.
  - **Unit tests** (new `tests/unit/test_tracing.py`), with `tracing_context(enabled="local")`, LangSmith's mode that builds the runs without sending them:
    - With the section research stubbed, a section researched in the pool has the same `trace_id` as `build_guide`'s run, and its step is named after its heading.
    - The anonymizer turns `{"photos": [{"data_uri": "data:image/jpeg;base64,AAAA", "credit": "Jan"}]}` into `<image>` for the data URI and keeps "Jan".
    - With `LANGSMITH_TRACING=true` in the environment, tracing is still off in tests, in the main thread and in a pool thread. The test clears LangSmith's cached environment (`langsmith.utils.get_env_var.cache_clear()`) before and after.
  - **Docs:**
    - README gets a new section, "Tracing, logs and metrics": creating a LangSmith account and key, the `.env` lines, US or EU, what a trace shows, and that tests never trace.
    - It also covers that evals are tagged `eval`, `run<n>` and `eval_case`, and the free plan's limits: 5,000 traces a month, kept 14 days, with a guide as 1 trace.
- **Extra checks:**
  1. With tracing on, run `$env:NO_CACHE=1; $env:EVAL_RUNS=1; uv run pytest evals/test_city.py`, then `Remove-Item Env:NO_CACHE`. That is about 10 Opus calls, a few cents. In LangSmith, each Opus call shows its tokens and time, tagged `eval` and `run1`.
  2. With tracing on, run `uv run city-explorer Amsterdam` from the cache.
     - One trace holds the city lookup, the guide, the eight sections, one `Food · <dish>` step per dish under Food, the overview, the city photos and the PDF. No section has a trace of its own.
     - The number of files in `.cache/` doesn't change.
  3. A throwaway script, kept out of the repo, reads that trace's runs with `langsmith.Client().list_runs(trace_id=...)`. It checks that no input, output or error contains `data:image` or any of the three keys in `.env`. Reading from LangSmith is free.
  4. Run from the cache with `$env:LANGSMITH_ENDPOINT="http://127.0.0.1:9"`, an address where nothing listens. The PDF is saved and the exit code is 0. Record in the status how long the end of the run waits. Then `Remove-Item Env:LANGSMITH_ENDPOINT`.
  5. Before pushing, run `uv run pytest tests/unit tests/integration` with `LANGSMITH_API_KEY` blank and no `.env`, as CI does: every test passes and nothing is traced.
  
  Record in the status the number of traces the eval run sent with tracing on.
- **Commit:** `feat: trace each guide in LangSmith`

### S02: Trace the steps inside a section and mark cached answers
- **Status:** `DONE`. Measured on 2026-12-09:
  - 303 unit and 8 integration tests pass; ruff, `uv lock --check` and `uv build` pass. Cached evals: 41 of 42, the accepted tips failure.
  - A cached Amsterdam run with tracing on took 89 s. `.cache/` stayed at 1,039 files.
  - Its trace has 523 runs and no Claude call. Each section holds its searches, page reads, grouping, ranking, and Maps and photo steps. The steps that load from the cache are marked; 81 of the 163 `text_search` runs have no mark, because the run already remembered the answer.
  - That trace holds no `data:image` and none of the 4 keys in `.env`. It holds 984 `<image>` placeholders.
  - A step's child copies its metadata, so `read_pages` sets its `cached` mark aside while Haiku reads. Otherwise each Haiku call would look cached.
- **Covers:** NFR-004 (steps inside a section, cached answers), NFR-006, AC-027 (steps inside a section), AC-028
- **Depends on:** S01
- **Branch:** `feat/city-travel-guide-observability-s02-step-traces`
- **Scope:** after S01, a section's step holds only the Claude and Tavily calls LangChain sends. A run from the cache makes none, so its sections look empty. This task traces each research step and marks the answers taken from the cache.
  - **Steps** (`@traceable`), each under its own function name:
    - `research.translate_query`, `search.search_pages`, `extract.read_pages`;
    - `names.group_names`, `names.same_as_shown`, `rank.rank_items`, `tips.review_tips`;
    - `places.open_places`, `places.add_google_photos`, `places.text_search`, `places.download_photo`;
    - `photos.add_web_photos`, `photos.image_urls`.
  - Every cached call now sits inside a traced step:
    - `cities` in `find_cities`, `overview` in `write_overview` (S01);
    - `name_groups` and `same_as_shown` in `group_names` and `same_as_shown`;
    - `tips_review` in `review_tips`, `translation` in `translate_query`, `search` in `search_pages`;
    - `images` in `image_urls`, `page_reads` in `read_pages`, `places` in `text_search`, `place-photos` in `download_photo`.
  - **`cache.load`:** on a hit inside a trace, adds 1 to the current step's `cached` metadata.
    - The current step comes from `langsmith.get_current_run_tree()`, which is None when tracing is off, so nothing changes then.
    - A `read_pages` that took 8 of 10 pages from the cache shows `cached: 8`, with its 2 Haiku calls under it.
  - Photo data in the photo steps' inputs and outputs is replaced by `<image>` by S01's anonymizer.
  - **Unit tests**, with `tracing_context(enabled="local")` and the `disk_cache` fixture:
    - A traced function whose answer comes from the cache gets `cached: 1` on its run.
    - A miss leaves no `cached` mark.
    - With tracing off, `load` returns the same answers as before.
  - **Docs:** README's "Tracing, logs and metrics" lists the steps inside a section and explains the `cached` mark.
- **Extra checks:**
  - With tracing on, run `uv run city-explorer Amsterdam` from the cache.
    - Each section shows its searches, page reads, grouping, ranking, and Maps and photo steps, each with its `cached` mark and no Claude call (AC-028).
    - The number of files in `.cache/` doesn't change.
  - Run S01's throwaway script on this trace: no image data and no key.
  - Record the trace's number of runs in the status.
- **Commit:** `feat: trace each research step and mark cached answers`

### S03: Write each run's log to a file
- **Status:** `DONE`. Measured on 2026-12-09:
  - 317 unit and 8 integration tests pass; ruff, `uv lock --check` and `uv build` pass. Cached evals: 41 of 42, the accepted tips failure.
  - A cached Amsterdam run took 90 s and wrote a 49-line log, every line with its time and thread. `.cache/` stayed at 1,039 files.
  - That log holds none of the 4 keys in `.env` and no `data:image`.
  - A run that crashes also logs its traceback, as "The run failed". One did, when the PDF couldn't be overwritten.
  - With LangSmith unreachable, its warnings go to the log, masking its key. Those sent after the log closes still show in the terminal.
- **Covers:** NFR-006 (logs), NFR-007, AC-030
- **Depends on:** S02
- **Branch:** `feat/city-travel-guide-observability-s03-log-file`
- **Scope:** today a failed step prints one line with the error's message and loses its traceback (`cli.py:51`), and nothing is kept after the terminal closes.
  - **New `city_explorer/log.py`:**
    - `say(message, error=None)` prints the message as today and logs it at INFO. With an `error`, it logs at ERROR with the error's traceback (`exc_info=error`).
      - `print` stays for the terminal, because the evals read the progress lines from stdout with `contextlib.redirect_stdout` (AC-017). A logging handler made at start would keep writing to the original stdout.
    - `start_log(name) -> Path` adds a file handler to the root logger.
      - The file is `logs/<yyyy-mm-dd>-<hhmmss>-<slug>.log`, using `pdf.slugify` on the name as typed, because the city isn't known yet.
      - It uses UTF-8, level INFO, and the format `%(asctime)s %(threadName)s %(levelname)s %(name)s: %(message)s`.
      - `httpx` and `httpcore` stay at WARNING. `httpx` logs every request's URL at INFO, and the Google photo URL carries the API key (`places.py:177`) (NFR-006).
      - The libraries' own messages also reach the file, such as Anthropic's retries and rate limits, and LangSmith's warnings.
    - `stop_log()` removes and closes the handler and restores the levels.
  - **`cli.main`:**
    - Calls `start_log` first and `stop_log` in a `finally`, so each run, and each test that calls `main`, gets its own file.
    - The terminal's last line is `Log saved to <path>`.
  - **Call sites:** every `print` in `city_explorer` becomes `say`. These six `except` blocks pass their error:
    - `cli.research_part`;
    - the overview and the city photos in `cli.build_guide`;
    - `photos.add_web_photos`;
    - the lookup failures in `places.open_places` and `places.add_google_photos`.
  - **Library warnings:** a handler on the root logger turns off Python's last-resort handler, so library warnings that went to the terminal go to the log file only.
  - **`.gitignore`:** add `logs/`.
  - **Unit tests:**
    - `say` prints the same line as before and logs it (`caplog`).
    - With an error, the log record holds the traceback.
    - With the sections stubbed and one raising, `main` writes a log file under `logs/` holding the progress lines and the failed section's traceback, while the terminal shows only the one-line message (AC-030).
    - An `httpx` INFO record doesn't reach the file.
    - The integration tests already `chdir` to `tmp_path`, so their log files stay there.
  - **Docs:** README's "Tracing, logs and metrics": where the log files are, what they hold, and why `httpx`'s request lines are left out.
- **Extra checks:**
  - Run `uv run city-explorer Amsterdam` from the cache and open the log: every line has a time and a thread name.
  - A throwaway check confirms the log holds none of the three keys in `.env`.
  - The number of files in `.cache/` doesn't change.
- **Commit:** `feat: write each run's log to a file`

### S04: Show the run time and service calls at the end of a run
- **Status:** `DONE`. Measured on 2026-12-09:
  - 337 unit and 8 integration tests pass; ruff, `uv lock --check` and `uv build` pass. Cached evals: 41 of 42, the accepted tips failure.
  - A cached Amsterdam run with tracing on ended with `Run time 1 min 25 s · Claude 0 asked, 446 from the cache · Tavily 0 asked, 69 from the cache · Google 0 asked, 214 from the cache`. `.cache/` stayed at 1,039 files.
  - Its trace's metadata holds the same figures: `run_seconds` 85, `claude_cached` 446, `tavily_cached` 69, `google_cached` 214, and 0 for the three `_asked`.
- **Covers:** NFR-008, AC-031; also measures run time and service use for Q-001 and Q-002
- **Depends on:** S03
- **Branch:** `feat/city-travel-guide-observability-s04-run-summary`
- **Scope:** the README's eval costs were measured by hand, and the Claude cost was never measured. LangSmith shows Claude's tokens and cost (S01). This task adds what LangSmith doesn't know: Tavily and Google calls, and how much came from the cache.
  - **`cache.py`:**
    - `load` counts each lookup per kind, under a `threading.Lock`: a hit counts as taken from the cache, a miss or the cache turned off as asked of the service.
    - A map from kind to service:
      - Claude: `page_reads`, `cities`, `name_groups`, `same_as_shown`, `tips_review`, `overview`, `translation`;
      - Tavily: `search`, `images`;
      - Google: `places`, `place-photos`.
    - `counts()` returns, for each service, the answers asked and the answers taken from the cache. `reset_counts()` sets them to 0.
    - A lookup counts once for each answer looked up: two pages with the same text count twice, though Haiku reads them once (S12).
  - **`cli.main`:**
    - Resets the counts and starts a timer after "Guide for …", and stops it when the PDF is saved.
    - After the lists of empty sections and items without a photo, and before "Log saved to", it prints one line through `say`, such as `Run time 10 min 23 s · Claude 32 asked, 380 from the cache · Tavily 0 asked, 41 from the cache · Google 0 asked, 120 from the cache`. Under a minute, the time reads like `46 s`.
    - The run's trace gets the same figures as metadata: `run_seconds`, `claude_asked`, `claude_cached`, `tavily_asked`, `tavily_cached`, `google_asked`, `google_cached`.
  - **`tests/conftest.py`:** an autouse fixture resets the counts for each test.
  - **Unit tests:**
    - The counts for a hit, a miss and the cache turned off.
    - The summary line's format, in minutes and in seconds.
    - With `tracing_context(enabled="local")`, `main`'s run holds the figures as metadata.
  - **Docs:**
    - README's "Tracing, logs and metrics" describes the summary line.
    - The "Evals" section says to read Claude's cost in LangSmith instead of the Anthropic Console.
- **Extra checks:**
  - With tracing on, run `uv run city-explorer Amsterdam` from the cache.
  - Record the summary line in the status, and check that the trace's metadata holds the same figures.
- **Commit:** `feat: show the run time and service calls at the end of a run`

### S05: File traces under a LangSmith agent environment
- **Status:** `DONE`. Measured on 2026-12-09:
  - 338 unit and 8 integration tests pass; ruff, `uv lock --check` and `uv build` pass. Cached evals: 41 of 42, the accepted tips failure.
  - Extra check 1: a cached Amsterdam run showed 1 trace under `local`. `.cache/` stayed at 1,039 files.
  - Extra check 2: with `$env:LANGSMITH_AGENT_ENVIRONMENT="staging"`, its trace showed under `staging`.
  - Extra check 3: the cached eval run sent 24 traces, all under `local`.
  - Extra check 4: with `LANGSMITH_PROJECT` also set, the PDF was saved, the exit code was 0, and no trace showed under `local`, `staging` or the old project. The terminal showed `LangSmithWarning: The address from LANGSMITH_AGENT_ID and LANGSMITH_AGENT_ENVIRONMENT (...) and a configured project ('city-explorer') are both set in the environment, so calls that name no destination in code are not traced. Unset one of them.`, then `LangSmith is not tracing this call: ...`.
  - LangSmith caches the project name apart from the other variables, so the unit test also clears `get_tracer_project`'s cache. Without that, it read the project from the engineer's `.env`.
- **Covers:** NFR-014, AC-043
- **Depends on:** S04, because both tasks edit the README's "Tracing, logs and metrics".
- **Branch:** `feat/city-travel-guide-observability-s05-agent-environment`
- **Scope:** today every trace goes to one project, `LANGSMITH_PROJECT`, wherever it ran. This task files them under one agent, `city-explorer`, with an environment each (ADR-0013).
  - `langsmith` 0.16.9 reads `LANGSMITH_AGENT_ID` and `LANGSMITH_AGENT_ENVIRONMENT` itself (`langsmith/address.py`), and LangChain's tracer sends its runs to the same place. So no code in `city_explorer` changes.
  - `load_dotenv()` never overwrites a variable already set, so `$env:LANGSMITH_AGENT_ENVIRONMENT="staging"` beats the `.env` value for that session.
  - LangSmith takes one destination. With `LANGSMITH_PROJECT` also set, half an address or an unknown environment, it traces nothing and warns in the terminal; the guide is still written.
  - **Before editing:** the engineer creates an agent with the ID `city-explorer` in LangSmith ("Connect an agent"). Agent addressing is in beta: if the workspace doesn't offer it, set this task to `BLOCKED`.
  - **Unit test first** (`tests/unit/test_tracing.py`): `.env.example` addresses the agent's `local` environment.
    - First `monkeypatch.delenv(..., raising=False)` for `LANGSMITH_PROJECT`, `LANGCHAIN_PROJECT`, `LANGSMITH_SESSION`, `LANGCHAIN_SESSION`, `LANGSMITH_AGENT_ID` and `LANGSMITH_AGENT_ENVIRONMENT`, because `config.py` loads the engineer's own `.env` on import.
    - Then read `.env.example` with `dotenv.dotenv_values` and `monkeypatch.setenv` each `LANGSMITH_*` value it holds.
    - Clear LangSmith's cached environment (`langsmith.utils.get_env_var.cache_clear()`) before and after, as S01's test does.
    - `langsmith.address.resolve_destination()` returns `(None, agent_address("city-explorer", "local"))`.
    - It fails before the `.env.example` change, where it returns the project `city-explorer`. Afterwards it fails if `LANGSMITH_PROJECT` is added back, which would silently stop the traces.
  - **`.env.example`:** replace `LANGSMITH_PROJECT=city-explorer` with `LANGSMITH_AGENT_ID=city-explorer` and `LANGSMITH_AGENT_ENVIRONMENT=local`. The comment names the four environments and says not to set `LANGSMITH_PROJECT` too.
  - **Docs:** README's "Tracing, logs and metrics":
    - the setup's `.env` lines (today `LANGSMITH_PROJECT=city-explorer`) become the two agent lines, after a step that creates the agent;
    - an existing `.env` must drop `LANGSMITH_PROJECT`; with a wrong setting nothing is traced, the terminal shows LangSmith's warning, and the guide is still written;
    - another environment for a session: `$env:LANGSMITH_AGENT_ENVIRONMENT="staging"`, then `Remove-Item Env:LANGSMITH_AGENT_ENVIRONMENT`;
    - traces from before this change stay in the `city-explorer` project.
- **Extra checks:** the engineer's `.env` is changed first, by the engineer. All runs are from the cache, so they are free.
  1. Run `uv run city-explorer Amsterdam`: its trace shows under `local`.
  2. Run `$env:LANGSMITH_AGENT_ENVIRONMENT="staging"`, then the same command: its trace shows under `staging`. Then `Remove-Item Env:LANGSMITH_AGENT_ENVIRONMENT`.
  3. Run the cached evals: their traces show under `local`.
  4. Run `$env:LANGSMITH_PROJECT="city-explorer"`, then the same command: the terminal shows LangSmith's warning, the PDF is saved, the exit code is 0, and no new trace shows. Then `Remove-Item Env:LANGSMITH_PROJECT`.
  
  Record in the status what each check showed, with the warning's text.
- **Commit:** `feat: file traces under a LangSmith agent environment`

## Risks
- **Data leaving the machine:** prompts, page text and Claude's answers go to LangSmith, in the US or the EU, as the engineer's account sets. They are public web text and city names, with no API key and no photo data (NFR-006).
- **Free plan:** 5,000 traces a month, kept for 14 days. A guide is 1 trace, and an eval run with tracing on as many as S01 records. Without a card on file, LangSmith stops taking traces at the limit; the guide is unaffected.
- **Trace size:** an uncached guide makes about 1,000 runs in one trace, and Tavily's results carry whole pages.
  - If LangSmith rejects a large run, its warning goes to the log (S03) and the guide is unaffected.
  - The fix would then be a `process_outputs` on `search_pages` that trims the page text.
- **Dollar cost in LangSmith:** it shows only if LangSmith's price table knows `claude-opus-5-5` and `claude-haiku-5-5`. If not, add their prices in LangSmith's settings. Tokens always show.
- **LangSmith unreachable:** its background sender may delay the end of a run while it gives up. S01 measures how long.
- **Split traces:** a thread pool added later without `ContextThreadPoolExecutor` puts its work in separate traces. ADR-0009 says so.
- **Library warnings off the terminal** (S03): once the log file has a handler, warnings that Python printed through its last-resort handler go to the log file only.
- **Cache expiry during this plan:** the cached Google answers were saved on 2026-12-09 and expire after 7 days. A run "from the cache" after 2026-12-16 asks Google again, about $1 per guide. The cached Tavily searches last until 2027-01-07.
- **LangSmith upgrades:** `configure`, `ContextThreadPoolExecutor`, `create_anonymizer` and the `"local"` tracing mode all exist in 0.16.9, which `uv.lock` pins. Dependabot's weekly `uv` update can raise it, and that pull request runs the unit tests, `test_tracing.py` included, so an API change shows as a failing check. On Python 3.15, LangSmith raises a `DeprecationWarning` (`asyncio.iscoroutinefunction`) that pytest lists in its summary; it doesn't fail a test.
- **Agent addressing is in beta** (S05, ADR-0013): LangSmith may not offer it in every workspace, and it may change. A Dependabot update that changes it fails S05's unit test. Going back means restoring `LANGSMITH_PROJECT` in `.env`.
- **A wrong destination traces nothing** (S05): `LANGSMITH_PROJECT` beside the agent variables, only one of the two, or an unknown environment. LangSmith warns in the terminal, and the guide is still written. S05's unit test guards `.env.example`, not the engineer's own `.env`.
- **Old traces** (S05) stay in the `city-explorer` project.
- **The cached tips failure** stays in every task's eval run, because the cache replays the same tips. It is checked by the `0001-city-travel-guide` audit with `NO_CACHE=1`.
