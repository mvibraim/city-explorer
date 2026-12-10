# ADR-0004: Render the PDF from an HTML template with headless Chromium

Status: Accepted · Date: 2026-12-07 · Plan: `docs/plans/0001-city-travel-guide/plan.md`

## Context
The guide is one English PDF (FR-003), with an opening that must catch the reader's attention (FR-005, NFR-001), eight sections (FR-006), photos (FR-008), links (FR-009) and local names in any script (BR-010). The project runs on Windows, and its code should be easy to review.

## Decision
Chose a Jinja2 HTML and CSS template (`city_explorer/templates/guide.html`), printed to PDF by headless Chromium through Playwright, over fpdf2 and over WeasyPrint:
- **Over fpdf2:** fpdf2 draws the layout with coordinates in Python, looks plainer, and needs a bundled font for non-Latin names.
- **Over WeasyPrint:** WeasyPrint needs GTK libraries on Windows.

Photos are embedded in the HTML as data URIs, so the PDF needs no network access while it prints.

## Consequences
The layout lives in a readable template, styled with CSS, and any script prints correctly. Setup needs a one-time `uv run playwright install chromium` (about 150 MB). The integration tests start Chromium, which adds a few seconds. Revisit if the browser download becomes a problem for where the agent runs.
