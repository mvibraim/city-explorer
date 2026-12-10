# ADR-0006: Cache the services' answers on disk

Status: Accepted · Date: 2026-12-08 · Plan: `docs/plans/0001-city-travel-guide/plan.md`

## Context
One Amsterdam guide makes about 40 Tavily searches, up to about 600 Haiku page reads, about 40 Opus calls, and one or more Google Places calls per place. It takes about 20 minutes and a few dollars. Every task's eval run builds a full guide, even when the change touches only one step, such as ranking or photos. On 2026-12-08 the Anthropic credit balance ran out during S09's eval run. Within one run, the same place is also looked up on Google again when it shows under several dishes or sections. The spec doesn't yet set a maximum run time or cost (Q-001, Q-002).

## Decision
Chose a small hand-written disk cache (`city_explorer/cache.py`) over LangChain's LLM cache, because it can expire answers, covers Tavily and Google as well as Claude, and is short enough to read in one review. Each answer is a JSON file under `.cache/`, named by a hash of its key, with the date it was saved:
- **Tavily searches** (pages and images): keyed by the query, kept 30 days.
- **Translations:** keyed by the query and language, kept with no expiry, so the local-language searches use the same query each run and hit the cache.
- **Claude calls:** keyed by a hash of the whole prompt plus the model and effort, kept with no expiry. A change to the prompt, the page or any earlier step gives a new key. A failed call is never saved.
- **Google Places:** keyed by the search text or photo name, kept 7 days, because Google's "permanently closed" status drives BR-008.

`NO_CACHE=1` turns the cache off. Unit tests always run with it off.

Rejected:
- **LangChain's `set_llm_cache`:** it covers only model calls, and its SQLite cache doesn't expire answers.
- **Caching only within one run:** it removes repeats inside a run, but not the cost of rerunning evals.

## Consequences
Rerunning a guide replays every step the change didn't touch, so an eval run in a task costs only the changed step. Saved answers also make experiments free, such as ranking with fewer pages per search. Answers can go out of date within their expiry: a place that closed in the last 7 days could still appear. Cached runs replay the same data, so they can't show run-to-run noise. The audit's 3-of-3 run (NFR-003) uses `NO_CACHE=1`. Revisit if `.cache/` grows too large, or if a guide for a real traveler needs answers fresher than the expiry.

## Amendment (2026-12-09)
Claude's structured output sends the answer's Pydantic schema with each call, field descriptions included, so the schema is part of what Claude is asked. The Claude keys held only the prompt, the model and the effort. A change to a schema alone therefore replayed the old answers: a task's eval run with the cache on checked the old behavior, and a new field with a default took that default in every cached answer. From S24, each Claude key also holds the answer's schema (`model_json_schema()`). Translations keep their key, the query and language, so the local-language searches keep their wording.

Rejected: a version number per kind, raised by hand after a schema change, because it fails when someone forgets to raise it, which is the problem this fixes.

The first run after S24 asks Claude every question again once, and so does a Pydantic upgrade that writes schemas differently. Both cost about one guide's Claude calls and never replay a stale answer.
