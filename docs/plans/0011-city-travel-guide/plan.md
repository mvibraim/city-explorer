# Plan: 0011-city-travel-guide

Approved: 2026-12-20 at commit `566a5f0130800c46ec1d1f59da6eb7de83aece73`
Amended: 2026-12-20, with the `/codehelm:specify` answers (A-053)
Sources: `docs/specs/0001-city-travel-guide.md`, and the request of 2026-12-20:
- In the Madrid guide, Vallecas Stadium links to `rayovallecano`, the profile of Rayo Vallecano, the home team. The stadium has no profile of its own.
- In the Madrid guide, the Moncloa Lighthouse has two Maps entries, and the guide takes the wrong one. Always prefer the Maps entry with more information, such as reviews, photos, popular times and a phone number.
- In the Amsterdam guide, the Red Light District links to `amsterdamredlightdistricttour`, which isn't an official profile. The district has none.
- Add an "Explore <name> on Instagram" link to Instagram's search. Rename "Google Maps" to "Locate on map", and "Instagram" to "@handle on Instagram". Use a smaller font if needed.
- The pros and cons of a Claude check of each link were answered before this plan: code rules first, a Claude check only if wrong links remain (ADR-0016).

The engineer's answers of 2026-12-20, each as recommended:
- The PROPOSED requirements below are approved.
- An entry's information is scored by reviews, photos, phone, website, opening hours and business status, with ties going to more reviews. Google's API gives no popular times.
- Every item with a card gets the Explore link, places and dishes alike. Its search is the English name and the city, and its label shows the name only.
- Restaurants under a dish get no Explore link.
- A place with no Google business status counts as no business.

The engineer's `/codehelm:specify` answers of 2026-12-20:
- Gifts keep FR-031 and get no Explore link.
- A permanently closed entry is chosen only when no other matching entry remains (BR-023, BR-008).
- The Explore search names the city as BR-016 does, such as "Portland, Maine".
- The Explore link is a search, so BR-009 doesn't apply to it.

Postman: `none — the agent is a terminal app with no HTTP API (approved 2026-12-07)`

## Goal
**Goal:** a place's links belong to it, and their labels say what they do:
- Its Maps entry is the matching one with the most information (BR-023).
- Its Instagram profile is its own, never a club's, a portal's or a tour company's. A district, square or street gets none (BR-022, FR-032).
- Its links read "Locate on map", "@handle on Instagram" and "Explore <name> on Instagram" (FR-009, FR-012, FR-033).

**Out of scope:**
- A Claude check of each link (ADR-0016). It is the next step if wrong links remain.
- Google's popular times, which the Places API doesn't return.
- An Explore link for restaurants under a dish, for gifts and for tips.
- Q-001 to Q-003 stay open.

`/codehelm:specify` wrote the requirements below into the spec on 2026-12-20, as CLAUDE.md asks before S01. Every requirement here is covered by a task.

## Test commands
- Unit: `uv run pytest tests/unit`
- Integration: `uv run pytest tests/integration`. Runs the CLI end to end with Claude, Tavily and Google stubbed, and prints a real PDF with Chromium.
- Build / lint: `uv run ruff check .` and `uv run ruff format --check .`
- Evals: `uv run pytest evals`. They call the real services with the keys in `.env` and spend credits.
  - **In each task:** `$env:EVAL_RUNS=1; uv run pytest evals` with the cache on, each case passing 1 of 1 runs. Any failure sets the task to `BLOCKED`.
    - S01 changes Google's fields, and with them every `places` cache key, so the Amsterdam guide asks Google again for each place, about 70 lookups. No Claude or Tavily key changes.
    - S02 can send a place whose website no longer gives a profile to the Instagram search, a few new Tavily searches per city.
    - S03 and S04 add no service call.
  - **The Amsterdam check, in every task:** count the files in `.cache/` before and after the eval run. Only `places`, `place-photos` and, in S02, `instagram` files may be new. Any other new file means a Claude prompt or key changed, which these tasks must not do: set the task to `BLOCKED` and list the new files' kinds.
  - **At audit:** `$env:NO_CACHE=1; Remove-Item Env:EVAL_RUNS -ErrorAction Ignore; uv run pytest evals`, each case passing 3 of 3 runs (NFR-003). The new `evals/test_links.py` cases add about 3 Google lookups and up to 2 Tavily searches per run.
  - **When an uncached run fails:** report the failure and its likely cause, and stop. Don't go on to a cached replay until the engineer decides.

