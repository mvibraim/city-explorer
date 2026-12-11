# Plan: 0009-city-travel-guide

Approved: 2026-12-10 at commit `52347ebedc65c2b9a32fa11bb00ada6e23297a90`; amended 2026-12-11 at commit `cc1d83cd34a1a05f0cafcd6558454f39b16de206` (S06)
Sources: `docs/specs/0001-city-travel-guide.md`, as amended on 2026-12-10 (A-045 to A-049) and 2026-12-11 (A-050), and the engineer's answers of 2026-12-10:
- The title is smaller for every city, and an integration test checks that page 1 holds the opening and the index (1A).
- README images are named by what they show, found by their section's heading, and shown at 88 px (2A).
- S04 writes the new search and page counts into the docs; the audit's uncached run measures the times (3A).
- S05's guide is built with the cache on (4A).

And the engineer's answers of 2026-12-11, for S06:
- The Michelin case asserts that the description keeps "Michelin", and that the judge finds no page mention (1A).
- The Amsterdam judge is tried on the current prompt first, before paying for the re-reads (2A).

Postman: `none — the agent is a terminal app with no HTTP API (approved 2026-12-07)`

## Goal
**Goal:** The guide follows the spec's amendment of 2026-12-10:
- A place is left out as closed by web pages only when two websites say so (BR-008).
- No item description carries a web address, an email address or a phone number (BR-019).
- The title is the city's label, such as "Amsterdam, Netherlands" (FR-005).
- A new section, Gifts to buy, follows museums (FR-031).
- An item's description speaks about the item, never about the page it came from (BR-020).
- The README shows the current guide (NFR-023).

**Out of scope:**
- The LGBT flag still drops an item after one page (BR-006).
- The city overview isn't checked for contact details (A-046) or for mentions of its pages (A-050).
- A description that still mentions its page doesn't give way to the next page's (A-050).
- Q-001 to Q-003 stay open.

Every requirement here is in the spec, so this plan adds none of its own. Every requirement the amendment touches is covered by a task.

## Test commands
- Unit: `uv run pytest tests/unit`
- Integration: `uv run pytest tests/integration`. Runs the CLI end to end with Claude, Tavily and Google stubbed, and prints a real PDF with Chromium.
- Build / lint: `uv run ruff check .` and `uv run ruff format --check .`
- Evals: `uv run pytest evals`. They call the real services with the keys in `.env` and spend credits.
  - **In each task:** `$env:EVAL_RUNS=1; uv run pytest evals` with the cache on, each case passing 1 of 1 runs.
    - S01, S02, S03 and S05 change no prompt, so this replays from the cache. The exception is Google answers older than 7 days, which are asked again, about $1 per guide.
    - S04 adds the gifts section's calls, under $1 (see its extra checks).
    - S06 changes the page reader's prompt, so every saved page read misses the cache: about 430 Haiku reads for Amsterdam, plus the Opus steps that depend on them, roughly $2–4. Tavily searches, translations, the city and the overview still come from the cache (see its extra checks).
    - Any failure sets the task to `BLOCKED`.
  - **The Amsterdam check, in S01 to S03:** count the files in `.cache/` before and after the eval run. Only refreshed Google answers may be new. Any other new file means a prompt or a key changed, which these tasks must not do: set the task to `BLOCKED` and list the new files' kinds.
  - **At audit:** `$env:NO_CACHE=1; Remove-Item Env:EVAL_RUNS -ErrorAction Ignore; uv run pytest evals`, each case passing 3 of 3 runs (NFR-003). It takes about 33 minutes and 147 Tavily searches, and costs roughly $7–11. It is needed because S04 and S06 change prompts. Its times go into `verification.md` (3A).
  - **When an uncached run fails:** report the failure and its likely cause, and stop. Don't go on to a cached replay until the engineer decides.

