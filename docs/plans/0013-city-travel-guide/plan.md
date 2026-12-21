# Plan: 0013-city-travel-guide

Approved: 2026-12-21 at commit `b77b8d3caf080a9e094db7e0365f1a7c28737c25`
Sources: `docs/specs/0001-city-travel-guide.md`, and the request of 2026-12-21: make the PDF smaller without lowering its quality.

The engineer's answers of 2026-12-21:
- The guide is read on phones and computers, never printed.
- Each photo is cropped to its box's shape, and an item's photo is at most 300 px wide. The opening's photos stay at 600 px.

Postman: `none — the agent is a terminal app with no HTTP API (approved 2026-12-07)`

## Goal
**Goal:**
- The Amsterdam guide's PDF is less than half its size: 16.8 MB on 2026-12-21. The pages' layout, text and photo boxes don't change, and each box shows the same part of its photo.

**Out of scope:**
- A lower JPEG quality than 80.
- mozjpeg or any other native encoder.
- Q-001 to Q-003 stay open.

No requirement changes, so there is no spec amendment and no `/codehelm:specify`. This is a perf task, like S26 of plan 0001.

## Measured before planning (2026-12-21, `guides/amsterdam-2026-12-21.pdf`)
- The photos are 16.2 of the 16.8 MB: 214 JPEGs, none repeated.
- Chromium stores each JPEG exactly as `shrink_photo` gives it (same quality-80 tables), so only `pdf.py` can make them smaller.
- Measured in Chromium, an item's photo box is 29.0 × 24.0 mm and an opening photo's box is 59.9 × 62.0 mm. Both use `object-fit: cover`, which draws only the centre of a photo of another shape. Most photos are 600 × 800, so a third of their pixels are never drawn.
- At 600 px, an item's photo has 526 dpi, which no screen shows unless the reader zooms in far.
- Cropping each photo to its box gave 12.24 MB of photos, and also saving item photos at 360 px gave 6.02 MB (with `optimize` and `progressive`). 300 px gives less.

## Test commands
- Unit: `uv run pytest tests/unit`
- Integration: `uv run pytest tests/integration`
- Build / lint: `uv run ruff check .`, `uv run ruff format --check .`, `uv lock --check`, `uv build`
- Evals: `$env:EVAL_RUNS=1; uv run pytest evals` with the cache on. No prompt, schema or service call changes, so it replays the cache: about 1.5 minutes, free, no new file in `.cache/`. A new file or a failure sets the task to `BLOCKED`.

## Decisions
- Relied on: ADR-0004 (PDF from HTML with Chromium), ADR-0006 (the cache keeps the original photos).
- Engineering choices, named in the scope:
  - Crop in Python to the box's shape, centred, as `object-fit: cover` centres by default. The CSS stays, so a box still fills if the two drift apart.
  - The template passes each box's size in pixels to the filter, next to the CSS that sizes the box.

## Tasks
### S01: Crop photos to their box and shrink item photos to 300 px
- **Status:** `READY FOR HUMAN REVIEW`
- **Measured:** unit and integration tests 460 passed, ruff, `uv lock --check` and `uv build` clean, evals 50 passed (1 run, 1 min 33 s) with no new file. The Amsterdam guide over the cache asked no service (Claude 0, Tavily 0, Google 0), and `.cache/` stayed at 7,682 files. Its PDF is 5.2 MB (16.8 MB before), with 14 pages before and after. Pages 1 and 3, rendered at 144 dpi, look the same: a mean difference of 1.3 and 1.8 of 255 per pixel. At about 3× zoom, item photos are a little softer in fine detail, such as lettering. The text is the same except some photo credits on pages 5–7: web photos are downloaded live on every run (`photos.download_image` has no cache), and this run got Wikimedia photos that the morning's run didn't.
- **Covers:** none; the PDF's file size (Risks, "Larger PDF", plan 0001)
- **Depends on:** none (`main` at `b77b8d3` plus this plan)
- **Branch:** `perf/0013-city-travel-guide-s01-crop-photos`
- **Scope:** each photo is embedded whole at 600 px, but its box shows only part of it, and an item's box is half as wide as the opening's.
  - **`city_explorer/pdf.py`:**
    - `shrink_photo(data_uri, width, height)` crops the photo's centre to the shape `width` × `height`, trimming the top and bottom of a tall photo or the sides of a wide one. Then it shrinks it to at most `width` px wide. A smaller photo isn't enlarged.
    - Save as JPEG at quality 80 with `optimize=True, progressive=True`. A comment says these store the same pixels more compactly.
    - `PRINT_WIDTH` goes. An unreadable image still stays as it is.
  - **`city_explorer/templates/guide.html`:**
    - `photo_row` takes the box's size: the opening `600, 621` (59.9 × 62 mm), items `300, 248` (29 × 24 mm).
    - A comment by the CSS sizes and by each call says the two must match, and why 300 px is enough on a screen.
  - **Unit tests (`tests/unit/test_pdf_photos.py`):** a tall photo is cropped top and bottom, and a wide one at the sides, to the box's shape; a large photo is shrunk to the box's width; a small one is cropped but not enlarged; a transparent PNG becomes a JPEG; unreadable data is returned unchanged; the template embeds item photos 300 px wide and opening photos 600 px wide.
  - **Docs:** `docs/how-it-works.md` (photos): each photo is cropped to its box and saved at 600 px for the opening and 300 px for items, for the PDF only.
- **Extra checks:**
  1. Build the Amsterdam guide over the full cache: no service call and no new `.cache` file. Record the PDF's size next to 16.8 MB.
  2. Render page 1 and a card page to PNG, before and after, with `uv run --with pypdfium2`, and show both to the engineer: the layout and each photo's visible part are the same.

  Record the results on the Measured line.
- **Commit:** `perf: crop photos to their box and shrink item photos to 300 px`

## Risks
- **Softer photos when zoomed in.** A 300 px item photo is sharp while the page fills less than about 2,200 screen pixels in width. That covers a phone at normal view and a computer at 100%. Pinching in beyond about 1.6× on a phone, or a 4K monitor with the page at full width, shows it a little soft. The engineer chose this (2026-12-21).
- **The size drifts from the CSS.** If someone changes a box's size and not its `photo_row` arguments, the crop and the box disagree. `object-fit: cover` still fills the box, so the photo shows a little less than before, never a gap.
- **The opening box's shape** depends on the page width and the margins. If the layout changes, its arguments must change too.
- **Off-centre subjects** are already cut off today by `object-fit: cover`. The crop cuts the same part, so nothing new is lost.