## Requirements
| ID | Requirement, or Given / When / Then | Basis |
|---|---|---|
| BR-023 | A place's Google Maps lookup reads 5 results. Of those whose name matches the place (BR-021), the place takes the one with the most information. An entry scores one point each for reviews, photos, a phone number, a website, opening hours and a business status, and ties go to the one with more reviews, then to Google's order. An entry listed as permanently closed is chosen only when no other matching entry remains, so Google removes a place (BR-008) only when every matching entry is permanently closed. Google's lookups for the city's photos and for an item that isn't a place still read 1 result. | ASSUMPTION (engineer, 2026-12-20) |
| BR-008 (amended) | A place is known to be closed by Google when the Maps entry chosen for it (BR-023) is listed as permanently closed. | ASSUMPTION (engineer, 2026-12-20) |
| BR-009 (amended) | The Explore link of FR-033 is a search the traveler runs, not a link that claims to be the item's own, so BR-009 doesn't apply to it. | ASSUMPTION (engineer, 2026-12-20) |
| BR-016 (amended) | Every web search, Google Maps lookup and Instagram search link (FR-033) names the city so that it can't mean another city of the same name. | ASSUMPTION (engineer, 2026-12-20) |
| BR-022 (amended) | A website that links to only one Instagram profile gives it only when the profile's handle, or the website's own domain without "www." and its ending, matches one of the place's names or Google Maps' name for it, as BR-022 compares handles. A website that is itself an Instagram profile gives that profile. Otherwise the website gives none, and FR-032 searches. The rule for a website with several profiles doesn't change. | ASSUMPTION (engineer, 2026-12-20) |
| FR-032 (amended) | A place whose Google Maps entry has no business status, such as a district, square or street, gets no Instagram link: neither its website nor an Instagram search is read. | ASSUMPTION (engineer, 2026-12-20) |
| FR-009 (amended) | A place's links read "Locate on map" for its Maps entry and "@handle on Instagram", such as "@picalagartosmad on Instagram", for its profile. A link that isn't found is left out. | EXPLICIT (request, 2026-12-20) |
| FR-012 (amended) | A restaurant under a dish shows its links as "Name - @handle on Instagram · Locate on map", with no Explore link. | ASSUMPTION (engineer, 2026-12-20) |
| FR-033 | Every item shown with a title, a description and photos (FR-008), places, dishes, activities and events alike, ends its links with "Explore <name> on Instagram", where <name> is the item's English name. It links to Instagram's search for the English name and the city, named as BR-016 says, `https://www.instagram.com/explore/search/keyword/?q=<name> <city>`, URL-encoded, such as "Rijksmuseum Amsterdam" or "Holy Donut Portland, Maine". Gifts (FR-031), tips (FR-019) and restaurants under a food (FR-012) have none. The links may use a smaller font, so that a card's links take at most two lines. | EXPLICIT (request, 2026-12-20) |
| AC-060 | BR-022: **Given** Vallecas Stadium, whose Google website `rayovallecano.es/club/estadio` links only to `rayovallecano` **when** its Instagram link is looked up **then** the website gives no profile, and the place doesn't get `rayovallecano`. **Given** the Prado, whose website `museodelprado.es` links only to `museoprado` **then** it gets `museoprado`, because the domain matches "Museo del Prado". **Given** a website `instagram.com/ble_sucre/` **then** it gives `ble_sucre`. | ASSUMPTION (engineer, 2026-12-20) |
| AC-061 | FR-032: **Given** the Red Light District, whose Google entry "De Wallen" has no business status **when** the guide is created **then** it shows a "Locate on map" link and no Instagram profile, and no Instagram search is run for it. | ASSUMPTION (engineer, 2026-12-20) |
| AC-062 | BR-023, BR-021, BR-008: **Given** Google's results for the Moncloa Lighthouse, a bare "Faro de Moncloa" entry with photos only and another matching entry with reviews, a website and opening hours **when** its Maps link is looked up **then** it gets the second entry's link. **Given** a richer result whose name doesn't match **then** it is never chosen. **Given** two matching entries, a permanently closed one with more information and an open one **then** the place gets the open entry and stays in the guide. **Given** matching entries that are all permanently closed **then** the place is left out (BR-008). | ASSUMPTION (engineer, 2026-12-20) |
| AC-063 | FR-009, FR-012, FR-033, BR-016: **Given** a place with both links in the Amsterdam guide **when** the PDF is printed **then** its card reads "Locate on map · @<handle> on Instagram · Explore <name> on Instagram", and its Explore link searches "<name> Amsterdam". A dish's card has only the Explore link, a gift's card has no links, and a restaurant reads "Name - @<handle> on Instagram · Locate on map". No card shows "Google Maps" or a bare "Instagram" as a link. **Given** a guide to Portland, Maine **then** each Explore link searches "<name> Portland, Maine". | EXPLICIT (request, 2026-12-20) |
| A-052 | The cache of 2026-12-20 shows the causes. Vallecas Stadium's Google website is a page on the club's site, which links to one profile, so BR-022 took it. Club stadiums (Vélez, Málaga CF, PSV, Atlético) and tourist portals (esmadrid.com, madrid.es) share the pattern. Google's entry for the Red Light District is "De Wallen", with no business status and no website, and the Instagram search found the profile name "Amsterdam Red Light District". 61 of 514 cached entries have no business status, nearly all districts, squares and streets, such as Gran Vía, Dam Square and Jordaan, which got `granviademadrid` by search. Google's only result for the Moncloa Lighthouse, with `pageSize: 1`, is "Faro de Moncloa" with photos and no business status, website or hours. The richest-entry fields (`userRatingCount`, `nationalPhoneNumber`, `regularOpeningHours`) are in the same price tier as `websiteUri`, and a Text Search costs the same for 1 or 5 results. | ASSUMPTION (engineer, 2026-12-20) |
| A-053 | The specify answers of 2026-12-20. Gifts keep FR-031, with no Instagram link of any kind, so they get no Explore link. A permanently closed entry is passed over while another matching entry remains, so a place that moved isn't removed by its old address's richer entry. The Explore search names the city as BR-016 does, so a guide to Portland, Maine doesn't search the places of Portland, Oregon. The Explore link is a search, not a claim that it is the item's own, so BR-009 doesn't apply to it. | ASSUMPTION (engineer, 2026-12-20) |

