# Plan: 0003-city-travel-guide-local-highlights

Approved: 2026-12-09 at commit `4de5eb001c552206cb0cf63cdbe3110acb972e2d`
Renamed: from `city-travel-guide-local-highlights` on 2026-12-10, when CodeHelm 4.9.0 began numbering plans. Its task branches and `Task: city-travel-guide-local-highlights/<task-id>` commits keep the old name.
Sources: `docs/specs/0001-city-travel-guide.md` (FR-010 amended, BR-015, AC-032 and A-038 added by this plan) and the engineer's request of 2026-12-09
Postman: `none — the agent is a terminal app with no HTTP API (approved 2026-12-07)`

## Goal
**Goal:** The guide shows more of what makes a city distinct. Attractions also search for what the city is famous for, such as Amsterdam's coffeeshops. Sunset spots also search rooftop bars and sky bars. An attraction's description says what makes it special to the city, such as the legal sex work in Amsterdam's Red Light District.
**Out of scope:**
- A ninth section for local specialties (ADR-0010).
- Coffeeshops as a must-include attraction, and LuminAir back in the sunset test: the engineer doesn't require them in every run (A-038).
- A second test city: Q-003 stays open, and the engineer chose no second-city check (2026-12-09).
- What other sections' descriptions say: BR-015 applies to attractions only.
- An Opus step that writes descriptions from all of an item's pages. This is the next option if the engineer wants the Amsterdam description checked again (see Risks).

This plan covers FR-010, FR-014, BR-015, AC-003 (attractions and sunset spots), AC-017 and AC-032. No requirement it touches is left uncovered.

## Test commands
- Unit: `uv run pytest tests/unit`
- Integration: `uv run pytest tests/integration`. Runs the CLI end to end with Claude, Tavily and Google stubbed, and prints a real PDF with Chromium.
- Build / lint: `uv run ruff check .` and `uv run ruff format --check .`
- Evals: `uv run pytest evals`. They call the real services with the keys in `.env` and spend credits.
  - **In each task:** run them with `EVAL_RUNS=1` and the cache on (PowerShell: `$env:EVAL_RUNS=1; uv run pytest evals`), each case passing 1 of 1 runs. Only the steps the task changed call the services again, because a changed search or prompt misses the cache (ADR-0006).
    - Expect `test_amsterdam_tips_are_practical_specific_and_varied[run1]` to fail from the cache, as the engineer accepted in S24–S26 of `0001-city-travel-guide`. This plan doesn't change tips research.
    - Any other failure sets the task to `BLOCKED`.
  - **At audit:** run them with `NO_CACHE=1` and the default `EVAL_RUNS=3` (PowerShell: `$env:NO_CACHE=1; Remove-Item Env:EVAL_RUNS -ErrorAction Ignore; uv run pytest evals`), each case passing 3 of 3 runs (NFR-003).
    - Estimate: about 35 minutes, 135 Tavily searches and roughly $6–10.
    - Cached runs replay the same pages, so only this run shows that A'DAM Lookout, the other AC-003 items and AC-032 hold in every run.

