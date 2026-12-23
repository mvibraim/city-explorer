# Plan: 0019-city-travel-guide

Approved: 2026-12-23 at commit `838a02e200815a073c0433e35beb4e0543fa57f4`
Sources: `docs/specs/0001-city-travel-guide.md`, and the request of 2026-12-23:
- "Add a little description for each section excluding the first page. The goal is to explain each section, so the traveller will know what that section shows. Explains in a concise way."

The engineer's answers of 2026-12-23:
- The descriptions are fixed text, the same for every city (1A).
- An empty section shows its description too (2A).
- The ten texts in S01 are right (3).
- The requirements below are approved (4).

Postman: `none — the agent is a terminal app with no HTTP API (approved 2026-12-07)`

## Goal
**Goal:** each of the ten sections opens with a short description, under its heading, that says what it shows (FR-035).

**Out of scope:**
- The first page: the overview and the index don't change.
- How items are found, ranked and described.
- Descriptions written for each city by Claude.
- Q-001 to Q-003 stay open.

The requirements below go into the spec through `/codehelm:specify` before S01, as CLAUDE.md asks. A task covers every requirement here.

## Measured before planning (2026-12-23)
- **Page breaks:** 8 made-up guides were printed with a test copy of the template, with no call to any service. Without `break-after: avoid` on the description, 6 of the 8 left at least one heading and its description alone at the bottom of a page. With it, none did.
- **Length:** all of them stayed at 13 pages, with and without descriptions. Real guides were not tested.

## Test commands
Run the unit, integration and build / lint commands at the same time. They don't depend on each other.
- Unit: `uv run pytest tests/unit`
- Integration: `uv run pytest tests/integration`
- Build / lint: `uv run ruff check .`, `uv run ruff format --check .`, `uv lock --check` and `uv build`
- Evals: `uv run pytest evals`. They call the real services with the keys in `.env` and spend credits.
  - **During a task:** `$env:EVAL_RUNS=1; uv run pytest evals` with the cache on, each case passing 1 of 1 runs. Build the Amsterdam guide first, so the evals replay it. Say what it will cost before starting.
  - **At audit:** `$env:NO_CACHE=1; Remove-Item Env:EVAL_RUNS -ErrorAction Ignore; uv run pytest evals`, each case passing 3 of 3 runs (NFR-003). Expect over 25 minutes and about 400 Tavily searches.
  - **When a run fails:** report the failure and its likely cause, and stop. Don't replay it from the cache until the engineer decides.

## Requirements
| ID | Requirement, or Given / When / Then | Basis |
|---|---|---|
| FR-035 | Under its heading, every section shows a description of one or two short sentences that says what the section holds. It is the same for every city, and an empty section shows it too. The first page has none. | EXPLICIT (request, 2026-12-23): each section is explained concisely, and the first page is not; the rest ASSUMPTION (engineer, 2026-12-23) |
| AC-072 | FR-035: **Given** any guide **when** the PDF is created **then** each section's description comes between its heading and its first item, or its "Nothing found for this section." note, on the same page as both, and page 1 shows no description. | ASSUMPTION (engineer, 2026-12-23) |

## Decisions
- New: none. The text is cheap to change later.
- Relied on:
  - [ADR-0004: Render the PDF from an HTML template with headless Chromium](../../adr/0004-pdf-from-html-with-chromium.md): the description is one more line in the template.
- Engineering choices, named in task scopes:
  - The text is a field of `Section`, because sections are data (S01).
  - The images get their own task, because they are made from the finished guide (S02).

## Tasks
S01, then S02.

