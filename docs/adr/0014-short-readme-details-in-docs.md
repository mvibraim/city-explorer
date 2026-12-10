# ADR-0014: Keep the README short, with the details in docs/

Status: Accepted · Date: 2026-12-10 · Plan: `docs/plans/0007-city-travel-guide-readme/plan.md`

## Context
The README has grown to 538 lines. Its first 90 lines say what the agent does and how to set it up and run it. The rest is detail: the overview, Maps links and photos, the ranking, the cache, tracing, logs, the run summary, tests, evals with their measured costs, checks and repository settings. A visitor on GitHub sees a wall of text, with no picture of the guide and no logo (NFR-016, NFR-017).

The details still matter. Each plan task updates them with what it measured, and `CLAUDE.md` sends readers to the README for behavior, cache rules and eval costs.

## Decision
Chose a short README with links, and moved the details word for word into two files under `docs/` (NFR-016, NFR-018):
- `README.md`, at most 150 lines:
  - the logo and a one-line pitch;
  - pages of the Amsterdam guide;
  - what the guide holds;
  - setup and API keys, because `.env.example` points to the README for the Google key;
  - run;
  - "How it works" in about 5 bullets;
  - "Built with CodeHelm" (NFR-015);
  - a list of the docs.
- `docs/how-it-works.md`: the overview, Maps links and photos, how a section is ranked, and the cache. This is what the traveler sees and why.
- `docs/development.md`: traces, logs and the run summary, tests, evals and their measured costs, checks and repository settings. This is what the engineer runs and checks.

From now on, a change in behavior updates `docs/how-it-works.md`, and a change in cost or in the checks updates `docs/development.md`. The README changes only when setup, running or the summary of the guide changes.

Rejected:
- **Fold the details into `<details>` blocks in the README:** `CLAUDE.md` would stay correct, but the file would stay 500+ lines, and GitHub's search and anchors work poorly inside folded blocks.
- **Delete the details:** the eval costs and repository settings are recorded nowhere else.
- **One `docs/details.md`:** it would mix the traveler's view with the engineer's, and it would still be about 450 lines.

## Consequences
- `CLAUDE.md` lines 16 and 42 name the README for behavior, cache rules and eval costs. The engineer updates them to name `docs/how-it-works.md` and `docs/development.md`.
- Past plans and ADR-0009 name README sections such as "Evals". They are history and are not edited. Those sections now live in `docs/development.md` under the same headings.
- Plan tasks list `docs/how-it-works.md` or `docs/development.md` under Docs where they used to list the README.
- The README's images show the guide of 2026-12-09 and go stale as the guide changes. `scripts/readme_images.py` renders them again (S02).

Revisit if `docs/` grows into a published site, or if either file passes about 600 lines.