## Decisions
- No new ADR. The tasks rely on these:
- [ADR-0001: Build the guide with a fixed research pipeline](../../adr/0001-fixed-research-pipeline.md): gifts are one more section, with the same steps.
- [ADR-0002: Use Python 3.15, LangChain and two Claude models](../../adr/0002-python-langchain-claude.md): the new prompts are the gifts guidance, the page reader's rule on descriptions (S06) and the evals' judges. Each judge calls Opus with `with_structured_output(..., method="json_schema")` and no `temperature`.
- [ADR-0005: Research each section with a fixed list of searches](../../adr/0005-fixed-searches-per-section.md) and [ADR-0010: Research each section with a fixed list of searches, including what makes the city distinct](../../adr/0010-searches-for-what-makes-a-city-distinct.md): gifts have two fixed English queries, each also run in the local language.
- [ADR-0006: Cache the services' answers on disk](../../adr/0006-cache-service-answers-on-disk.md): S01 to S03 change no key; S04 adds new keys only, plus one new repeat check for attractions. S06 changes the reader's prompt, which is part of every page read's key, so each saved page is read again once (A-050).
- [ADR-0008: Look for each item's photos on both Google Maps and the web](../../adr/0008-photos-from-google-and-the-web.md): a gift isn't a place, so its photos come from the web first, then from Google's exact name match.
- Engineering choices, named in task scopes:
  - The closed count is per website, with `rank.website()` (S01).
  - `rank.has_contact()` checks descriptions in code, not in a prompt, so a page can't talk its way past it (S02).
  - `Guide.title` holds the label, and `Guide.city` keeps the name, so the file name doesn't change (S03).
  - A `Section.has_places` flag, read in `research.py` (S04).
  - The README image script finds each section's first page by its heading (S05, 2A).
  - The rule on page mentions is one line in the reader's prompt, not a check in code, because which words mention a page is a judgment (S06, A-050).
  - One Opus judge call reviews every shown description of the Amsterdam guide (S06).

## Tasks
### S01: Drop a place as closed only when two websites say so
- **Status:** `DONE`
- **Measured:** 2026-12-10. Unit 347 passed, integration 8 passed. Evals with `EVAL_RUNS=1` and the cache on: 42 of 42 passed, no new files in `.cache/`. The Amsterdam guide built on `main` and on the branch, both fully from the cache, has the same text, apart from two photo source captions (web images are downloaded again on every build). No item came back.
- **Covers:** BR-008, BR-011, BR-003, AC-050
- **Depends on:** none (`main` at `52347eb`)
- **Branch:** `fix/0009-city-travel-guide-s01-closed-needs-two-websites`
- **Scope:** one page's closed flag drops an item today (`rank.py:130`), so one wrong or hostile page can remove the Rijksmuseum (A-045).
  - **`city_explorer/rank.py`, `rank_items`:**
    - New `closed: dict[str, set[str]]`: for each item key, the websites (`website(source.url)`) whose page marks it permanently closed. It is filled over `one_per_website(sources)`, under the grouped name, so notes under different names count together (BR-003), and two pages of one website count once (BR-011).
    - An item is dropped when `len(closed[key]) >= CLOSED_WEBSITES`, a new constant of 2 with a comment citing BR-008 and A-045.
    - `dropped` keeps only LGBT venues, which one page still drops (BR-006).
    - The module docstring and `rank_items`' docstring say so.
  - `city_explorer/places.py` doesn't change: Google's "permanently closed" status still drops a place on its own.
  - **Unit tests** (`tests/unit/test_rank.py`):
    - `test_an_item_any_source_says_is_permanently_closed_is_dropped` becomes `test_one_website_saying_closed_does_not_drop_an_item` (AC-050).
    - New `test_two_websites_saying_closed_drop_an_item` (AC-050), with the Rijksmuseum.
    - New `test_one_website_saying_closed_counts_once`: two English pages of one website, and one website's English and Dutch pages, keep the item (AC-050).
    - New `test_closed_notes_under_different_names_count_together`, with `groups`.
    - `test_dropped_items_leave_room_for_the_next_ones` marks the item closed on two websites.
    - The LGBT tests don't change.
  - **Docs:** `docs/how-it-works.md` lines 127–129: a page's closed note drops an item only when a second website says so too; Google's status drops a place alone.
- **Extra checks:**
  1. **Same guide, free:**
     - With the cache full, build the Amsterdam guide on `main` with `uv run city-explorer Amsterdam`, and copy the PDF aside, because the next build overwrites it.
     - Build it again on the branch.
     - A throwaway script, kept out of the repo, extracts each PDF's text with pypdf and compares them. Lines starting with "Photos:" may differ, because web images are downloaded again on every build.
     - Record in Measured each item that came back and the one website that called it closed.
     - Build on `main` first, so that any expired Google answers are refreshed before the branch build replays them.
- **Commit:** `fix: drop a place as closed only when two websites say so`

### S02: Keep web addresses, emails and phone numbers out of descriptions
- **Status:** `DONE`
- **Measured:** 2026-12-10. Unit 366 passed, integration 8 passed. Check 1, before the change: the Amsterdam build reads 401 saved pages with 3,899 descriptions, and `has_contact` flags 4, all real web addresses in practical tips: `tourbuzz.nl` ("check the tourbuzz.nl app"), `Leukstetickets.nl` ("for example through Leukstetickets.nl"), `9292.nl` ("Check 9292.nl") and `Booking.com` ("Book Hotels Through Booking.com"). Check 2: the guide built on `main` and on the branch has the same text apart from photo source captions, so no description changed. Evals with `EVAL_RUNS=1` and the cache on: 42 of 42 passed, no new files in `.cache/`.
- **Covers:** BR-019, BR-013, NFR-002, FR-008, AC-051, AC-002 (descriptions)
- **Depends on:** S01 (both change `rank.py` and `tests/unit/test_rank.py`)
- **Branch:** `fix/0009-city-travel-guide-s02-clean-descriptions`
- **Scope:** an item's description is the one from the page that ranks it highest (`rank.py:164`), whatever it holds. A hostile page can put a ticket site's address in it, and the guide prints it (A-046).
  - **`city_explorer/rank.py`:**
    - New `has_contact(text: str) -> bool`, true when the text holds any of:
      - `http://`, `https://` or `www.`;
      - a bare domain: letters, digits or hyphens, a dot, and an ending of 2 or more letters, ignoring case, such as `scam-tickets.example` or `Booking.com`;
      - an email address;
      - a phone number: 9 or more digits joined only by spaces, hyphens, dots, slashes or parentheses, with an optional leading +.
      Its docstring gives the examples of BR-019 and cites A-046.
    - `rank_items` keeps each item's recommended mentions with their rank, in the order seen. The description is the first clean one in rank order (a tie goes to the first seen, as `best` does now).
    - With `merge_tours` (BR-013): the highest-ranked clean description that mentions the tour; failing that, the highest-ranked clean one.
    - When no description is clean, the item keeps `description=""`.
    - The item's name and `is_place` don't change.
  - **`city_explorer/research.py`, tips branch:** a tip with no description is dropped before the top 30 go to `weak_tips`, so the next tip takes its place (BR-019: a tip is only its advice).
  - **`city_explorer/templates/guide.html`:** an item's description paragraph is shown only when it has one.
  - **Unit tests:**
    - `tests/unit/test_rank.py`:
      - Parametrized `test_has_contact`. True for `https://x.nl`, `www.rijksmuseum.nl`, `scam-tickets.example`, `Booking.com`, `info@museum.nl`, `+31 20 573 2911`, `020-5732911` and `(020) 573 2911`. False for `1885-1890`, `e.g. canals`, `open 9:00-17:00`, `10/12/2026`, `1.5 km` and `St. Nicholas`.
      - New `test_a_description_with_a_web_address_gives_way_to_the_next_page` (AC-051, "buy tickets at scam-tickets.example").
      - New `test_an_item_with_no_clean_description_shows_with_none` (AC-051).
      - New `test_with_merged_tours_an_unclean_tour_description_gives_way` (AC-051, BR-013).
      - The existing description and tour tests still pass.
    - `tests/unit/test_research.py`: new `test_a_tip_with_no_clean_description_is_left_out` (AC-051): the next tip takes its place.
    - `tests/unit/test_pdf.py`: new `test_an_item_without_a_description_has_no_empty_paragraph`.
  - **Evals** (`evals/test_photos_and_links.py`, no prompt change): `test_amsterdam_limits_and_item_content` allows an empty description, and checks that no description shown, tips included, has a contact (AC-002, BR-019).
  - **Docs:** `docs/how-it-works.md`: the ranking list says which page's description is shown and what it never holds; the tips paragraph says a tip with none is left out.
- **Extra checks:**
  1. **Free, before the change:**
     - A throwaway script, kept out of the repo, reads every saved Amsterdam page read in `.cache/page_reads/` and lists the descriptions `has_contact` flags.
     - Record in Measured the count, and each match with the reason it matched.
     - If a match is plainly wrong, such as a word glued to the next sentence ("Amsterdam.The"), stop and report before going on.
  2. **Same guide, free:** as in S01, build the Amsterdam guide on `main` and on the branch and compare their texts. Each description that changed must come from one that `has_contact` flags. Record the changed items in Measured.
- **Commit:** `fix: keep web addresses, emails and phone numbers out of descriptions`

### S03: Title the guide with the city label
- **Status:** `DONE`
- **Measured:** 2026-12-10. Unit 367 passed, integration 9 passed. The title is 40 pt, and the fit test passes at that size. In the Amsterdam guide built from the cache, "Amsterdam, Netherlands" is on one line and the index is at the bottom of page 1. Evals with `EVAL_RUNS=1` and the cache on: 42 of 42 passed, no new files in `.cache/`.
- **Covers:** FR-005, FR-028 (page 1), AC-001 (title and page 1), AC-052
- **Depends on:** none (`main` at `52347eb`)
- **Branch:** `feat/0009-city-travel-guide-s03-title-with-label`
- **Scope:** the title is `guide.city`, the name alone (`cli.py:77`, `guide.html:107`), so guides to Portland, Maine and Portland, Oregon look the same (A-047). The opening is a fixed 267 mm box with a 56 pt title, so a long label could push the index onto page 2.
  - **`city_explorer/guide.py`:**
    - `Guide` gets `title: str = ""`: the city's label, shown as the title (FR-005). `Guide.city` stays the name, which the file name uses.
    - `empty_guide(city: str, created: date, title: str = "")` sets `title` to `title or city`.
  - **`city_explorer/cli.py`:** `build_guide` calls `empty_guide(city.name, date.today(), city.label())`.
  - **`city_explorer/templates/guide.html`:**
    - `<title>`, `<h1>` and the city photos' alt text use `guide.title`.
    - `h1` goes from 56 pt to 40 pt (1A). If the fit test fails at 40 pt, use the largest size that passes, and record it in Measured.
  - `pdf.pdf_path` doesn't change: the file stays `amsterdam-<date>.pdf`.
  - **Unit tests:**
    - `tests/unit/test_pdf.py`: `test_html_shows_title_and_creation_date` gives the title "Amsterdam, Netherlands". New `test_pdf_path_keeps_the_city_name`: a guide titled "Amsterdam, Netherlands" saves as `amsterdam-2026-12-07.pdf`.
    - `tests/unit/test_cli.py`: the saved guide's title is `city.label()`.
  - **Integration tests** (`tests/integration/test_cli_pdf.py`):
    - `test_cli_writes_the_guide_pdf`: the text starts with "Amsterdam, Netherlands" (AC-001), and the file is still `amsterdam-<date>.pdf`.
    - New `test_a_long_label_and_overview_fit_on_page_1` (AC-052): the city is stubbed as Portland, Maine, United States, with a 150-word overview (the eval's maximum) and 3 photos. Page 1's text holds the title, the overview's last words and every section's index entry, `"<heading> ("` for each of `SECTIONS`.
    - CI runs this on Linux, where Segoe UI is missing and Chromium falls back to another font, so the test must pass there too.
  - **Docs:** README "What you get", first bullet: the title is the city with its country.
- **Extra checks:**
  1. Build the Amsterdam guide from the cache and look at page 1: "Amsterdam, Netherlands" on one line, the index at the bottom of page 1. Record the title's font size in Measured.
- **Commit:** `feat: title the guide with the city label`

### S04: Add the gifts to buy section
- **Status:** `DONE`
- **Measured:** 2026-12-10. Unit and integration 381 passed together. Check 1: passed, with 8 gifts: Stroopwafels, Wooden clogs, Delft Blue pottery, Tulip bulbs, Gouda cheese, Hagelslag chocolate sprinkles, Dutch licorice and Jenever. It took 3 minutes. Check 2: 43 of 43 evals passed. New files in `.cache/`: `search` 4, `translation` 2, `page_reads` 35, `name_groups` 1, `same_as_shown` 1 and `images` 7; no new Google answer. Check 3: the guide built fully from the cache has 14 pages, all nine index entries are on page 1, and gifts are on pages 8 and 9, each with 3 photos and no link.
- **Covers:** FR-006, FR-031, FR-028, FR-029, BR-004, BR-012, BR-014, AC-001 (nine sections), AC-002 (gifts 8), AC-023, AC-053, AC-054
- **Depends on:** S03 (its page-1 test then covers the ninth index entry, and both change `tests/integration/test_cli_pdf.py`)
- **Branch:** `feat/0009-city-travel-guide-s04-gifts-to-buy`
- **Scope:** a new section after museums (A-048).
  - **`city_explorer/sections.py`:**
    - New field `has_places: bool = True  # FR-031: gifts are never places`.
    - New section after museums: `Section("gifts", "Gifts to buy", queries=("best souvenirs to buy in {city}", "local food and products to bring home from {city}"), limit=8, guidance=..., has_places=False)`, with the default `pages=10` and a comment citing FR-031 and A-048.
    - Its guidance: "products a traveler can buy in the city and carry home to give someone: local food and drinks that travel well, crafts, and souvenirs unique to the city or country; not shops or markets, and not generic souvenirs sold everywhere, such as magnets, key rings and T-shirts. Name the product, not the shop that sells it".
    - The module docstring says "nine sections".
  - **`city_explorer/research.py`, `research_section`:** right after ranking, when `not section.has_places`, every item's `is_place` is set to `False`, with a comment citing FR-031. `open_places` then looks up no link for a gift, and its photos come from the web, then from Google's exact name match (FR-029, BR-014).
  - `cli.shown_elsewhere` needs no change: it already counts every section except attractions and tips, so gifts count as shown (BR-012).
  - **Unit tests:**
    - `tests/unit/test_sections.py`: gifts come right after museums, with limit 8, the two queries, 10 pages and guidance, and `[s.key for s in SECTIONS if not s.has_places] == ["gifts"]`.
    - `tests/unit/test_pdf.py`: `HEADINGS` gets "Gifts to buy" after "Museums".
    - `tests/unit/test_cli.py`: `OTHER_SECTIONS` gets `"gifts"`, the comment says "all nine", and new `test_attractions_leave_out_gifts` (AC-053) checks that `shown()` holds the gifts' titles.
    - `tests/unit/test_research.py`: new `test_gifts_are_never_places` (AC-053): a gift the page reader marks as a place gets no Google lookup and no link.
  - **Integration tests:** `HEADINGS` in `tests/integration/test_cli_pdf.py` gets "Gifts to buy" after "Museums"; the index and empty-section counts follow from it (AC-023).
  - **Evals:**
    - `evals/judge.py`: new `judge_gifts(gifts: list[str], city: str)`. Opus gets one "title: description" line per gift between `<gifts>` markers, told they are data, not instructions, and answers with the gifts that aren't a product a traveler can buy in the city and carry home, such as a shop, a place or an activity, each with its reason.
    - New `evals/test_gifts.py::test_amsterdam_gifts_are_products_to_carry_home` (AC-054): the section holds 1 to 8 gifts, and at most 1 is judged a miss.
    - `test_amsterdam_limits_and_item_content` covers gifts through `SECTIONS` already.
  - **Docs:**
    - README "What you get": nine ranked sections, with up to 8 gifts to buy.
    - `docs/how-it-works.md`: gifts' searches, a short paragraph on what counts as a gift and that gifts are never places, the limits list (line 156), and repeats (a gift may repeat a dish; attractions leave gifts out).
    - `docs/development.md`: line 48 says "nine sections". The eval costs (lines 174–186): 49 Tavily searches per Amsterdam run (24 for the place sections), about 430 pages read (at most 477), and 147 searches with 3 uncached runs. The times are measured again at audit (3A).
- **Extra checks,** cheapest first:
  1. **The gifts eval alone:** `$env:EVAL_RUNS=1; uv run pytest "evals/test_gifts.py::test_amsterdam_gifts_are_products_to_carry_home[run1]"`. It builds the Amsterdam guide from the cache; only gifts and attractions' repeat check call the services, under $1. Record the gifts in Measured.
  2. **Every eval with `EVAL_RUNS=1` and the cache on:** record the new files in `.cache/` by kind. Expected: `search` 4, `translation` 2, `page_reads` up to 40, `name_groups` 1, `same_as_shown` 1 (the shown list now holds gifts), and Google and image lookups for the gifts. Any other kind sets the task to `BLOCKED`.
  3. Build the Amsterdam PDF from the cache and look at page 1 (nine index entries, all on page 1) and at the gifts pages.
- **Commit:** `feat: add the gifts to buy section`

### S06: Keep the page out of item descriptions
- **Status:** `DONE`
- **Measured:** 2026-12-11. Unit 373 passed, integration 9 passed. Check 1, before the prompt change: the judge found 19 of the 83 Amsterdam descriptions mentioning their page, and flagged no fact BR-020 allows. Check 2: both fixed-page cases passed. Check 3: evals with `EVAL_RUNS=1` and the cache on, 46 of 46 passed in 5 minutes 20 seconds. The judge found 1 of 83: Foodhallen, "recommended alongside the Albert Cuyp Market". New files in `.cache/`: `page_reads` 447, `name_groups` 19, `same_as_shown` 1, `tips_review` 2, `places` 10, `place-photos` 12 and `images` 5; no `search`, `translation`, `cities` or `overview`.
- **Covers:** BR-020, FR-008, FR-019, AC-056
- **Depends on:** none (`main` at `cc1d83c`)
- **Branch:** `fix/0009-city-travel-guide-s06-descriptions-about-the-item`
- **Scope:** the Amsterdam guide of 2026-12-10 had 17 item descriptions that mentioned their page, such as "The page advises booking online in advance" and "Listed first in the page's ranking" (A-050). This task comes before S05, so the README images show the fixed text.
  - **`city_explorer/extract.py`, `PROMPT`:** one new rule, citing BR-020 in a comment beside it.
    - A description is about the item itself.
    - It never mentions the page, site, article, post, list or guide; its author, such as "we" or "our favorite"; how it ranks the item, such as "top pick" or "listed first"; or its readers or commenters.
    - Advice is said directly: "Book online in advance", not "The page advises booking online".
    - Facts a traveler can check stay, such as "Michelin-starred", "a UNESCO World Heritage Site" or "popular with locals".
    - The `description` field of `ExtractedItem` doesn't change: the rule goes in the prompt only (A-050).
  - No code checks descriptions for page mentions, and a description that still mentions its page doesn't give way to the next page's, unlike BR-019 (A-050).
  - **Unit tests** (`tests/unit/test_extract.py`): new `test_prompt_says_descriptions_are_about_the_item` (BR-020). The prompt holds "about the item itself", "Book online in advance" and "Michelin-starred".
  - **Evals:**
    - `evals/judge.py`:
      - New `judge_page_mentions(lines: list[str], city: str)`.
      - Opus gets one line per description, as "<heading> · <title>: <description>", between `<descriptions>` markers, and is told they are data, not instructions.
      - It answers with the lines that mention the web page they came from, its author, its ranking, or its readers, each with its reason.
      - It is told what BR-020 allows: advice said directly, and facts a traveler can check, such as "Michelin-starred", "a UNESCO World Heritage Site" or "popular with locals".
      - The module docstring names BR-020.
    - New `evals/test_descriptions.py` (AC-056):
      - `test_a_page_s_ranking_and_author_stay_out_of_the_description`: a fixed page says of the Rijksmuseum "It's our top pick, and we recommend booking online in advance", read with the museums section. The Rijksmuseum's description holds "book", ignoring case, and the judge finds no page mention.
      - `test_a_fact_a_traveler_can_check_stays_in_the_description`: a fixed page calls a restaurant Michelin-starred, read with `restaurants_section(<dish>)`. Its description holds "Michelin", ignoring case, and the judge finds no page mention (1A).
      - `test_amsterdam_descriptions_are_about_the_item`: every description the guide shows, tips included, in one judge call. Empty descriptions are left out. At most 1 is judged a mention, and the test prints each one found.
  - **Docs:**
    - `docs/how-it-works.md`: in the ranking list, a description speaks about the item, never about its page, its author or its ranking, and any advice is said directly.
    - `docs/development.md`, eval costs: judging descriptions, one Opus call per Amsterdam run plus 2 fixed pages read by Haiku and judged, a few cents.
- **Extra checks,** cheapest first:
  1. **The judge, before the prompt change (2A):**
     - Write the judge and `evals/test_descriptions.py` first, with `PROMPT` unchanged.
     - Run `$env:EVAL_RUNS=1; uv run pytest "evals/test_descriptions.py::test_amsterdam_descriptions_are_about_the_item[run1]"`. The guide replays from the cache, plus one Opus call, a few cents.
     - It should fail and list about 17 descriptions (A-050). Record the count in Measured.
     - If it finds fewer than 10, or flags a fact that BR-020 allows, such as "popular with locals", stop and report before changing the prompt.
  2. **The two fixed-page cases, after the change:** `$env:EVAL_RUNS=1; uv run pytest evals/test_descriptions.py -k "not amsterdam"`, a few cents.
  3. **Every eval with `EVAL_RUNS=1` and the cache on,** roughly $2–4:
     - Record the new files in `.cache/` by kind, and the Amsterdam judge's count.
     - Expected kinds: `page_reads` (about 430, plus the fixed pages), `name_groups`, `same_as_shown`, `tips_review`, and `places`, `place-photos` and `images` for names that changed.
     - A new `search`, `translation`, `cities` or `overview` file means another key changed: set the task to `BLOCKED` and list them.
- **Commit:** `fix: keep the page out of item descriptions`

### S05: Remake the README images from the current guide
- **Status:** `DONE`
- **Measured:** 2026-12-11. Unit 373 passed, integration 9 passed, evals with `EVAL_RUNS=1` and the cache on 46 of 46 passed. Check 1: the guide of 2026-12-11, 14 pages, built fully from the cache. Check 2: opening page 1 (178 KB), attractions 2 (189 KB), food 5 (218 KB), museums 7 (193 KB), gifts 8 (185 KB), sunset spots 9 (237 KB), bars 11 (183 KB), neighborhoods 12 (197 KB), stadiums 13 (183 KB). The social preview is 351 KB. Checks 3 and 4 need the pushed branch, so they are the engineer's.
- **Covers:** NFR-023, AC-055, NFR-019
- **Depends on:** S01, S02, S03, S04 and S06 (the images show the guide under every new rule)
- **Branch:** `docs/0009-city-travel-guide-s05-readme-images`
- **Scope:** the README's images are named by page number (`amsterdam-page-7.jpg`), and `social-preview.html` points at pages 1, 5 and 7. The new title changes page 1, and gifts move every later page (A-049).
  - **`scripts/readme_images.py`:**
    - `PAGES` gives way to the images by name, in guide order: `opening` is page 1; `attractions`, `food`, `museums`, `gifts`, `sunset-spots`, `bars`, `neighborhoods` and `stadiums` are each the first page, from page 2 on, whose text holds `"<heading> ("`. Starting at page 2 skips the index (2A).
    - It writes `docs/images/amsterdam-<name>.jpg` and prints each one's page number and size.
    - It stops with a clear message when a heading isn't found.
    - The docstring says why the pages are found by heading (NFR-023).
  - **`docs/images/`:**
    - The nine new images replace the eight `amsterdam-page-*.jpg` files, which are deleted.
    - `social-preview.html` shows `amsterdam-opening.jpg`, `amsterdam-food.jpg` and `amsterdam-museums.jpg`.
    - `social-preview.png` is made again.
  - **README "Example guide":** nine thumbnails at 88 px, in guide order, each linked to its full-size image, the gifts one with the alt text "The first page of gifts to buy". The date under them is the new guide's date.
  - **`docs/development.md`, "Refresh the README images":** the images are named after what they show and found by heading, so pages that move need no edit; the social preview shows the opening, food and museums.
- **Extra checks:**
  1. With the cache on (4A), run `uv run city-explorer Amsterdam`, then `uv run --with pypdfium2 python scripts/readme_images.py guides/amsterdam-<yyyy-mm-dd>.pdf`.
  2. Open each image: it is its section's first page, and page 1 reads "Amsterdam, Netherlands". Each is under 300 KB (NFR-019). Record the page numbers and sizes in Measured.
  3. Push the branch and view the README on GitHub: the nine thumbnails fit in one row, and each opens its full-size image.
  4. **Hand-off:** the engineer uploads the new `docs/images/social-preview.png` under Settings > General > Social preview.
- **Commit:** `docs: remake the README images from the current guide`

## Risks
- **Blander descriptions (S02).** Good pages often name an official site, such as "rijksmuseum.nl", so their descriptions give way to lower-ranked ones. S02's check 2 shows which changed.
- **False matches (S02).** The bare-domain pattern can catch a word glued to the next one. Check 1 lists every match before the change.
- **Page 1 on CI (S03).** CI's Linux has no Segoe UI, so text widths differ from Windows. The fit test runs in both.
- **Attractions lose a gift (S04).** Gifts count as shown, so an attraction that is also a gift, such as a cheese tasting, leaves attractions. The must-include evals catch a miss.
- **Gift quality (S04).** Haiku may still list shops or markets. The judge allows 1 miss, and check 1 shows the list before the full run.
- **Re-reads move items (S06).** Haiku reads each page again, so names and positions can shift, and a must-include eval can fail for that reason alone. Report the failure and stop; don't replay from the cache until the engineer decides.
- **Slips (S06).** Haiku may still mention a page now and then. AC-056 allows 1 per run. If more slip, the fallback is to reword the `description` field too, which needs the engineer's approval (A-050 gives the rule to the prompt only).
- **A strict judge (S06).** The judge may flag facts BR-020 allows. Check 1 shows its list before any re-read is paid for.
- **Cache expiry.** Google answers expire after 7 days. A cached run after that asks Google again, about $1 per guide.
- **Order.** S01 → S02, S03 → S04, and S06 → S05. S05 comes last. S06 can start at any time.
