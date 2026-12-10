# Plan: 0007-city-travel-guide-readme

Approved: 2026-12-10 at commit `db73124a9f2c08a33e0fea7df02a2e20aaacf053`
Renamed: from `city-travel-guide-readme` on 2026-12-10, when CodeHelm 4.9.0 began numbering plans. Its task branches and `Task: city-travel-guide-readme/<task-id>` commits keep the old name.
Sources: the engineer's request of 2026-12-09 ("mention that was created using codehelm plugin, with a link to the repo; simplify it and shows images from amsterdam guide, as example, to be easy to understand and eye catch; suggest logos and social logos, add a logo in the readme") and their answers of 2026-12-10:
- Details move to `docs/` (1A).
- The Amsterdam pages show with their photos and credits, food pages included (2A).
- Logo concept A, the guide pin (3A).
- Social preview concept 1, fanned pages, not in CodeHelm's style (4).
- All proposed requirements approved (5).

`docs/specs/0001-city-travel-guide.md` is unchanged.
Postman: `none — the agent is a terminal app with no HTTP API (approved 2026-12-07)`

## Goal
**Goal:** A short, eye-catching README. It shows the guide-pin logo, pages of the Amsterdam guide and a "Built with CodeHelm" note. The details move word for word into `docs/how-it-works.md` and `docs/development.md` (ADR-0014). GitHub shows a social preview of fanned guide pages.