## Decisions
- [ADR-0010: Research each section with a fixed list of searches, including what makes the city distinct](../../adr/0010-searches-for-what-makes-a-city-distinct.md) (S01, S02). It supersedes [ADR-0005](../../adr/0005-fixed-searches-per-section.md).
- [ADR-0001: Build the guide with a fixed research pipeline](../../adr/0001-fixed-research-pipeline.md): the new searches are data in `sections.py`, not searches chosen by the model.
- [ADR-0006: Cache the services' answers on disk](../../adr/0006-cache-service-answers-on-disk.md): a changed search is a new Tavily call, and a changed guidance changes the page reader's prompt, so those pages are read again.
- [ADR-0007: Read 10 pages per search, and 6 for a dish's restaurants](../../adr/0007-fewer-pages-per-search.md): page counts don't change. Each new sunset search reads 10 pages, and the new attractions search reads 15.

## Tasks
### S01: Search rooftop bars and sky bars for sunset spots
- **Status:** `DONE`. Sunset diagnostic (2026-12-09, cache on): 38 pages read (before: 18). Top 5: LuminAir, NEMO Science Museum rooftop, Canvas at Volkshotel, Floor17, A'DAM Lookout. A'DAM Lookout stays in the top 5, 6th to 10th are W Lounge, GAPP, Skinny Bridge, Pllek and Zoku. The evals were not run in this task: the engineer asked to run them only when completing the last task (S03).
- **Covers:** FR-014, FR-025, AC-003 (sunset spots), AC-017; ADR-0010
- **Depends on:** none (`main` at `4de5eb0`)
- **Branch:** `feat/city-travel-guide-local-highlights-s01-rooftop-sunset-search`
- **Scope:** sunset spots draw on only 18 pages today. LuminAir, the one sky bar, ranks 5th on 3 pages. Rooftop bars such as Canvas and Floor17 rank 22nd to 37th (cached research of 2026-12-08, ADR-0010).
  - **`city_explorer/sections.py`:** sunset spots get a second search. Their `queries` become `("best places to watch the sunset in {city}", "best rooftop bars and sky bars to watch the sunset in {city}")`, with a comment citing FR-014 and ADR-0010.
    - The guidance doesn't change: it already names high-up bars, viewpoints and seafront spots.
    - `pages` stays 10.
  - **Unit tests** (`tests/unit/test_sections.py`, `test_section_searches`):
    - Its comment cites ADR-0010.
    - It checks sunset spots' two queries, and takes `sunset_spots` out of the loop that expects one search.
  - **Evals:** no new case.
    - `test_amsterdam_sections_include_the_must_haves[sunset_spots]` checks that A'DAM Lookout stays (AC-003).
    - The AC-017 case checks the new progress lines: English and Dutch, at most 10 websites each.
  - **Docs:** README.
    - "How a section is ranked" says sunset spots have two searches ("best places to watch the sunset" and "best rooftop bars and sky bars to watch the sunset").
    - "Evals" goes from 41 to 43 Tavily searches per guide (place sections 16 to 18), and from 123 to 129 for 3 uncached runs.
- **Extra checks:**
  1. **Sunset diagnostic, before the evals.** A throwaway script, kept out of the repo, researches only sunset spots for Amsterdam with the cache on. It runs `searches`, `search_pages`, `read_pages`, `group_names` and `rank_items`.
     - It prints the top 10 with the number of pages that mention each item, and the section's number of pages.
     - Cost: 2 Tavily searches, 1 translation and 1 grouping by Opus, and up to 20 pages read by Haiku. That is under $0.50 and about 2 minutes.
     - Record the top 5 and the number of pages in the status. Before (2026-12-08): NEMO Science Museum rooftop, Skinny Bridge, A'DAM Lookout, Pllek and LuminAir, from 18 pages.
     - If A'DAM Lookout leaves the top 5, set the task to `BLOCKED`. The engineer then chooses between the one merged search that ADR-0010 rejected, with 15 pages, and a spec change.
  2. Run the evals with `EVAL_RUNS=1` and the cache on. Sunset research comes from the diagnostic's cache. New sunset spots ask Google for their Maps entry and photos, and attractions ask Opus once more which items are shown elsewhere. That is a few cents.
- **Commit:** `feat: search rooftop bars and sky bars for sunset spots`

### S02: Search for what the city is famous for in attractions
- **Status:** `DONE`. Coffeeshops is not among the 15 attractions shown; the engineer confirmed on 2026-12-09 that it isn't required (A-038). Evals (2026-12-09, `EVAL_RUNS=1`, cache on): 32 passed, 1 failed, the tips case the plan expects to fail. Attractions now read 89 pages (before 59). The guide's 15: Canal cruise, Vondelpark, Red Light District, Royal Palace, Cycling, Dam Square, Nine Streets, Albert Cuyp Market, Heineken Experience, Begijnhof, Keukenhof, Canals, Flower Market, Artis, NDSM Wharf. Replay from the cache: Coffee shops ranks 29th of 529 (before 54th of 425), above the 15th item shown, Flower Market's rank is 20th. About five of the 28 items ahead of it are removed as shown in other sections, so it would need to rank near 20th. No shown attraction is a trait a traveler can't visit.
- **Covers:** FR-010 (amended by A-038), FR-025, AC-003 (attractions), AC-017; ADR-0010
- **Depends on:** S01 (both change `sections.py` and `test_section_searches`)
- **Branch:** `feat/city-travel-guide-local-highlights-s02-famous-for-search`
- **Scope:** coffeeshops are on 5 of the 59 attraction pages and rank 54th of 425. The 15th attraction shown, Flower Market, ranks 26th, on 11 pages (cached research of 2026-12-08). "Top things to do" and "famous landmarks" lists rarely name what makes a city distinct.
  - **`city_explorer/sections.py`**, attractions:
    - `queries` gets a third search, `"unique things {city} is famous for"`. It is one search for both "what is {city} famous for" and "unique things to do in {city}" lists (ADR-0010).
    - `guidance` changes from "the things every traveler must do and see: the most famous places, local activities and outdoor activities" to "the things every traveler must do and see: the most famous places, local activities, outdoor activities, and what the city is famous for that travelers can do or see in few other places, such as a local custom or an activity that is legal there and banned in most places" (FR-010).
      - "Can do or see" keeps out traits a traveler can't visit, such as a city's tolerance.
      - The guidance names no item, so it works for any city.
    - `pages` stays 15.
  - **Unit tests** (`tests/unit/test_sections.py`):
    - `test_section_searches` checks attractions' three queries.
    - New: `test_attractions_guidance_asks_for_what_the_city_is_famous_for` checks that the guidance has "famous for", "few other places" and "legal there".
  - **Evals:** no new case.
    - `test_amsterdam_sections_include_the_must_haves[attractions]` checks the AC-003 attractions.
    - The AC-017 case checks the new progress lines.
    - Coffeeshops have no eval, because they aren't a must-include item (A-038).
  - **Docs:** README.
    - "How a section is ranked" names the three attraction searches, and says attractions also cover what the city is famous for that few other places have, such as Amsterdam's coffeeshops.
    - "Evals" goes from 43 to 45 Tavily searches per guide (place sections 18 to 20), from 129 to 135 for 3 uncached runs, and gives the pages read as measured in this task (about 360 before, with up to 50 more).
- **Extra checks:**
  1. Run the evals with `EVAL_RUNS=1` and the cache on.
     - The new guidance changes the reader's prompt for attractions, so Haiku reads every attraction page again: about 60 cached pages and up to 30 new ones.
     - It also makes 2 Tavily searches, and 3 Opus calls to translate, group and find the attractions shown elsewhere, plus Google for new attractions.
     - That is under $1 and a few minutes.
  2. Render the Amsterdam guide from the cache (`uv run city-explorer Amsterdam`). The number of files in `.cache/` doesn't change.
     - Record the 15 attractions in the status, and whether Coffeeshops is among them.
     - If it isn't, find its rank with a throwaway script that replays attractions from the cache, and record it. Before: 54th of 425, on 5 of 59 pages.
     - Also list any attraction a traveler can't do or see, such as a city trait.
  3. If AC-003 fails, set the task to `BLOCKED`. Coffeeshops missing from the 15 doesn't block: the engineer confirmed it isn't required (A-038, 2026-12-09), and no eval checks it.
- **Commit:** `feat: search for what the city is famous for in attractions`

### S03: Say what makes each attraction special to the city
- **Status:** `DONE`. Evals (2026-12-09, `EVAL_RUNS=1`, cache on): the fixed-page case passes. The Amsterdam case failed and the engineer dropped it, so it is no longer in the suite; the other evals passed, except the tips case the plan expects to fail. After this task the Red Light District's description reads "Amsterdam's most famous district, in the oldest part of the city, known for brothels, gay bars, coffee shops and peep shows...": it says brothels but not prostitution, sex work or windows, and not that it is legal. So the guide does not say sex work is legal there.
- **Covers:** BR-015, AC-032
- **Depends on:** S02 (both change the attractions guidance; S02's pages decide which page gives the Red Light District its description)
- **Branch:** `feat/city-travel-guide-local-highlights-s03-what-makes-it-special`
- **Scope:** the Red Light District is in the guide, but its description, "known for its red neon lights; it is worth walking through after dark, ideally with a guide", comes from the page that ranks it highest. That page says "Girls in windows aside…", and the reader's summary dropped it. 15 of the 58 Red Light District descriptions in the cache mention window prostitution.
  - **`city_explorer/sections.py`:** attractions' `guidance` ends with ". In each description, say what makes the item special to the city when the page says so, such as a local custom or law" (BR-015). The tips guidance asks for its descriptions the same way.
    - "When the page says so" keeps the reader's rule that it adds nothing from its own knowledge (`extract.PROMPT`).
    - The shared reader prompt and `ExtractedItem`'s field descriptions don't change, so other sections keep their cached reads.
  - **Unit test** (`tests/unit/test_sections.py`): new `test_attractions_guidance_asks_what_makes_an_item_special` checks that the guidance has "what makes the item special to the city" and "when the page says so".
  - **Evals** (`evals/test_place_sections.py`):
    - `SEX_WORK = re.compile(r"prostitut|sex work|window", re.IGNORECASE)`. "sex work" also matches "sex workers".
    - New fixed page, `RED_LIGHT_PAGE`: a "Things to do in Amsterdam" list.
      - Item 1, the Red Light District (De Wallen), is described as Amsterdam's oldest quarter, with medieval alleys and the Oude Kerk, where sex work is legal and sex workers rent the red-lit windows.
      - Item 2 is Vondelpark.
    - `test_the_reader_says_what_makes_an_attraction_special` reads that page with `read_pages` for attractions. It finds the item whose English name contains "red light" or whose local name contains "wallen", and checks that its description matches `SEX_WORK` (AC-032).
    - No Amsterdam-guide case: the description depends on which page ranks the item highest, so the engineer dropped it (2026-12-09).
  - **Docs:** README.
    - "How a section is ranked" says an attraction's description says what makes it special to the city when its page says so, such as the legal sex work in the Red Light District.
    - "Evals" adds the new fixed page to the fixed pages line.
- **Extra checks:**
  1. Run the fixed-page eval alone first: `$env:EVAL_RUNS=1; uv run pytest evals/test_place_sections.py -k special` (one Haiku read, cents). If it fails, fix the guidance before the full run.
  2. Run the evals with `EVAL_RUNS=1` and the cache on.
     - Haiku reads every attraction page again, about 90.
     - Opus groups the names and finds the attractions shown elsewhere again.
     - That is under $1.
  3. Record the Red Light District's description before and after in the status, and whether it says sex work is legal. Before: "The city's red light district, known for its red neon lights; it is worth walking through after dark, ideally with a guide."
  4. If AC-032 fails, set the task to `BLOCKED`. The next option is an Opus step that writes each attraction's description from all of its pages, which needs the engineer's approval.
- **Commit:** `feat: say what makes each attraction special to the city`

## Risks
- **A'DAM Lookout may leave the sunset top 5** (S01, AC-003). Pages about rooftop bars can push viewpoints below the limit. S01's diagnostic checks this before the evals, and the audit's 3 of 3 runs check it again.
- **"Famous for" pages may crowd attractions** (S02):
  - They also name dishes, museums and neighborhoods. BR-012 removes the ones shown in other sections.
  - They may push must-include items down. Dam Square is 6th of the 15 shown today.
  - They may bring in traits a traveler can't visit; the guidance asks for things a traveler can do or see.
- **Coffeeshops may miss a run** (S02). They aren't a must-include item (A-038), so only S02's run checks them, and the audit doesn't.
- **AC-032 depends on one page** (S03). The description comes from the page that ranks the item highest, which may not mention sex work. No eval checks the Amsterdam guide for it (the engineer dropped that case on 2026-12-09), so only the fixed-page case guards the prompt. An Opus step that writes descriptions from all of an item's pages would be more reliable, with new code and one more Opus call per guide.
- **Longer descriptions** (S03): the new sentence may make attraction descriptions longer, so the cards take more room. The reader still writes one or two sentences (`ExtractedItem.description`).
- **Overfitting to Amsterdam** (Q-003): the searches and guidance name no item, but they are checked on Amsterdam only. The engineer chose no second-city check (2026-12-09).
- **Cache expiry:** the cached Google answers were saved on 2026-12-09 and expire after 7 days. A task's eval run after 2026-12-16 asks Google again, about $1 per guide. The cached Tavily searches last until 2027-01-07.
- **The observability plan** (`0002-city-travel-guide-observability`) is approved and not started. It changes different files; only the README may conflict. Either plan can go first.
