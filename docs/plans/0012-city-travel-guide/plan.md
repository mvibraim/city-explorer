# Plan: 0012-city-travel-guide

Approved: 2026-12-21 at commit `d842082f83bbfabfeb3f1fbfe0a8a686a89a06b4`
Sources: `docs/specs/0001-city-travel-guide.md`, and the request of 2026-12-21:
- Run the CI checks only when a change touches the code. A pull request that changes only docs skips them.
- A card's links, such as "Locate on map · @rastro_madrid on Instagram · Explore El Rastro Flea Market on Instagram", read as one link, not three. Propose a more readable design.

The engineer's answers of 2026-12-21, each as recommended unless said:
- Each link is its own chip with an icon, labelled "Map", "@handle" and "Explore on Instagram", on one line (design C of the mockup). The card's title already names the item.
- The "@handle" chip shows Instagram's official camera glyph, in the guide's link red. "Map" keeps a pin and "Explore on Instagram" a magnifier.
- Restaurants under a dish use the same chips at 7.5pt, Instagram first.
- A doc is any `*.md` file, a file under `docs/` or `brief/`, or `LICENSE`. Any other file runs the checks.
- A push to `main` always runs every check. Only pull requests skip.
- A new ADR-0017 supersedes ADR-0012 and restates it with the skip.
- The PROPOSED requirements below are approved.

Postman: `none — the agent is a terminal app with no HTTP API (approved 2026-12-07)`

## Goal
**Goal:**
- A pull request to `main` that changes only docs skips Lint, Format, Unit tests, Integration tests, Build and Dependencies, and can still merge (NFR-024).
- Each of a card's links shows as its own chip with an icon, so three links never read as one (FR-009, FR-012, FR-033).

**Out of scope:**
- CodeQL. GitHub's default setup runs it on every pull request, and it has no file in the repository to filter.
- Skipping the checks on a push to `main`.
- New links, or changes to which links an item gets or where they point.
- Q-001 to Q-003 stay open.

NFR-024 and AC-064 serve the engineer, not the traveler, so they stay in this plan, as plan 0006's CI requirements did. The amended FR-009, FR-012, FR-033 and AC-063 go into the spec through `/codehelm:specify` before S02, as CLAUDE.md asks. Every requirement here is covered by a task.

## Test commands
- Unit: `uv run pytest tests/unit`
- Integration: `uv run pytest tests/integration`. Runs the CLI end to end with Claude, Tavily and Google stubbed, and prints a real PDF with Chromium.
- Build / lint: `uv run ruff check .`, `uv run ruff format --check .`, `uv lock --check` and `uv build`
- Evals: `$env:EVAL_RUNS=1; uv run pytest evals` with the cache on, each case passing 1 of 1 runs. Neither task changes a prompt, a schema or a service call, so the run replays the cache: about 1.5 minutes, free, and no new file in `.cache/`. A new file means a key changed: set the task to `BLOCKED` and list the new files' kinds. Any failure sets the task to `BLOCKED`.

## Requirements
| ID | Requirement, or Given / When / Then | Basis |
|---|---|---|
| NFR-024 | A pull request to `main` whose changed files are all docs skips Lint, Format, Unit tests, Integration tests, Build and Dependencies. A doc is any `*.md` file, a file under `docs/` or `brief/`, or `LICENSE`. The skipped checks report "Skipped", which the `main` ruleset accepts, so the pull request can merge. Any other changed file, a push to `main`, or a failure to list the changed files runs all six. | EXPLICIT (request, 2026-12-21); doc list and push rule ASSUMPTION (engineer, 2026-12-21) |
| AC-064 | NFR-024: **Given** a pull request that changes only a `plan.md` **when** it opens **then** the six checks show "Skipped", CodeQL runs, and GitHub allows the merge. **Given** a pull request that also changes a `.py` file **then** all six run. **Given** a push to `main` that changes only docs **then** all six run. | ASSUMPTION (engineer, 2026-12-21) |
| FR-009 (amended) | A place's links show as separate chips, each with an icon: "Map", with a pin, for its Maps entry, and "@handle", such as "@picalagartosmad", with Instagram's camera glyph, for its profile. A link that isn't found is left out. | ASSUMPTION (engineer, 2026-12-21) |
| FR-012 (amended) | A restaurant under a dish shows its links after its name as the same chips at a smaller size, Instagram first: "Winkel 43", then "@winkel43", then "Map". There is no dash and no " · ", and no Explore link. A link that isn't found is left out. | ASSUMPTION (engineer, 2026-12-21) |
| FR-033 (amended) | The last chip of every item shown with a title, a description and photos (FR-008), except gifts, reads "Explore on Instagram", with a magnifier. It still searches Instagram for the English name and the city (BR-016). A card's chips never break inside a chip, and take at most two lines. | ASSUMPTION (engineer, 2026-12-21) |
| AC-063 (amended) | FR-009, FR-012, FR-033, BR-016: **Given** a place with both links in the Amsterdam guide **when** the PDF is printed **then** its card shows three separate chips, "Map", "@<handle>" and "Explore on Instagram", and the Explore chip searches "<name> Amsterdam". A dish's card has only the Explore chip, a gift's card has none, and a restaurant reads "Name", then the "@<handle>" and "Map" chips. No card shows "Locate on map", "on Instagram" after a handle, or " · " between links. **Given** a guide to Portland, Maine **then** each Explore chip searches "<name> Portland, Maine". | ASSUMPTION (engineer, 2026-12-21) |

