# ADR-0012: Check every pull request with GitHub Actions, without keys or paid services

Status: Superseded by ADR-0017 · Date: 2026-12-09 · Plan: `docs/plans/0006-city-travel-guide-ci/plan.md`

## Context
The repository has no CI. Ruff, the unit tests, the integration test and the build run only on the engineer's machine, and only when someone remembers. Nothing stops a pull request that fails them from merging into `main` (NFR-009, NFR-011).

The project has two kinds of checks:
- **Free and keyless:** the unit and integration tests replace Claude, Tavily and Google with stubs (`tests/conftest.py`). Measured on 2026-12-09, all 288 pass in about 9 s with the three API keys blank. Ruff, `uv lock --check`, `uv build` and `uv audit` need no key either.
- **Paid:** the evals call the real services with the keys in `.env`. An uncached run costs about $6–10 and takes about 35 minutes, and the cache that makes them cheap lives in the engineer's `.cache/`.

The repository is public, so GitHub Actions minutes, CodeQL and secret scanning are free (NFR-013).

## Decision
Chose one GitHub Actions workflow, `.github/workflows/checks.yml`, that runs on every pull request to `main` and every push to `main`, with one job per check (NFR-009):
- `Lint`: `uv run ruff check --output-format=github .`
- `Format`: `uv run ruff format --check .`
- `Unit tests`: `uv run pytest tests/unit`
- `Integration tests`: `uv run playwright install --with-deps chromium`, then `uv run pytest tests/integration`
- `Build`: `uv lock --check`, then `uv build`
- `Dependencies`: `uv audit`

The jobs use no secret and call no paid service (NFR-010). Each job installs uv pinned to `>=0.13,<0.14`, matching `uv_build`, and runs `uv sync --frozen`. Only `Build` checks that `uv.lock` matches `pyproject.toml`. The workflow reads the repository only (`contents: read`).

CodeQL runs through GitHub's default setup, and a ruleset on `main` requires every check above plus CodeQL before a pull request merges (NFR-011, NFR-013). Dependabot updates the Python dependencies and the actions weekly (NFR-012).

Rejected:
- **Evals in CI:** they need the three keys as repository secrets, and without the local cache every run would be uncached, about $6–10. They stay a local step of each task and of the audit (NFR-003).
- **One `CI` job running every command:** it would stop at the first failure and hide which check failed. Separate jobs show each result on the pull request and run in parallel.
- **CodeQL as a workflow file:** GitHub's default setup needs no file and keeps its queries current. A workflow file is only needed for custom queries.
- **Windows runners:** the engineer runs the tests on Windows before each pull request. Ubuntu runs the same tests in about half the time.

## Consequences
- Every test under `tests/` must keep passing with no keys and no network. A test that calls a real service fails in CI, because the runner has no keys.
- A new check is a new job in `checks.yml`, and it must be added to the ruleset's required checks.
- The ruleset requires checks by job name. Renaming a job without updating the ruleset blocks every pull request.
- The evals are not checked by CI. A prompt change can merge with failing evals if the task's eval run is skipped.
- `Dependencies` can fail on a pull request that didn't cause it, when a new advisory is published. Merging Dependabot's security update fixes it.
- Doc-only pull requests, such as plan amendments, wait for the checks too, about 3–5 minutes.

Revisit if the evals get a cheap keyless mode, the repository becomes private (rulesets and CodeQL then need a paid plan), or `uv audit` changes in a uv release.
