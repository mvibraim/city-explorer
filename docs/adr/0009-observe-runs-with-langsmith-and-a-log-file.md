# ADR-0009: Observe runs with LangSmith traces and a local log file

Status: Accepted · Date: 2026-12-09 · Plan: `docs/plans/0002-city-travel-guide-observability/plan.md`

## Context
The engineer wants to see what happens when the agent runs, with logs and metrics, to debug problems. Today the only record is the terminal's progress lines.
- A failed step prints one line with the error's message and loses its traceback (`cli.py:51`).
- Nothing is kept after the terminal closes.
- The Claude cost per guide was never measured (README, "Evals"; Q-002).
- The cause of the tips eval failure accepted in S24 of `0001-city-travel-guide` was never found, because the reviewer's answer couldn't be seen.

Several facts shape the choice:
- `langsmith` 0.16.9 is already installed through LangChain (ADR-0002), and LangChain sends each Claude call and Tavily search to LangSmith when tracing is on.
- Several things would escape that alone:
  - the sections run in a `ThreadPoolExecutor` (S15), whose threads don't carry LangSmith's context;
  - answers from the disk cache (ADR-0006) never reach LangChain;
  - Google Places and photo downloads use `httpx` directly.
- Photos travel as base64 data URIs, about 52 MB per guide.
- The Google key is sent in the photo download URL (`places.py:176`), which `httpx` writes to its INFO log.
- The evals read the progress lines from stdout with `contextlib.redirect_stdout` (AC-017).

Requirements: NFR-004 to NFR-008, AC-027 to AC-031 (in the plan).

## Decision
Chose LangSmith traces with the pipeline's own steps, a local log file, and an end-of-run summary over:
- **LangSmith by settings only:** each Claude call and Tavily search would be a trace of its own, about 700 per uncached guide. That would use up the free plan's 5,000 a month in about 7 guides, with no steps, no cached answers and no tracebacks.
- **Langfuse or Pydantic Logfire:** one OpenTelemetry tool for traces, logs and metrics, but not LangSmith, which the engineer asked for, and more setup.
- **Sending the terminal lines through `logging`:** a handler created at start keeps writing to the original stdout, so the evals' `redirect_stdout` would no longer see the progress lines.
- **Recording eval scores as LangSmith experiments:** left for a later plan.

The rules:
- **One trace per run:**
  - `@traceable` marks the pipeline's functions as steps (ADR-0001), and a section's step is named after its heading with `langsmith.trace`.
  - `cli.main` is the top of the trace for the CLI, and `cli.build_guide` for evals.
  - Every thread pool is `langsmith.utils.ContextThreadPoolExecutor`, so parallel work stays inside the run's trace.
- **Cached answers:** `cache.load` adds 1 to the current step's `cached` metadata on a hit (ADR-0006), and counts lookups per service for the summary.
- **No photo data and no keys:** `config.py` sets LangSmith's global client with an anonymizer that replaces `data:image/...` with `<image>` in every run, LangChain's included. No traced input carries a key.
- **Turned on in `.env`:** `LANGSMITH_TRACING=true` turns tracing on. Tests turn it off with `langsmith.configure(enabled=False)`, whatever `.env` says. Evals trace when it is on, tagged `eval`, `run<n>` and `eval_case`.
- **Logs:**
  - `print` stays for the terminal. `log.say()` prints a line and also logs it, with the traceback when given an error.
  - `cli.main` writes each run's log to `logs/`, at INFO, with time and thread.
  - `httpx` and `httpcore` stay at WARNING, because of the key in the Google photo URL.
- **Metrics:**
  - LangSmith shows Claude's tokens, cost and time, and each run's time and errors.
  - The run's summary adds the run time and, for Claude, Tavily and Google, the answers asked and taken from the cache. It is shown in the terminal and kept on the trace.

## Consequences
A run from the cache can be followed step by step for free, so an eval failure such as the tips reviewer's can be read in LangSmith. Failures keep their tracebacks in a file. Claude's cost per guide becomes visible without the Anthropic Console.

The costs:
- Prompts, page text and Claude's answers now leave the machine for LangSmith.
- A new thread pool must use `ContextThreadPoolExecutor`, or its work lands in separate traces.
- A new value that must stay private must be kept out of traced inputs, or matched by the anonymizer.
- A new cached kind must be added to the summary's map of services.
- Library warnings that Python printed to the terminal through its last-resort handler go to the log file only.

Revisit if LangSmith's free plan or trace size limits get in the way, if the engineer wants traces kept on the machine, or if eval scores should be tracked over time as LangSmith experiments.