## Decisions
- New: [ADR-0017: Check every pull request that changes code, and skip pull requests that change only docs](../../adr/0017-skip-checks-on-doc-only-pull-requests.md). It supersedes ADR-0012 (S01).
- Relied on:
  - [ADR-0004: Print the PDF from HTML with headless Chromium](../../adr/0004-pdf-from-html-with-chromium.md): the chips and icons are HTML, CSS and inline SVG in the template, so no font or image file is added.
  - [ADR-0006: Cache the services' answers on disk](../../adr/0006-cache-service-answers-on-disk.md): no cache key changes, so the evals replay the cache.
- Engineering choices, named in task scopes:
  - The changed files come from `git diff --name-only HEAD^1 HEAD` with `fetch-depth: 2`, with no third-party action. On a pull request, `HEAD` is GitHub's merge commit and `HEAD^1` the base (S01).
  - The skip is per job, through `needs` and `if:`, not `paths-ignore`, which would leave the required checks waiting (S01).
  - Each icon is one inline SVG in the template, filled with `currentColor`, so it takes the link red (S02).

## Tasks
### S01: Skip the checks when a pull request changes only docs
- **Status:** `DONE`
- **Measured:** `actionlint` (1.x via `uvx --from actionlint-py`) clean. The filter step, run as a script, gave `code=false` for `f0bcdbf` (docs-only merge), `code=true` for `d842082` (code merge) and `code=true` for a push. Extra checks 3 and 4 need GitHub and are still to do: the `Changes` job's time on this pull request, then the throwaway doc-only pull request after merge.
- **Covers:** NFR-024, AC-064; ADR-0017
- **Depends on:** none (`main` at `d842082` plus this plan)
- **Branch:** `ci/0012-city-travel-guide-s01-skip-checks-for-docs`
- **Scope:** every pull request waits 3–5 minutes for six checks, even one that changes only a plan.
  - **`.github/workflows/checks.yml`:**
    - A new first job, `changes`, named `Changes`: `actions/checkout` with `fetch-depth: 2`, then a step with `id: diff` that writes `code=true` to `$GITHUB_OUTPUT` when the event is a push, or when any line of `git diff --name-only HEAD^1 HEAD` is not a doc. Otherwise it writes `code=false`. The doc patterns are `*.md`, `docs/*`, `brief/*` and `LICENSE`, matched with a `case` or `grep -v`, with a comment that cites NFR-024. The job's output `code` is the step's.
    - Each of the six jobs gains `needs: changes` and `if: ${{ !cancelled() && needs.changes.outputs.code != 'false' }}`. A comment says why: a job skipped by `if:` reports "Skipped", which the required check accepts, while `paths-ignore` would leave it waiting; and when `Changes` fails, `code` is empty, so the checks run.
    - The six job names don't change, so the ruleset needs no change. `Changes` isn't added to the ruleset.
    - The header comment cites ADR-0017 instead of ADR-0012.
  - **New `docs/adr/0017-skip-checks-on-doc-only-pull-requests.md`:** already written and accepted with this plan. S01 changes it only if the build finds the decision can't hold.
  - **`docs/adr/0012-check-pull-requests-without-keys.md`:** already set to `Superseded by ADR-0017` with this plan.
  - **`docs/development.md` "Checks":** the checks run on a pull request only when it changes a file that isn't a doc, with the doc list; a doc-only pull request shows the six as "Skipped" and can merge; a push to `main` runs them all; CodeQL runs on every pull request. "Repository settings" says `Changes` is not a required check. ADR-0012 references become ADR-0017.
  - **`README.md`:** only if it says the checks run on every pull request.
- **Extra checks:**
  1. `actionlint` on the workflow.
  2. The filter run locally, as a shell script copied from the step, on a past doc-only merge (such as the merge of a `docs/plan-…` branch) and a past code merge (`d842082`): `code=false` and `code=true`.
  3. This task's pull request changes the workflow, so all six checks run and pass. Record the `Changes` job's time.
  4. After it merges, a throwaway pull request that changes only a `.md` file shows the six as "Skipped", CodeQL running, and the merge box open. A second commit on it that adds a comment to a `.py` file runs all six. Close it unmerged and delete its branch.
  
  Record the results on the Measured line.
- **Commit:** `ci: skip the checks when a pull request changes only docs`

### S02: Show each card link as its own chip
- **Status:** `DONE`
- **Measured:** unit and integration tests 457 passed, ruff, `uv lock --check` and `uv build` clean, evals 50 passed (1 run, 1 min 26 s) with no new file. The Madrid guide over the cache asked no service (Claude 0, Tavily 0, Google 0). Measured in Chromium: 68 cards and 30 restaurant lists, all on one line, none with a chip broken. The cache gained two files that no service call explains: one `cities` file for the typed "Madrid" and one `instagram` file, with no prompt or lookup code changed.
- **Covers:** FR-009, FR-012, FR-033, BR-016, AC-063 (as amended)
- **Depends on:** the spec amendment from `/codehelm:specify` merged, with the amended FR-009, FR-012, FR-033 and AC-063. Not on S01.
- **Branch:** `feat/0012-city-travel-guide-s02-link-chips`
- **Scope:** a card's three links share one red, have no underline and are joined by a small "·", so on paper they read as one phrase.
  - **`city_explorer/templates/guide.html`:**
    - `card_links`: up to three `<a class="chip">`, each an icon and a label: a pin and "Map", Instagram's camera glyph and "@handle", a magnifier and "Explore on Instagram". No " · ". The Explore URL doesn't change.
    - `restaurant_links`: after the name, the "@handle" chip, then the "Map" chip, with no dash and no " · ".
    - Three icon macros, each one inline `<svg>` of about 10 by 10 pt with `fill` or `stroke` set to `currentColor`. The camera is Instagram's official glyph, from Meta's brand resources, which Simple Icons' `instagram` path reproduces. A comment says each icon is inline SVG so that Chromium on CI prints it with no emoji font (ADR-0004).
    - CSS: `.links` becomes a wrapping flex row with a 3pt gap. `.chip` is `inline-flex`, `white-space: nowrap`, with a thin light-red border, a white background, rounded ends and a small padding, at 8.5pt. Restaurant chips are 7.5pt. A comment says why: separate chips read as separate links, and a chip never breaks across lines (FR-033).
  - **`city_explorer/pdf.py`:** the `handle` filter stays. Nothing else changes unless the template needs it.
  - **Tests:**
    - `tests/unit/test_pdf.py`: the exact-HTML asserts take the chips, the new labels and no " · ". New `test_a_card_shows_each_link_as_its_own_chip` (AC-063): a place with both links gives three `class="chip"` links, in order, and no " · ".
    - `tests/integration/test_cli_pdf.py`: the PDF text has "Map", "@rijksmuseum" and "Explore on Instagram", and neither "Locate on map" nor "on Instagram" after the handle.
  - **Docs:** `README.md` "Links on each card", `docs/how-it-works.md` (the links list) and the README images, made with `scripts/readme_images.py` from an Amsterdam guide built over the full cache.
- **Extra checks:**
  1. Build the Madrid guide over the full cache: no Claude, Tavily or Google call and no new `.cache` file. Render the El Rastro card's page and a Food page with a restaurant list to PNG with `uv run --with pypdfium2`, and show them to the engineer.
  2. Read back every card's chips from that PDF: none breaks inside a chip, and none takes more than two lines. Record how many take one line and how many two.
  
  Record the results on the Measured line.
- **Commit:** `feat: show each card link as its own chip`

## Risks
- **A check added later** without `needs: changes` and the `if:` line runs on doc-only pull requests. That costs time but never lets code through unchecked.
- **A wrong doc pattern** skips the checks for a file that is code. The patterns are few, and anything that matches none of them runs the checks.
- **`README.md` is packaged by `uv build`** (`pyproject.toml`), but a README-only pull request skips Build. Only a deleted README could break Build, and a push to `main` would catch it.
- **The Instagram glyph is Meta's trademark,** and its brand rules ask for it unchanged and not recolored. The engineer chose the official glyph in the link red anyway (2026-12-21).
- **"Map" and "Explore on Instagram" don't name the item.** The card's title does, but a reader who copies only the link text loses the name.
- **`CLAUDE.md`** says nothing about CI. CodeHelm doesn't edit it, so the engineer may add that doc-only pull requests skip the checks.