**Out of scope:**
- Any change to `city_explorer/`, `tests/`, `evals/`, the PDF template or the prompts.
- A square avatar for X or LinkedIn. Only GitHub's social preview is made.
- Blurring or replacing the photos in the page images. They show as printed, with their credits (engineer's answer 2A, 2026-12-10).
- Editing `CLAUDE.md`. The engineer updates its lines 16 and 42 (ADR-0014).
- Editing past plans and ADRs that name README sections.

This plan's requirements are kept here, not in the spec, because they serve readers of the repository, not the traveler. They continue the numbering after NFR-014 and AC-043. Every requirement here is covered by a task.

## Test commands
- Unit: `uv run pytest tests/unit`
- Integration: `uv run pytest tests/integration`. Runs the CLI end to end with Claude, Tavily and Google stubbed, and prints a real PDF with Chromium.
- Build / lint: `uv run ruff check .` and `uv run ruff format --check .`. Ruff also checks `scripts/readme_images.py`.
- Evals: none. No prompt or code under `city_explorer/` changes, so an eval run would replay the same answers from the cache.

## Requirements
| ID | Requirement, or Given / When / Then | Basis |
|---|---|---|
| NFR-015 | The README says the project was built with the CodeHelm plugin, links https://github.com/mvibraim/codehelm, and points to the spec, plans and ADRs under `docs/`. | EXPLICIT (request of 2026-12-09) |
| NFR-016 | The README is short and shows pages of the Amsterdam guide before setup. | EXPLICIT (request of 2026-12-09) |
| NFR-017 | The project has a logo, shown at the top of the README, and a GitHub social preview image. | EXPLICIT (request of 2026-12-09) |
| NFR-018 | No fact is lost: every section moved out of the README keeps its text in `docs/`, the README links to it, and every relative link and anchor still resolves. | ASSUMPTION (approved 2026-12-10) |
| NFR-019 | The images are committed under `docs/images/`, each page image is under 300 KB, and nothing is hosted elsewhere. | ASSUMPTION (approved 2026-12-10) |
| AC-044 | NFR-015, NFR-016: Given the README on GitHub, then its first screen shows the logo, a one-line pitch and the Amsterdam pages, a "Built with CodeHelm" line links the CodeHelm repository, and the file has at most 150 lines. | ASSUMPTION (approved 2026-12-10) |
| AC-045 | NFR-017: Given `docs/images/logo.svg`, then it renders at 128 px at the top of the README and is still clear at 32 px. Given `docs/images/social-preview.png`, then it is 1280 × 640 and under 1 MB. | ASSUMPTION (approved 2026-12-10) |
| AC-046 | NFR-018, NFR-019: Given the README of `db73124` and the new README and `docs/` files, then every heading of the old README exists in one of them, a link check finds no broken relative link or anchor, and every page image under `docs/images/` is under 300 KB. | ASSUMPTION (approved 2026-12-10) |

## Decisions
- [ADR-0014: Keep the README short, with the details in docs/](../../adr/0014-short-readme-details-in-docs.md) (S01–S03). New with this plan.
- [ADR-0004: Print the PDF from HTML with headless Chromium](../../adr/0004-pdf-from-html-with-chromium.md): S03 screenshots the social preview's HTML with the Playwright Chromium the project already installs.
- [ADR-0012: Check every pull request with GitHub Actions, without keys or paid services](../../adr/0012-check-pull-requests-without-keys.md): these docs-only pull requests run the same checks. `scripts/readme_images.py` is linted, but nothing runs it in CI.
- Engineering choices, named in task scopes:
  - The page images come from a script run with `uv run --with pypdfium2`, so `pyproject.toml` gets no new dependency (S02).
  - The script has no unit test, because it is a one-off docs tool. It is checked by running it, in the extra checks.

## Tasks
### S01: Shorten the README and move the details into docs/
- **Status:** `DONE`
- **Covers:** NFR-015, NFR-016 (the text), NFR-018, AC-044 (without the images and the logo), AC-046 (headings and links)
- **Depends on:** none (`main` at `db73124`)
- **Branch:** `docs/city-travel-guide-readme-s01-short-readme`
- **Scope:**
  - **`docs/how-it-works.md` (new):** the README's "The overview", "Maps links and photos", "How a section is ranked" and "The cache", moved word for word. Only the heading levels change, and links are fixed to work from `docs/`. A one-line intro links back to the README.
  - **`docs/development.md` (new):** the README's "Tracing, logs and metrics" (Traces, Logs, Run summary), "Tests", "Evals", "Checks" and "Repository settings", moved word for word under the same headings, so links such as `#tracing-logs-and-metrics` keep their anchors.
  - **`README.md`, at most 150 lines:**
    - The title and a one-line pitch, such as "Type a city. Get a ranked PDF travel guide."
    - "What you get": the opening and the eight sections, with counts, rank numbers, photos and links, in about 6 bullets.
    - "Setup" and "API keys", kept as they are, because `.env.example` points to the README for the Google key.
    - "Run": the three examples, what happens with several matches or none, and where the PDF, the log and the run summary go, with links to `docs/development.md`.
    - "How it works": about 5 bullets with links into `docs/how-it-works.md`:
      - searches in English and the local language;
      - Haiku reads the pages;
      - names are grouped and rankings combined;
      - traps, closed places and repeats are left out;
      - photos and links come from Google Maps and the web.
    - "Built with CodeHelm": the project was built with the [CodeHelm](https://github.com/mvibraim/codehelm) plugin for Claude Code, in its spec → plan → tasks → audit flow, one reviewed pull request per task. It links `docs/specs/0001-city-travel-guide.md`, `docs/plans/` and `docs/adr/`.
    - "Docs": a short list linking `docs/how-it-works.md`, `docs/development.md`, the spec, the plans and the ADRs.
  - **`docs/adr/0014-short-readme-details-in-docs.md`:** already written with this plan.
- **Extra checks:**
  1. **Headings:** list every heading of `git show db73124:README.md`, and confirm each is in the new README, `docs/how-it-works.md` or `docs/development.md`.
  2. **Word for word:** compare the moved sections with the old README, for example with `git diff --no-index` on the extracted text. Only heading levels and link paths differ.
  3. **Links:** a one-off check, not committed, finds every relative link and `#anchor` in the three files and confirms the file and heading exist.
  4. **Length:** the README has at most 150 lines.
  5. **Hand-off:** give the engineer replacement text for `CLAUDE.md` lines 16 and 42, naming `docs/how-it-works.md` and `docs/development.md`.
- **Commit:** `docs: shorten the README and move the details to docs`

### S02: Show pages of the Amsterdam guide in the README
- **Status:** `DONE`
- **Covers:** NFR-016, NFR-019, AC-044 (the images), AC-046 (image sizes)
- **Depends on:** S01
- **Branch:** `docs/city-travel-guide-readme-s02-amsterdam-pages`
- **Scope:**
  - **`scripts/readme_images.py` (new, about 25 lines):**
    - It takes the PDF path and renders pages 1, 2, 5, 7, 8, 9, 11 and 12 with pypdfium2.
    - It writes them as `docs/images/amsterdam-page-1.jpg` and so on, 900 px wide, JPEG quality 85, using Pillow, which is already a dependency.
    - It runs as `uv run --with pypdfium2 python scripts/readme_images.py guides/amsterdam-2026-12-09.pdf`.
    - The page numbers are a constant at the top, with a comment saying why those pages: the opening, the first page of attractions, food, museums, sunset spots, bars and neighborhoods, and the page with the soccer stadiums (engineer's change, 2026-12-10).
  - **`README.md`:**
    - In an "Example guide" section between "What you get" and "Setup", one row of thumbnails of the eight pages, in that order. Each is an `<img>` 96 px wide, so the eight fit in one row, linked to its full-size file. They are an example that catches the eye, not something to read in place (engineer's change, 2026-12-10).
    - Under the row, one line: "Example: pages of the Amsterdam guide of 9 December 2026. Click one to enlarge it. Photos belong to the people and sites credited under them." It is small and centered.
    - The README stays at most 150 lines.
  - **`docs/development.md`:** a "Refresh the README images" section with the command, and a note that `guides/` is ignored by Git, so the PDF has to be made first with `uv run city-explorer Amsterdam`.
- **Extra checks:**
  1. Run the script on `guides/amsterdam-2026-12-09.pdf`. Each image is under 300 KB. If one isn't, lower the quality to 80 and record that.
  2. Open each image: the credit lines under the photos and the rank numbers can be read at full size.
  3. View the README rendered, in VS Code's preview or on the pushed branch on GitHub. The eight images show in one row, and each opens its full-size file.
- **Commit:** `docs: show pages of the Amsterdam guide in the README`

### S03: Add the logo and the social preview
- **Status:** `DONE`
- **Covers:** NFR-017, AC-045
- **Depends on:** S02, because the social preview uses its page images
- **Branch:** `docs/city-travel-guide-readme-s03-logo`
- **Scope:**
  - **`docs/images/logo.svg` (new), concept A, the guide pin:**
    - a red pin (`#c0392b`, the PDF's accent) holding a white page with three red lines and one slate line (`#1f2933`);
    - `viewBox="0 0 96 96"`, no text and no external fonts, so it renders the same everywhere.
  - **`README.md`:** the logo centered at the top, 128 px wide, with alt text "City Explorer logo", above a centered title.
  - **`docs/images/social-preview.html` (new), concept 1, fanned pages:**
    - 1280 × 640 on a paper background (`#f7f5f2`);
    - the pin and "City Explorer" on the left, with the pitch under it;
    - on the right, the images of pages 1, 5 and 7 from S02, fanned at about −7°, 1° and 9° with soft shadows;
    - the pin inlined from `logo.svg`'s shapes.
  - **`scripts/readme_images.py`:** a second function screenshots `social-preview.html` at 1280 × 640 with Playwright's Chromium to `docs/images/social-preview.png`. It runs after the page images, in the same command.
  - **`docs/development.md`:** under "Repository settings", one line saying to upload `docs/images/social-preview.png` under Settings > General > Social preview. Under "Refresh the README images", a note that the command also remakes the social preview.
- **Extra checks:**
  1. Render `logo.svg` at 128 px and 32 px. The page inside the pin is still visible at 32 px.
  2. `social-preview.png` is 1280 × 640 and under 1 MB, which is GitHub's limit.
  3. Look at the PNG at half size. The name and pitch can be read, and the pages don't cover the text.
  4. **After the merge (engineer):** upload the PNG in the repository settings, and check that a pasted repository link, in Slack or a link-preview tool, shows it.
- **Commit:** `docs: add a logo and a social preview image`

## Risks
- **Third-party photos in a public repository:** the page images and the social preview show Google Maps contributors' and websites' photos with their credits, beyond A-019's personal use. The engineer accepted this (2A). If an owner asks, delete the image and rerun the script with other pages.
- **Stale images:** they show the guide of 2026-12-09. A later change to the template or the ranking makes them out of date until the script runs again.
- **Links into the old README:** `CLAUDE.md`, ADR-0009 and past plans name README sections. The headings keep their names in `docs/development.md`, and the engineer updates `CLAUDE.md`.
- **Merge conflicts:** any branch that edits the README conflicts with S01. None is open on 2026-12-10.
- **Fonts in the social preview:** the HTML uses "Segoe UI", which exists on Windows. The PNG is made on the engineer's machine and committed, so the font is fixed in the image.
