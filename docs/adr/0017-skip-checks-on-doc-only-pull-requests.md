# ADR-0017: Check every pull request that changes code, and skip pull requests that change only docs

Status: Accepted · Date: 2026-12-21 · Plan: `docs/plans/0012-city-travel-guide/plan.md`

Supersedes ADR-0012, which ran the checks on every pull request. Everything else ADR-0012 decided still holds and is restated here.

## Context
ADR-0012 runs six checks with GitHub Actions on every pull request to `main` and every push to `main`: Lint, Format, Unit tests, Integration tests, Build and Dependencies. The `main` ruleset requires them by job name, plus CodeQL (NFR-009 to NFR-013). The checks use no key and call no paid service.

Many pull requests change only docs: spec and plan amendments, ADRs and the README. They wait 3–5 minutes for checks that can't fail on a doc, and ADR-0012 listed that as a cost. The engineer asked on 2026-12-21 that a pull request that changes only docs skip them (NFR-024).

GitHub offers two ways to skip:
- **`paths-ignore` on the workflow:** the workflow never starts, so the required checks never report, and a doc-only pull request waits for them forever.
- **An `if:` on each job:** the job reports "Skipped", which a required check accepts.

## Decision
Chose one workflow, `.github/workflows/checks.yml`, as in ADR-0012, with a first job that decides whether the checks run:
- `Changes` checks out the last two commits and lists the changed files with `git diff --name-only HEAD^1 HEAD`. On a pull request, `HEAD` is GitHub's merge commit and `HEAD^1` is `main`. It outputs `code=false` only when every file is a doc: any `*.md` file, a file under `docs/` or `brief/`, or `LICENSE`. On a push to `main` it always outputs `code=true`.
- Each of the six jobs has `needs: changes` and `if: ${{ !cancelled() && needs.changes.outputs.code != 'false' }}`. When `Changes` fails, its output is empty, so the checks run.

The rest of ADR-0012 stands:
- `Lint`: `uv run ruff check --output-format=github .`; `Format`: `uv run ruff format --check .`; `Unit tests`: `uv run pytest tests/unit`; `Integration tests`: the Chromium install with `--with-deps`, then `uv run pytest tests/integration`; `Build`: `uv lock --check`, then `uv build`; `Dependencies`: `uv audit`.
- No secret and no paid service. uv pinned to `>=0.13,<0.14`, `uv sync --frozen`, and only `Build` checks the lock. `contents: read`.
- CodeQL default setup, secret scanning with push protection, Dependabot, and a `main` ruleset that requires the six checks and CodeQL.

Rejected:
- **`paths-ignore`:** it blocks doc-only pull requests, as above.
- **`dorny/paths-filter` or a similar action:** it does the same in more lines of configuration, and adds a third-party action to pin and update. Two shell lines with `git diff` are enough.
- **A list of code paths instead of doc paths:** a new folder of code would skip the checks until someone added it. A list of docs fails safe: a file that matches none of its patterns runs the checks.
- **Skipping on a push to `main` too:** a push runs every check, so `main` stays verified, and Dependencies still sees new advisories after doc-only merges.
- **Evals in CI, a single `CI` job, CodeQL as a workflow file and Windows runners:** rejected for ADR-0012's reasons, which haven't changed.

## Consequences
- A doc-only pull request shows the six checks as "Skipped" and merges in about a minute, once CodeQL passes.
- A new check job needs the same `needs` and `if:` lines, or it runs on doc-only pull requests too. It must also be added to the ruleset's required checks, as before.
- `Changes` is not a required check. A rename of the six jobs still means updating the ruleset.
- A wrong doc pattern would skip the checks on code. The patterns are few, and a push to `main` runs every check after the merge.
- The other consequences of ADR-0012 stand: every test must pass with no keys and no network, the evals aren't checked by CI, and Dependencies can fail on a pull request that didn't cause it.

Revisit if a doc starts to affect the build or the tests, such as a Markdown file read by the code, the evals get a cheap keyless mode, or the repository becomes private.
