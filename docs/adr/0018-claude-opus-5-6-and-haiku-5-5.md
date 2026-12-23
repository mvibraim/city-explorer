# ADR-0018: Use Python 3.15, LangChain, Claude Opus 5.6 and Claude Haiku 5.5

Status: Accepted · Date: 2026-12-23 · Plan: `docs/plans/0017-city-travel-guide/plan.md`

Supersedes ADR-0002, which chose Claude Opus 5.5. Everything else ADR-0002 decided still holds and is restated here.

## Context
The engineer prefers Python and LangChain and is learning to build agents by reviewing the code, so the code must stay plain and short. A guide reads hundreds of web pages, so page reading dominates cost and time. Only a few calls need stronger judgment or writing, such as finding the city (FR-002), merging names (BR-003), and writing the overview (FR-005).

The engineer asked for Claude Opus 5.6 on 2026-12-23. It costs the same per token as Opus 5.5 ($4 in and $20 out per million) and has the same context window and output limit. Three things differ for this project:
- **LangChain must know the model.** `langchain-anthropic` 1.9.1 and 1.9.2 don't, and fall back to a limit of 4,096 output tokens instead of 128,000. Version 1.9.3 knows it.
- **An answer can fail its schema.** Opus 5.6 can stop with `schema_enforcement_failed`. LangChain 1.9.3 raises an error then.
- **Data retention.** Opus 5.6 needs 30-day retention. The engineer confirmed that this is no problem.

## Decision
Chose Python 3.15, managed by uv, with LangChain (`langchain-anthropic` 1.9.3 or later, `langchain-tavily`) over the raw Anthropic SDK and over LangGraph. LangChain is the engineer's preferred stack, and ADR-0001's pipeline runs straight through, so plain functions are simpler than a graph.

Chose two models over one:
- **Claude Haiku 5.5 (`claude-haiku-5-5`), effort `low`:** reads web pages. It is fast and inexpensive for a simple, high-volume task.
- **Claude Opus 5.6 (`claude-opus-5-6`), effort `medium`:** finds the city, translates searches, merges names, writes the overview, reviews the tips, and judges evals.

Model names and effort levels live only in `city_explorer/config.py`. Claude calls follow three rules:
- **Structured output:** use `with_structured_output(<Pydantic model>, method="json_schema")`, because Opus 5.6 rejects forced tool choice, as Opus 5.5 did.
- **No sampling settings:** send no `temperature`.
- **Parallel reading:** pages are read with `.batch(..., config={"max_concurrency": 8})`.

Rejected:
- **Stay on Opus 5.5:** it still works, but the engineer wants the newer model at the same price.
- **Set `max_tokens` by hand and keep LangChain 1.9.1:** it hides the missing support, and 1.9.1 doesn't stop on `schema_enforcement_failed`.
- **Retry an answer that fails its schema:** it should be rare, and a failed section already leaves the rest of the guide whole.

## Consequences
The model is part of each cached Opus answer's key (ADR-0006), so a city's first run after the change asks Opus everything again, about 30 calls. Page reads and translations stay cached. New name groupings can change dish names and rankings, which the evals check (NFR-003). A unit test checks both models' output limit, so a later model that LangChain doesn't know fails the test instead of cutting answers off. Changing a model now means checking LangChain's support first, then the one-line edit. Revisit if evals show that Opus 5.6 groups or ranks worse, if answers often fail their schema, if LangChain blocks a needed Claude feature, or if the pipeline needs to resume after a crash (then use LangGraph).