## Decisions
- New: [ADR-0016: Take the Maps entry with the most information, and an Instagram profile only from a place's own website or name](../../adr/0016-richest-maps-entry-and-profiles-that-match.md). It supersedes ADR-0015.
- Relied on:
  - [ADR-0001: Build the guide with a fixed research pipeline](../../adr/0001-fixed-research-pipeline.md): every new rule is code in the places step or the template. No Claude call is added.
  - [ADR-0006: Cache the services' answers on disk](../../adr/0006-cache-service-answers-on-disk.md): S01's fields change the `places` key, and no other key changes.
  - [ADR-0004: Print the PDF from HTML with Chromium](../../adr/0004-pdf-from-html-with-chromium.md): the labels and font are template changes.
- Engineering choices, named in task scopes:
  - `places.info_score()` scores an entry (S01).
  - `text_search` keeps returning one entry. A new `place_results()` returns the list for `find_place` (S01).
  - `places.website_name()` gives a website's domain label for the BR-022 match (S02).
  - A `handle` Jinja filter in `pdf.py` turns a profile URL into "@handle", and the Explore URL is built in the template with Jinja's `urlencode` and `guide.search_name`, the city's BR-016 search name (S04).

## Tasks
### S01: Take the Maps entry with the most information
- **Status:** `NOT STARTED`
- **Covers:** BR-023, BR-021, BR-009, BR-008, AC-062
- **Depends on:** the spec amendment from `/codehelm:specify` merged
- **Branch:** `fix/0011-city-travel-guide-s01-richest-maps-entry`
- **Scope:** `find_place` keeps Google's top result only, so the Moncloa Lighthouse gets a bare landmark entry (A-052).
  - **Probe first, free:** with the real key, ask Google for "Moncloa Lighthouse, Madrid" with `pageSize: 5` and the new fields. Record each result's name, `cid`, score and review count in Measured. The eval below uses the right entry's `cid`. If no second matching entry comes back, set the task to `BLOCKED` with what came back.
  - **`city_explorer/places.py`:**
    - `PLACE_FIELDS` adds `places.userRatingCount`, `places.nationalPhoneNumber` and `places.regularOpeningHours`.
    - `ask_google` takes a `size` argument, 1 by default. New `place_results(query, area) -> list[dict]` asks for 5, cached as `places` for 7 days and memoized like `text_search`. An empty list is saved as `{"places": []}`, because the cache never keeps `None`.
    - New `info_score(place) -> tuple[int, int]`: one point each for `userRatingCount`, `photos`, `nationalPhoneNumber`, `websiteUri`, `regularOpeningHours` and `businessStatus`, then the review count.
    - `find_place` keeps the results whose name matches (`names_match`) and returns the one with the highest `info_score`, or None. Equal scores keep Google's order. A result whose `businessStatus` is `CLOSED_PERMANENTLY` is chosen only when no other matching result remains, so `open_places` drops the place only when every matching entry is closed (BR-008, A-053).
    - `city_place` and `add_google_photos` still read 1 result.
    - The module docstring cites BR-023 and ADR-0016.
  - **Unit tests** (`tests/unit/test_places.py`): new `test_the_matching_entry_with_more_information_is_chosen` (AC-062), `test_a_richer_entry_that_does_not_match_is_never_chosen` (AC-062), `test_equal_scores_keep_googles_order`, `test_an_open_entry_beats_a_richer_closed_one` (AC-062), `test_a_place_whose_entries_are_all_closed_is_left_out` (AC-062), and parametrized `test_info_score` cases. Existing tests that stub one Google answer still pass. The `tests/conftest.py` stub already answers `{}`, which gives no results.
  - **Evals:** `evals/test_links.py` gains `test_moncloa_lighthouse_gets_its_richer_entry`: an `Item` "Moncloa Lighthouse" with the local name "Faro de Moncloa" goes through `open_places` and must get the probed `cid`. 1 Google lookup per run.
  - **Docs:** `docs/how-it-works.md`, the links list: Google is asked for 5 results, and the richest matching one wins. `docs/development.md`: the eval costs.
- **Extra checks:**
  1. **Madrid, free:** with the cache full, build `uv run city-explorer "Madrid, Spain"` on `main` and on the branch. A throwaway script, kept out of the repo, lists each item whose Maps link changed, as "Item: old name → new name". Record the count and the list in Measured, for the engineer to check by eye. The Moncloa Lighthouse must change.
  2. **Amsterdam:** the Amsterdam check under Test commands.
- **Commit:** `fix: take the Maps entry with the most information`

### S02: Take a website's profile only when it is the place's own
- **Status:** `NOT STARTED`
- **Covers:** BR-022, BR-009, AC-060
- **Depends on:** S01
- **Branch:** `fix/0011-city-travel-guide-s02-website-profile-must-match`
- **Scope:** a website that links to one profile gives it today, even when the website is the club's or a tourist portal's (A-052).
  - **`city_explorer/places.py`:**
    - New `website_name(website) -> str`: the host without "www." and without its last part, such as "rayovallecano" for `http://www.rayovallecano.es/club/estadio` and "museodelprado" for `https://www.museodelprado.es/`. "" for a bad URL.
    - `instagram_url(website, names)`: a website that is itself an Instagram profile gives it, as before. One profile from a fetched site counts only when `handle_matches(handle, names)` or `handle_matches(website_name(website), names)`. Several keep today's rule. Otherwise "".
    - The docstrings cite the amended BR-022.
  - **Unit tests** (`tests/unit/test_places.py`): new `test_a_club_site_does_not_lend_its_profile_to_the_stadium` (AC-060, Vallecas), `test_a_site_named_like_the_place_gives_its_only_profile` (AC-060, Prado), `test_a_website_that_is_a_profile_gives_it` (AC-060, `ble_sucre`), and parametrized `test_website_name` cases. Update any existing test whose single profile matches neither the handle nor the domain.
  - **Evals:** `evals/test_links.py` gains `test_vallecas_stadium_does_not_get_the_clubs_profile`: the stadium, with its names from the Madrid guide, must not get `rayovallecano`. 1 Google lookup, 1 website fetch and up to 2 Tavily searches per run.
  - **Docs:** `docs/how-it-works.md`, the Instagram bullet. `README.md`, only where it says how Instagram links are found.
- **Extra checks:**
  1. **Madrid and Amsterdam:** with the cache full, build both guides on `main` and on the branch. List every Instagram link lost or changed, as "Item: old → new or none", and count the new `instagram` cache files. Record both in Measured, for the engineer to check by eye. Vallecas Stadium must lose `rayovallecano`. If more than a third of the lost links look correct to the engineer, the task is `BLOCKED` to revisit ADR-0016.
- **Commit:** `fix: take a website's profile only when it is the place's own`

### S03: Give districts, squares and streets no Instagram link
- **Status:** `NOT STARTED`
- **Covers:** FR-032, BR-009, AC-061
- **Depends on:** S02
- **Branch:** `fix/0011-city-travel-guide-s03-no-instagram-for-areas`
- **Scope:** a district has no official profile, yet the Instagram search finds tour companies and fan accounts named like it (A-052).
  - **`city_explorer/places.py`:** `open_places` looks up the Instagram link, from the website or by search, only when the chosen entry has a `businessStatus`. The Maps link and photos don't change. The docstrings cite the amended FR-032.
  - **Unit tests** (`tests/unit/test_places.py`): new `test_an_area_gets_no_instagram_and_no_search` (AC-061), where the `instagram_results` stub fails the test if called, and `test_a_business_is_still_searched`.
  - **Integration:** `tests/integration/test_cli_pdf.py`, the place that gets its Instagram link from the search keeps a `businessStatus` in its stub.
  - **Evals:** `evals/test_links.py` gains `test_the_red_light_district_gets_no_instagram`: it keeps a Maps link and gets no Instagram link. 1 Google lookup per run.
  - **Docs:** `docs/how-it-works.md`, the Instagram bullet.
- **Extra checks:**
  1. **Madrid and Amsterdam:** with the cache full, build both guides on `main` and on the branch, and list every Instagram link lost, in Measured. Red Light District and Gran Vía must lose theirs. Any lost link on a museum, restaurant, bar or shop goes in Measured as a risk.
- **Commit:** `fix: give districts, squares and streets no Instagram link`

### S04: Label links by what they do and add an Instagram search link
- **Status:** `NOT STARTED`
- **Covers:** FR-009, FR-012, FR-033, BR-016, AC-063
- **Depends on:** S03
- **Branch:** `feat/0011-city-travel-guide-s04-link-labels`
- **Scope:** the links read "Google Maps" and "Instagram", and an item with no profile has no way into Instagram.
  - **Probe first, free:** open `https://www.instagram.com/explore/search/keyword/?q=Picalagartos%20Madrid` in a browser signed in to Instagram, and on a phone with the app. Record in Measured what each opens. If neither opens Instagram's search results, set the task to `BLOCKED` with what they open.
  - **`city_explorer/guide.py`, `city_explorer/cli.py`:** `Guide` gains `search_name: str = ""`, the city's name as BR-016 searches it, such as "Portland, Maine". `build_guide` sets it from `city.search_name`.
  - **`city_explorer/pdf.py`:** a new Jinja filter `handle`, from `https://www.instagram.com/picalagartosmad/` to "@picalagartosmad".
  - **`city_explorer/templates/guide.html`:**
    - The card's links: "Locate on map", then "@handle on Instagram", then "Explore <English name> on Instagram", joined by " · ", each shown only when it has a link. Every card has the Explore link, except in the `gifts` section (FR-033, FR-031).
    - `restaurant_links`: "@handle on Instagram · Locate on map", with no Explore link (FR-012).
    - The Explore URL is `https://www.instagram.com/explore/search/keyword/?q=` plus `(item.english_name ~ " " ~ guide.search_name) | urlencode`.
    - `.links` and `.restaurants` drop from 8.5pt to 7.5pt only if a Madrid card's links take three lines or more at 8.5pt. The comment says why.
  - **Unit tests** (`tests/unit/test_pdf.py`): update the label assertions, and add `test_a_card_ends_with_an_instagram_search_link` (AC-063), `test_a_dish_shows_only_the_search_link` (AC-063), `test_a_restaurant_has_no_search_link` (AC-063), `test_a_gift_has_no_search_link` (AC-063) and `test_the_search_names_the_city_as_searches_do` (AC-063).
  - **Integration:** `tests/integration/test_cli_pdf.py` reads "Locate on map", "@<handle> on Instagram" and "Explore … on Instagram" back from the PDF, and no "Google Maps" link label.
  - **Docs:** `README.md`, the links bullet. `docs/how-it-works.md`, the links list. The spec's FR-012 example, through `/codehelm:specify`.
- **Extra checks:**
  1. **Madrid, free:** build the Madrid guide on the branch and look at it. Record in Measured the font size used and how many lines the longest card's links take. Attach a screenshot of one place card and one dish card for the engineer.
- **Commit:** `feat: label links by what they do and add an Instagram search link`

## Risks
- S02 may drop a correct profile whose handle and website domain both differ from the place's names. The Instagram search can still find it by its profile name. S02's lists measure the loss, and the engineer decides.
- The richest matching entry could be a shop or hotel whose name contains the place's name. BR-021's name match limits this, and S01 lists every changed Maps link.
- A real business that Google lists with no business status, such as Amsterdam Museum's entry today, loses its Instagram link. S01's richer entry usually has a status, and S03 lists any such loss.
- Instagram's search page may need a signed-in visitor, or may change its URL. The S04 probe checks it first.
- S01 changes every `places` cache key, so the first run of each cached city asks Google for every place again. That stays within Google's free monthly use.
