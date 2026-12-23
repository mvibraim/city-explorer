# ADR-0002: Use Python 3.15, LangChain and two Claude models

Status: Superseded by ADR-0018 · Date: 2026-12-07 · Plan: `docs/plans/0001-city-travel-guide/plan.md`

## Context
The engineer prefers Python and LangChain and is learning to build agents by reviewing the code, so the code must stay plain and short. A guide reads about 550 web pages (FR-024–FR-026, two languages, eight sections plus restaurants per food), so page reading dominates cost and time. Only a few calls need stronger judgment or writing: finding the city (FR-002), merging names (BR-003, BR-010), and writing the overview (FR-005, NFR-001) and tips (FR-018). As of 2026-12-07, every planned dependency publishes Windows wheels for Python 3.15.

## Decision
Chose Python 3.15, managed by uv, with LangChain (`langchain-anthropic`, `langchain-tavily`) over the raw Anthropic SDK and over LangGraph. LangChain is the engineer's preferred stack. ADR-0001's pipeline runs straight through, so plain functions are simpler than a LangGraph graph. `langgraph` is still installed, as a dependency of `langchain`.

Chose two models over one:
- **Claude Haiku 5.5 (`claude-haiku-5-5`), effort `low`:** reads web pages. It is fast and inexpensive for a simple, high-volume task.
- **Claude Opus 5.5 (`claude-opus-5-5`), effort `medium`:** finds the city, merges names, writes the overview and tips, and judges evals.

The estimate is about $2 of Claude usage per guide, against about $20–25 when Opus reads the pages too. Both models keep adaptive thinking on. Model names and effort levels live only in `city_explorer/config.py`.

Claude calls follow three rules:
- **Structured output:** use `with_structured_output(<Pydantic model>, method="json_schema")`, because Opus 5.5 rejects forced tool choice.
- **No sampling settings:** send no `temperature`.
- **Parallel reading:** pages are read with `.batch(..., config={"max_concurrency": 8})`.

## Consequences
The code is plain Python functions that call LangChain chat models, which are easy to stub in tests. Changing a model or an effort level is a one-line edit, checked by the evals. If a fixed-page eval fails at `low`, the task that finds it raises Haiku's effort to `medium`. The design relies on `langchain-anthropic` supporting the Claude 5.5 request rules: S02's live eval is the first check. Revisit if LangChain blocks a needed Claude feature, if the pipeline needs to resume after a crash or pause for review (then use LangGraph), or if evals show Haiku misreads pages at any effort level.
