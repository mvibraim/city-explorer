# Plan: 0006-city-travel-guide-ci

Approved: 2026-12-09 at commit `15eaef76cb06af18a4a9314a58839170966135b1`; amended 2026-12-10 at commit `bf01ff11a05d9e2974a1b0b760b7de44c44a05c8` after the first audit (`verification.md`): S04 blocked, S05 and S06 added, statuses split into value and Measured lines.
Renamed: from `city-travel-guide-ci` on 2026-12-10, when CodeHelm 4.9.0 began numbering plans. Its task branches and `Task: city-travel-guide-ci/<task-id>` commits keep the old name.
Sources: the engineer's request of 2026-12-09 ("set up important GitHub checks, like lint, build, format, tests, and others") and their answers of 2026-12-09: all proposed requirements approved, the repository is public, Ubuntu runners only, no evals in CI, no extra checks. `docs/specs/0001-city-travel-guide.md` is unchanged.
Postman: `none — the agent is a terminal app with no HTTP API (approved 2026-12-07)`

## Goal
**Goal:** Every pull request to `main`, and every push to `main`, runs free checks with no keys on GitHub Actions: Lint, Format, Unit tests, Integration tests, Build, Dependencies and CodeQL. A pull request merges only when they all pass. Dependabot keeps the dependencies and actions up to date.