### S01: Describe each section under its heading
- **Status:** `DONE`
- **Measured:** 2026-12-23: 494 unit and 10 integration tests passed, and lint, format, lock and build were clean. Amsterdam, built from the cache with no call to Claude, Tavily or Google, had 17 pages before and 17 after. Each section's first page showed its description with its first items, and page 1 showed none. Evals with `EVAL_RUNS=1` and the cache on: 65 passed in 1 minute 40 seconds, with no new cache entry.
- **Covers:** FR-035, AC-072
- **Depends on:** the spec amendment merged
- **Branch:** `feat/0019-city-travel-guide-s01-section-descriptions`
- **Scope:** a heading such as "Sunset spots (8)" doesn't say what its section shows.
  - **`city_explorer/sections.py`:** `Section` gets a field `intro`, empty by default, because a dish's restaurants section never shows one. A comment says it is for the traveler, while `guidance` is for the page reader. The ten texts, word for word:
    - **Touristic attractions:** "Famous landmarks, local activities and things few other cities offer. Places shown in other sections aren't repeated here."
    - **Food:** "The traditional dishes, snacks, sweets and drinks the city is known for, with up to three places to try each one."
    - **Places to eat:** "Restaurants, cafés, bakeries and breakfast places worth knowing, whatever the food."
    - **Museums:** "The city's most famous museums."
    - **Gifts to buy:** "Local products to carry home: food and drinks that travel well, crafts, and souvenirs unique to the city or country."
    - **Sunset spots:** "Viewpoints, high-up bars and waterfront spots to watch the sunset and have a drink with friends."
    - **Bars, parties, concerts and festivals:** "Bars, concert venues, parties and festivals for a fun night out. The festivals happen every year, so check this year's dates."
    - **Neighborhoods:** "The city's most important areas to explore."
    - **Soccer stadiums:** "Soccer stadiums in the city where you can watch a game or take a tour."
    - **Practical tips:** "Advice specific to this city, such as what to book ahead, how to get around and which local rules to know."
  - **`city_explorer/templates/guide.html`:** a paragraph with the class `intro` right after each `<h2>`, in gray (`#555`) at the body's size. Both sit in a `section-head` block that carries the red bar, so the bar spans them (engineer, 2026-12-23). The block has `break-after: avoid` and `break-inside: avoid`, with a comment that says why: the heading and description would otherwise be left alone at the bottom of a page.
  - **`tests/unit/test_sections.py`:** every section has an intro, and a dish's restaurants section has none.
  - **`tests/unit/test_pdf.py`:** each intro comes after its heading and before the first item, the tips list or the empty note, and none comes before the first section. Jinja2 escapes the apostrophes, so compare with the escaped text.
  - **`tests/integration/test_cli_pdf.py`:** the printed PDF shows all ten intros, and page 1 shows none. Lines may wrap, so join the spaces first.
  - **Docs:** `README.md`, the list of what a guide holds.
- **Extra checks:** build Amsterdam with the cache on. No prompt changes, so expect no call to Claude or Tavily, and none to Google while its answers are under 7 days old. Look at the first page of every section: the description reads well and shares the page with the first items. Put the page count, before and after, on a Measured line.
- **Commit:** `feat: describe each section under its heading`

### S02: Remake the README images
- **Status:** `DONE`
- **Measured:** 2026-12-23: 494 unit and 10 integration tests passed, and lint, format, lock and build were clean. Evals with `EVAL_RUNS=1` and the cache on: 65 passed in 1 minute 20 seconds, with no new cache entry. Amsterdam, built with nothing asked of Claude, Tavily or Google, had 17 pages. All 11 images were opened. The largest page image is 238 KB, and the social preview is 361 KB.
- **Covers:** NFR-019, NFR-023
- **Depends on:** S01
- **Branch:** `docs/0019-city-travel-guide-s02-readme-images`
- **Scope:** the README's example pages come from a guide with no descriptions.
  - Build Amsterdam with the cache on, then run `scripts/readme_images.py` as `docs/development.md` says.
  - **`README.md`:** the date under the images changes if the guide's date does.
- **Extra checks:** open every image, the social preview included. Each page image is under 300 KB (NFR-019). The engineer uploads `social-preview.png` on GitHub again.
- **Commit:** `docs: remake the README images with section descriptions`

## Risks
- **Google's answers expire after 7 days.** Building Amsterdam after about 30 December 2026 asks Google again, which costs a little and may change some photos.
- **A fixed text can drift from the rules.** When a section's `guidance` or limit changes, its `intro` may need the same edit. Both are in `sections.py`.
