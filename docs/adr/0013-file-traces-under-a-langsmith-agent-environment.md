# ADR-0013: File traces under a LangSmith agent environment

Status: Accepted · Date: 2026-12-09 · Plan: `docs/plans/0002-city-travel-guide-observability/plan.md`

## Context
ADR-0009 sends each run to LangSmith as one trace. `.env` names the project, `LANGSMITH_PROJECT=city-explorer`, so every trace lands there, wherever it ran: on the engineer's machine, in an eval run, or later in staging or production.

LangSmith can instead file traces under an agent, with one environment each: `local`, `development`, `staging` or `production`. `langsmith` 0.16.9 already reads `LANGSMITH_AGENT_ID` and `LANGSMITH_AGENT_ENVIRONMENT` (`langsmith/address.py`), and LangChain's tracer sends its runs to the same place. So no Python code has to change.

Several facts shape the choice:
- Agent addressing is in beta, and the agent must be created in LangSmith first.
- LangSmith takes exactly one destination. With `LANGSMITH_PROJECT` and the agent variables both set, with only one of the two agent variables, or with an unknown environment, it traces nothing. The code keeps running.
- LangSmith then warns in the terminal, when `config.py` builds its client.
- `load_dotenv()` never overwrites a variable already set, so `$env:LANGSMITH_AGENT_ENVIRONMENT="staging"` beats the `.env` value for that session.

Requirements: NFR-014, AC-043 (in the plan).

## Decision
Chose one agent, `city-explorer`, named in `.env` with `LANGSMITH_AGENT_ID=city-explorer` and `LANGSMITH_AGENT_ENVIRONMENT=local`, in place of `LANGSMITH_PROJECT`. Another environment is set for a session with `$env:LANGSMITH_AGENT_ENVIRONMENT`.

Over:
- **A project per environment,** such as `city-explorer-local` and `city-explorer-staging`: it works and isn't in beta, but splits one app's traces across unrelated projects, with nothing in LangSmith tying them together.
- **One `.env` file per environment,** such as `.env.staging` loaded with `uv run --env-file`: there is no staging or production deployment yet, and each file is one more place a key could be committed from. `$env:` is how the project already switches tracing off for a session (S01).
- **Setting the address in code** with `langsmith.tracing_context(address=...)`: it would need code, while the environment variables need none.

## Consequences
Traces from the engineer's machine and from a later deployment sit under one agent, told apart by environment. A unit test checks that `.env.example` addresses the agent, so a `LANGSMITH_PROJECT` added back to it fails a check instead of silently stopping the traces.

The costs:
- Agent addressing is in beta, and its API or the variables' names may change. Going back means restoring `LANGSMITH_PROJECT` in `.env`.
- `.env` must never also set `LANGSMITH_PROJECT`. If it does, nothing is traced, and only a warning says so.
- Traces from before this change stay in the `city-explorer` project.

Revisit if LangSmith drops or changes agent addressing, if the workspace doesn't offer it, or if the agent gets a real deployment that needs its own settings file.