**Out of scope:**
- Evals in CI (ADR-0012). They need keys and cost money, so they stay a local step of each task and of the audit.
- Windows runners. The engineer runs the tests on Windows before each pull request.
- A type checker, and a check on pull request titles (engineer's answer, 2026-12-09).
- Any change to `city_explorer/`, `tests/` or `evals/`, except one stub in a unit test (S02).

This plan's requirements are kept here, not in the spec, because they serve the engineer, not the traveler. They continue the spec's numbering after the observability plan (NFR-004 to NFR-008, AC-027 to AC-031) and the spec's own AC-032 to AC-036, so the next free IDs are NFR-014 and AC-043. Every requirement here is covered by a task.

## Test commands
- Unit: `uv run pytest tests/unit`
- Integration: `uv run pytest tests/integration`. Runs the CLI end to end with Claude, Tavily and Google stubbed, and prints a real PDF with Chromium.
- Build / lint: `uv run ruff check .`, `uv run ruff format --check .`, `uv lock --check` and `uv build`
- Evals: none. This plan changes no prompt and no code under `city_explorer/`, so an eval run would replay the same answers from the cache.

Each task also checks its pull request's own run on GitHub, as its extra checks say.

## Requirements
| ID | Requirement, or Given / When / Then | Basis |
|---|---|---|
| NFR-009 | Every pull request to `main` and every push to `main` runs Lint, Format, Unit tests, Integration tests, Build and Dependencies on GitHub Actions, each as its own named check. | ASSUMPTION (approved 2026-12-09) |
| NFR-010 | The checks use no API key or secret, call no paid service, and a run finishes in under 5 minutes. | ASSUMPTION (approved 2026-12-09) |
| NFR-011 | A pull request merges into `main` only when every check passes. Nobody pushes to `main` directly. | ASSUMPTION (approved 2026-12-09) |
| NFR-012 | Dependabot opens weekly pull requests that update the Python dependencies and the GitHub Actions. | ASSUMPTION (approved 2026-12-09) |
| NFR-013 | CodeQL scans the Python code and the workflows on every pull request, and secret-scanning push protection is on. | ASSUMPTION (approved 2026-12-09; the repository is public) |
| AC-037 | NFR-009, NFR-010: Given a pull request from current `main` and no repository secrets, when it is opened, then Lint, Format, Unit tests, Integration tests, Build and Dependencies all pass, and the run finishes in under 5 minutes. | ASSUMPTION (approved 2026-12-09) |
| AC-038 | NFR-009: Given a pull request with an unformatted file, when the checks run, then Format fails and Lint passes. Given a pull request with an unused import, then Lint fails and shows the error on its line. | ASSUMPTION (approved 2026-12-09) |
| AC-039 | NFR-009: Given a pull request that adds a dependency to `pyproject.toml` without updating `uv.lock`, when the checks run, then Build fails, and Lint, Format and the tests still run. | ASSUMPTION (approved 2026-12-09) |
| AC-040 | NFR-011: Given a pull request with a failing check, then GitHub blocks its merge. Given a `git push` straight to `main`, then GitHub refuses it. | ASSUMPTION (approved 2026-12-09) |
| AC-041 | NFR-012: Given `.github/dependabot.yml` on `main`, then GitHub's Dependabot page lists the `uv` and `github-actions` ecosystems, and an update pull request runs the same checks. | ASSUMPTION (approved 2026-12-09) |
| AC-042 | NFR-013: Given a pull request, then a CodeQL check runs for Python and Actions. Given the repository's Code security settings, then secret scanning and push protection show as on. | ASSUMPTION (approved 2026-12-09) |

## Decisions
- [ADR-0012: Check every pull request with GitHub Actions, without keys or paid services](../../adr/0012-check-pull-requests-without-keys.md) (S01–S04). New with this plan.
- [ADR-0002: Use Python 3.15, LangChain and two Claude models](../../adr/0002-python-langchain-claude.md): CI installs Python 3.15 through uv from `.python-version`, as `uv sync` does locally.
- [ADR-0004: Print the PDF from HTML with headless Chromium](../../adr/0004-pdf-from-html-with-chromium.md): the integration job installs Chromium with Playwright.
- [ADR-0006: Cache the services' answers on disk](../../adr/0006-cache-service-answers-on-disk.md): the cache lives on the engineer's machine, which is one reason the evals stay out of CI.

Choices shared by every job in `.github/workflows/checks.yml`:
- `actions/checkout`, then `astral-sh/setup-uv` with `version: ">=0.13,<0.14"` (matching `uv_build>=0.13,<0.14`) and `enable-cache: true`.
- Each action uses its latest major tag at implementation, such as `@v5`, checked on its releases page. `astral-sh/setup-uv` publishes none after `v7`, so it is pinned to its latest release's commit SHA, with the version in a comment (amended 2026-12-09, approved by the engineer). Dependabot keeps them current (S03).
- The jobs that run code use `uv sync --frozen`, which installs from `uv.lock` without checking it, so only Build fails on a stale lock (AC-039). `uv sync` installs Python 3.15 from `.python-version`.
- `permissions: contents: read` at the top of the workflow.
- `timeout-minutes: 10` on each job.
- `concurrency: { group: checks-${{ github.ref }}, cancel-in-progress: true }`, so a new push to a pull request cancels its older run.
- Job names are the check names: `Lint`, `Format`, `Unit tests`, `Integration tests`, `Build`, `Dependencies`. S04's ruleset requires them by these names.

## Tasks
### S01: Check lint, format and build on every pull request
- **Status:** `DONE`
- **Measured:** local checks passed on 2026-12-09: all test commands, `actionlint` on the workflow, and both extra-check cases rehearsed on scratch copies (AC-038: Lint and Format fail, with the error's file and line; AC-039: `uv lock --check` fails, Lint and Format pass). On GitHub (audit, 2026-12-10): the pull request's run passed Lint, Format and Build in 16 s. Throwaway pull request #67 (`test/unformatted`) failed Format and passed Lint. The throwaway pull request with the unused import and the stale lock never ran on GitHub; the local rehearsal and #67 verify AC-038 and AC-039.
- **Covers:** NFR-009 (Lint, Format, Build), NFR-010, AC-038, AC-039; ADR-0012
- **Depends on:** none (`main` at `15eaef7`)
- **Branch:** `ci/city-travel-guide-ci-s01-lint-format-build`
- **Scope:**
  - **New `.github/workflows/checks.yml`:** `on: pull_request` and `push`, both for `branches: [main]`, with the shared choices in Decisions.
    - `Lint`: `uv sync --frozen`, then `uv run ruff check --output-format=github .`, so each error shows on its line in the pull request.
    - `Format`: `uv sync --frozen`, then `uv run ruff format --check .`
    - `Build`: `uv lock --check`, then `uv build`. A comment says the lock check is here only, so a stale lock fails one check (AC-039).
  - **README:** a new "Checks" subsection at the end of "Tests":
    - each check's name and command;
    - that the checks need no key, because the tests stub every service;
    - that the evals stay local, because they need keys and cost money (ADR-0012).
  - **ADR-0012:** `Status: Accepted` with the date.
- **Extra checks:**
  1. The pull request's own run shows Lint, Format and Build passing. Record each job's time in the status.
  2. On a throwaway branch, with a draft pull request that is closed unmerged and its branch deleted:
     - a commit that adds an unused `import os` to `city_explorer/guide.py` and breaks one line's formatting: Lint and Format fail, and Lint's error shows on the line (AC-038);
     - a commit that only adds `"rich"` to `pyproject.toml`'s dependencies, without `uv lock`: Build fails, Lint and Format pass (AC-039).
     
     Record the results in the status.
- **Commit:** `ci: check lint, format and build on every pull request`

### S02: Run the unit and integration tests on every pull request
- **Status:** `DONE`
- **Measured:** local checks passed on 2026-12-09: all test commands, `actionlint` on the workflow, and all 288 tests on a clean copy with no `.env` and no keys. Before the stub, one of them failed there on Anthropic authentication. On GitHub (audit, 2026-12-10): the pull request's run passed all five checks in 2 min 47 s, with Integration tests at 75 s, so no Playwright cache was added.
- **Covers:** NFR-009 (Unit tests, Integration tests), NFR-010, AC-037 (all but Dependencies, which S03 adds)
- **Depends on:** S01
- **Branch:** `ci/city-travel-guide-ci-s02-tests`
- **Scope:**
  - **`.github/workflows/checks.yml`, two new jobs:**
    - `Unit tests`: `uv sync --frozen`, then `uv run pytest tests/unit`.
    - `Integration tests`: `uv sync --frozen`, `uv run playwright install --with-deps chromium`, then `uv run pytest tests/integration`. A comment says `--with-deps` installs the Linux libraries and fonts Chromium needs to print the PDF (ADR-0004).
  - **No secrets and no `env:` with keys.** `tests/conftest.py` turns the cache off and stubs Google and Tavily images, and each test stubs Claude where it's used. Measured on 2026-12-09, all 288 tests pass with the three keys blank.
  - **README "Checks":** adds the two jobs, and that the integration job downloads Chromium (about 150 MB) on each run.
  - **`tests/unit/test_research.py`:** stub `research.translate_query` in `test_a_namesake_city_reads_only_pages_that_name_its_country`, which otherwise calls Claude (amended 2026-12-09, approved by the engineer).
- **Extra checks:**
  - The pull request's own run shows all five checks passing. Record each job's time and the run's total in the status (NFR-010).
  - If `Integration tests` takes more than 3 minutes, add `actions/cache` for `~/.cache/ms-playwright`, keyed by the Playwright version in `uv.lock`, and record the time with the cache. Otherwise add no cache.
- **Commit:** `ci: run the unit and integration tests on every pull request`

### S03: Audit the dependencies and update them weekly
- **Status:** `DONE`
- **Measured:** local checks passed on 2026-12-09: all test commands, `uv audit` (no known vulnerabilities in 67 packages), `actionlint` on the workflow, and `dependabot.yml` against its schema. On a scratch copy with a stale lock, `uv audit` passed and `uv lock --check` failed, so only Build fails then (AC-039). On GitHub (audit, 2026-12-10): the pull request's run passed all six checks in 36 s. No Dependabot pull request has opened, so AC-041 moves to S06.
- **Covers:** NFR-009 (Dependencies), NFR-012, AC-037, AC-041
- **Depends on:** S01. It also changes `checks.yml` and the README's "Checks", so if S02 is open, rebase on it after it merges.
- **Branch:** `ci/city-travel-guide-ci-s03-dependencies`
- **Scope:**
  - **`.github/workflows/checks.yml`, new job `Dependencies`:** `uv audit --preview-features audit-command`. It reads `uv.lock` and asks the vulnerability database about each package. The flag silences uv's "experimental" warning; the pinned uv series keeps the command's behavior stable. Measured on 2026-12-09: no known vulnerabilities in 67 packages.
  - **New `.github/dependabot.yml`:** version 2, with two entries:
    - `package-ecosystem: "uv"`, `directory: "/"`, `schedule: weekly`, and a `groups` entry that puts every update in one pull request;
    - `package-ecosystem: "github-actions"`, `directory: "/"`, `schedule: weekly`, grouped the same way.
    
    A week brings at most two pull requests, and each runs the same checks with no secrets.
  - **README "Checks":**
    - the Dependencies job and Dependabot;
    - when Dependencies fails on a pull request that didn't change the dependencies, a new advisory was published: merge Dependabot's update first, or run `uv lock --upgrade-package <name>` on its own branch.
- **Extra checks:**
  - The pull request's run shows Dependencies passing. Record the run's total time (AC-037, NFR-010).
  - After it merges, GitHub's Insights > Dependency graph > Dependabot lists `uv` and `github-actions` (AC-041).
  - When Dependabot's first pull request opens, record in the status that all six checks ran on it. If none has opened by the time S04 starts, record that and go on.
- **Commit:** `ci: audit the dependencies and update them weekly`

### S04: Require the checks before merging
- **Status:** `DONE`
- **Measured:** the docs shipped in `df31ff4`, under "Advanced Security", GitHub's current name for the "Code security" page, and now live in `docs/development.md` "Repository settings" (ADR-0014). Local checks passed on 2026-12-09: all test commands. The audit (2026-12-10) found CodeQL running for Python and Actions on pull requests, but the API showed no ruleset and `main` unprotected, and secret scanning could not be read without admin access. So AC-040 failed and AC-042 is not verified. After the engineer added the ruleset (2026-12-10), the extra checks passed: (1) the engineer confirmed on the settings pages that CodeQL default setup, secret scanning, push protection, Dependabot alerts and security updates are on, and that the ruleset's bypass list is empty (AC-042). The public API showed the ruleset `main` active, requiring a pull request with 0 approvals and all seven checks, and blocking force pushes and deletion. (2) Seen on throwaway pull request #92, because this task's own pull request opens after this line is written: all seven checks ran, CodeQL included, and the merge box marked them Required. (3) On #92, with an unformatted file, Format failed, the other six passed, the merge button was greyed out and no bypass was offered. It was closed unmerged and its branch deleted. It was not a draft, because a draft can't be merged anyway (AC-040). (4) A push of an empty commit straight to `main` was refused with `GH013`: changes must be made through a pull request, and 7 of 7 required status checks are expected. The commit was made with `git commit-tree`, so local `main` never moved (AC-040). Integration tests on #92 passed but took 8 min 20 s, over the 5 minutes of NFR-010.
- **Covers:** NFR-011, NFR-013, AC-040, AC-042
- **Depends on:** S02, S03. GitHub offers a check as required only after it has run on the repository.
- **Branch:** `docs/city-travel-guide-ci-s04-required-checks` (shipped). The remaining work runs on `docs/0006-city-travel-guide-ci-s04-required-checks`.
- **Remaining work (amended 2026-12-10):** the engineer turns on the settings below, as `docs/development.md` lists them. Then the four extra checks run, their results go on the Measured line, and the status becomes `READY FOR HUMAN REVIEW`. The diff is `plan.md` only. Commit: `docs: record the required checks on GitHub`.
- **Scope:** The engineer changes these settings on GitHub. The diff is the README, which records them so they can be checked and set again.
  - **Settings > Code security:**
    - Code scanning: CodeQL **default setup**, with Python and GitHub Actions (NFR-013). It adds a `CodeQL` check to pull requests.
    - Secret scanning, with push protection (NFR-013).
    - Dependabot alerts and Dependabot security updates.
  - **Settings > Rules > Rulesets, new branch ruleset `main`:**
    - Enforcement: active. Target: the default branch. No bypass list.
    - Require a pull request before merging, with 0 approvals, because the engineer works alone.
    - Require status checks to pass: `Lint`, `Format`, `Unit tests`, `Integration tests`, `Build`, `Dependencies` and `CodeQL`.
    - Block force pushes. Restrict deletions.
  - **README "Checks":** a "Repository settings" list with the settings above, and a note that renaming a job in `checks.yml` means updating the ruleset, or every pull request waits for a check that never runs (ADR-0012).
- **Extra checks:**
  1. The settings pages show code scanning, secret scanning and push protection on (AC-042).
  2. This task's pull request shows all seven checks, CodeQL included, and the ruleset marks them as required.
  3. On a throwaway draft pull request with an unformatted file, Format fails and the merge button is blocked. Close it unmerged and delete its branch (AC-040).
  4. `git commit --allow-empty -m 'test'` on a local `main`, then `git push origin main`: GitHub refuses it. Then `git reset --hard origin/main` to drop the empty commit (AC-040).
  
  Record the results in the status.
- **Commit:** `docs: require the checks before merging`

### S05: Retry the Chromium install once
- **Status:** `DONE`
- **Measured:** local checks passed on 2026-12-10: all test commands, `actionlint` on the workflow, and the step's retry logic rehearsed in `bash -e` with stand-in commands (a stalled or failed first try runs the second; two failures fail the step). The two extra checks need GitHub, so they have not run yet: they follow once the pull request is open.
- **Covers:** NFR-010, AC-037 (audit finding 2)
- **Depends on:** none (`main` at `bf01ff1`)
- **Branch:** `ci/0006-city-travel-guide-ci-s05-retry-chromium-install`
- **Scope:** On passing runs, `uv run playwright install --with-deps chromium` takes 19–23 s. On `main` it failed once after 2 s with exit code 1 (push run `48543597875`) and once hung until the 10-minute job timeout (push run `48406070910`). Their logs need sign-in, so the cause is unknown; a retry covers both a failed download and a failed `apt`.
  - **`.github/workflows/checks.yml`, job `Integration tests`:** the install step becomes `timeout 120 uv run playwright install --with-deps chromium || timeout 120 uv run playwright install --with-deps chromium`, with `timeout-minutes: 5` on the step as a backstop. A comment says why: the step normally takes about 20 s, and on `main` it once failed in 2 s and once hung for 10 minutes.
  - **`docs/development.md` "Checks":** the Integration tests row shows the retry, and one sentence says a failed or stalled install is tried once more.
- **Extra checks:**
  1. The pull request's run passes all six checks. Record the install step's time.
  2. On a throwaway draft pull request, change the first try to `timeout 1`: its log shows the first try stopped and the second passing. Close it unmerged and delete its branch.
  
  Record the results on the Measured line.
- **Commit:** `ci: retry the Chromium install once`

### S06: Make Dependabot's weekly updates work
- **Status:** `DONE`
- **Measured:** on 2026-12-10 the engineer's Dependabot page listed both ecosystems, `uv.lock` and `.github/workflows/checks.yml`, each with two version update jobs from 2026-12-09 and "No PRs affected". The log of `uv` job 1774173822 (2026-12-09 17:54 UTC) finished without an error on this Python 3.15 project, and shows `Filtered out 1 versions due to cooldown` for pypdf, whose 7.3.1 was then a day old. So nothing was wrong with the config, which is unchanged: Dependabot waits until a release is 3 days old. langsmith 0.16.10 was as new, and both pass 3 days on 2026-12-11. Local checks passed on 2026-12-10: all test commands. The extra check needs the merge, so it has not run yet.
- **Covers:** NFR-012, AC-041 (audit findings 4 and 7)
- **Depends on:** none (`main` at `bf01ff1`)
- **Branch:** `ci/0006-city-travel-guide-ci-s06-dependabot-updates`
- **Scope:** No Dependabot pull request has opened since `.github/dependabot.yml` reached `main` on 2026-12-09, yet langsmith 0.16.10 and pypdf 7.3.1 are newer than `uv.lock`. No `github-actions` update is due: `actions/checkout@v7` and setup-uv `v10.4.2` are the latest.
  - **First, the engineer** opens Insights > Dependency graph > Dependabot and reads the last check and its log for `uv` and `github-actions`. Record what it shows on the Measured line.
  - **`.github/dependabot.yml`:** fix the cause if it is in the config.
  - If Dependabot itself can't update a project on Python 3.15, set the status to `BLOCKED — <reason>`, and `docs/development.md` gives the manual fallback: `uv tree --outdated`, then `uv lock --upgrade` on its own branch.
  - **`docs/development.md` "Checks":** one sentence says Dependabot's security updates open one pull request per package, because the groups cover version updates only.
- **Extra checks:** After it merges, the Dependabot page shows a successful check for both ecosystems, and a `uv` update pull request opens and runs all seven checks. If neither happens, record why on the Measured line.
- **Commit:** `ci: make Dependabot's weekly updates work`

## Risks
- **Python 3.15 on the runner:** uv downloads it from python-build-standalone. If a 3.15 build is missing for Linux, S01's first run fails at setup, before any check runs.
- **A new advisory fails unrelated pull requests:** Dependencies can turn red on a pull request that changed no dependency. The README says how to fix it (S03).
- **`uv audit` is experimental:** a uv 0.14 release may change or rename it. Dependabot's uv update shows this as a failing Dependencies check. The fallback is `uv export --frozen --format requirements-txt | uvx pip-audit -r /dev/stdin`.
- **Required checks by name:** renaming a job without updating the ruleset blocks every pull request until the ruleset is fixed (ADR-0012).
- **Every pull request waits:** doc-only pull requests, such as plan amendments and this plan's S04, wait 3–5 minutes for the checks too.
- **The evals aren't in CI:** a prompt change can merge with failing evals if a task's eval run is skipped. The plans' eval steps and the audit still check them.
- **The Chromium retry (S05):** if the first try is stopped while `apt` holds its lock, the second try can fail on that lock. The retry also delays a real install failure by up to 2 minutes.
- **Dependabot and Python 3.15 (S06):** if Dependabot can't resolve a Python 3.15 project, updates stay manual until it can.
- **`CLAUDE.md`** doesn't mention CI. CodeHelm doesn't edit it, so the engineer may add a line about the checks under "Commands".
