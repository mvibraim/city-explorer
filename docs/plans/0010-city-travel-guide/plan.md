# Plan: 0010-city-travel-guide

Approved: 2026-12-18 at commit `248be9a3b668e9e3adc5593b4ee6ed73fdd26dbd`; S03 amended 2026-12-18 at commit `50d3140d5687892229b3437921b982a2d7f3b332`
Sources: `docs/specs/0001-city-travel-guide.md`, and the request of 2026-12-18: in the Madrid guide, Picalagartos Sky Bar has no links, though its Instagram profile is picalagartosmad and its Maps entry is "Picalagartos - Restaurant & Azotea Bar". The engineer's answers of 2026-12-18:
- The new requirements below are approved (1, yes).
- The Instagram search covers every place found on Google with no profile from its website (2A).
- Names are matched by a plain code rule, not an Opus judge (3A).
- A short page name, such as "Picalagartos", may match Google's longer name (4, yes).
- A new ADR-0015 supersedes ADR-0003 and keeps its other choices (5A).
- An Instagram result also matches by its profile name, such as "Picalagartos", not only by its handle, such as "picalagartosmad".
- S03's probe was blocked, and its answers of 2026-12-18 are: search with the English name first, then with the shortest name; count distinct profiles; edit the spec and ADR-0015 in place and ship them with S03's commit.

Postman: `none — the agent is a terminal app with no HTTP API (approved 2026-12-07)`

## Goal
**Goal:** a place gets the links that belong to it even when its pages, Google and Instagram name it differently:
- Its Google Maps link, when Google's name matches any name its pages use (BR-021).
- Its own Instagram profile, when its website links to several profiles and one matches (BR-022), or when its website gives none and an Instagram search finds exactly one match (FR-032).
- BR-009 still holds: an uncertain link is left out.

**Out of scope:**
- Looking up a place's official website when Google lists none.
- A second Google search under another of the place's names.
- Reading Instagram or Maps links from the pages already searched. Tavily's text keeps almost no links (A-051).
- Items that aren't places, such as dishes and gifts, still take Google photos only from an exact name match, with no links (BR-014).
- Q-001 to Q-003 stay open.

The spec doesn't hold the requirements below yet. CLAUDE.md puts behavior changes into the spec first, so `/codehelm:specify` writes them into the spec before S01. Every requirement here is covered by a task.

## Test commands
- Unit: `uv run pytest tests/unit`
- Integration: `uv run pytest tests/integration`. Runs the CLI end to end with Claude, Tavily and Google stubbed, and prints a real PDF with Chromium.
- Build / lint: `uv run ruff check .` and `uv run ruff format --check .`
- Evals: `uv run pytest evals`. They call the real services with the keys in `.env` and spend credits.
  - **In each task:** `$env:EVAL_RUNS=1; uv run pytest evals` with the cache on, each case passing 1 of 1 runs.
    - S01 and S02 change no prompt and no cache key, so this replays from the cache. The exception is Google answers older than 7 days, which are asked again.
    - S03 adds the Instagram searches: about 40 to 60 Tavily searches for the Amsterdam guide, and 2 for the new links eval. Its extra checks measure the real count.
    - Any failure sets the task to `BLOCKED`.
  - **The Amsterdam check, in S01 and S02:** count the files in `.cache/` before and after the eval run. Only refreshed Google answers may be new. Any other new file means a prompt or a key changed, which these tasks must not do: set the task to `BLOCKED` and list the new files' kinds.
  - **At audit:** `$env:NO_CACHE=1; Remove-Item Env:EVAL_RUNS -ErrorAction Ignore; uv run pytest evals`, each case passing 3 of 3 runs (NFR-003). Before this plan, that was about 147 Tavily searches. S03 adds about 40 to 65 per run, about 120 to 195 in all. S03 records the measured count in `docs/development.md`.
  - **When an uncached run fails:** report the failure and its likely cause, and stop. Don't go on to a cached replay until the engineer decides.

## Requirements
| ID | Requirement, or Given / When / Then | Basis |
|---|---|---|
| BR-021 | A Google Maps entry belongs to a place when its name matches any name the place's pages use, among the names Opus grouped as that item (names.py), not only the group's English and local names. Names match as BR-009 compares them today: ignoring case and accents, one containing the other (BR-017). | ASSUMPTION (engineer, 2026-12-18) |
| BR-022 | When a place's website links to several Instagram profiles, the place gets the one whose handle matches one of its names, when exactly one does; otherwise none. A handle matches a name when the handle's letters and digits contain the name's, or the reverse, ignoring case, accents, spaces, dots and underscores. A name or handle shorter than 4 characters never matches, so "bar" matches no handle. | ASSUMPTION (engineer, 2026-12-18) |
| FR-032 | A place found on Google Maps that gets no Instagram profile from its website searches Instagram for "<name> <city> instagram" with its English name (BR-016), reading 5 results from instagram.com. A result counts when it is a profile and its profile name, such as "Picalagartos", matches one of the place's names or Google's name for it, as BR-021 compares names, or when its handle, such as "picalagartosmad", matches one of them, as BR-022 compares handles. The place gets the profile only when exactly one distinct profile counts, so the same profile twice counts once; otherwise no link (BR-009). When no profile counts, and the place has a name its pages use that is shorter than its English name and has at least 4 letters or digits, it searches once more with the shortest such name. A search with two counting profiles ends the lookup with no link. Links to posts, reels and the explore page are not profiles. | ASSUMPTION (engineer, 2026-12-18) |
| AC-057 | BR-021, BR-009: **Given** Picalagartos, grouped from the page names "Picalagartos Sky Bar", "Picalagartos" and "Picalagartos Restaurant & Azotea Bar", and Google's top result "Picalagartos · Restaurant & Azotea Bar" **when** its links are looked up **then** it gets that entry's Maps link and photos. **Given** a Google name that matches none of the place's names **then** the place gets no Maps link. | ASSUMPTION (engineer, 2026-12-18) |
| AC-058 | BR-022: **Given** a place's website linking to `instagram.com/azoteagrupo` and `instagram.com/picalagartosmad` **when** its Instagram link is looked up **then** it gets `instagram.com/picalagartosmad`. **Given** a website linking to `azoteagrupo` and `azoteadelcirculo` only **then** the website gives no profile. **Given** a website linking to two profiles that both match **then** it gives none. | ASSUMPTION (engineer, 2026-12-18) |
| AC-059 | FR-032, BR-009: **Given** Picalagartos, whose website gives no profile of its own **when** the guide is created **then** it links to `https://www.instagram.com/picalagartosmad/`, found by the second search, "Picalagartos Madrid instagram", after "Picalagartos Sky Bar Madrid instagram" gave no counting profile; the profile name "Picalagartos" matches though the handle differs from "Picalagartos Sky Bar". **Given** a search with two different profiles that count, or none after every search **then** the place shows no Instagram link, and two counting profiles are not followed by another search. **Given** the same profile twice in a search **then** it counts once and the place gets it. | ASSUMPTION (engineer, 2026-12-18) |
| A-051 | The Madrid guide of 2026-12-17 showed Picalagartos Sky Bar with no links. In the cache, Google's top result was "Picalagartos · Restaurant & Azotea Bar", open. The name check rejected it, because neither name contains the other, though 3 pages called it "Picalagartos" and 1 page called it "Picalagartos Restaurant & Azotea Bar". Its website links to two group profiles, azoteagrupo and azoteadelcirculo, and picalagartosmad is on no page the agent read. Tavily's text kept no Picalagartos links, and only 59 Instagram links in the whole search cache. So places match on every name their pages use (BR-021), a website with several profiles may still give one (BR-022), and a place with no profile searches Instagram (FR-032). The Madrid guide had 70 Maps links and 32 Instagram links, so the search costs about 40 to 60 more Tavily searches on a city's first run, kept for 30 days. A fan account named like the place can still be chosen when it is the only match. A probe of 2026-12-18 found that a profile result has a title such as "Picalagartos (@picalagartosmad)", that "<English name> <city> instagram" found the profile of 5 of 7 places but not for "Picalagartos Sky Bar", and that the short name found it. | ASSUMPTION (engineer, 2026-12-18) |

## Decisions
- New: [ADR-0015: Use Tavily and Google Places, and find Instagram profiles from the website, then from an Instagram search](../../adr/0015-instagram-from-website-then-search.md). It supersedes ADR-0003.
- Relied on:
  - [ADR-0001: Build the guide with a fixed research pipeline](../../adr/0001-fixed-research-pipeline.md): the new matching is code inside the places step. No Claude call is added (3A).
  - [ADR-0006: Cache the services' answers on disk](../../adr/0006-cache-service-answers-on-disk.md): S01 and S02 change no key. S03's Instagram searches are cached for 30 days under a new kind, `instagram`, like other Tavily searches.
- Engineering choices, named in task scopes:
  - `Item.other_names`, filled by `rank.py` from every mention's names (S01).
  - `places.handle_matches()` is shared by S02 and S03, and a website's profiles are memoized per website, not per answer, because the choice now depends on the place's names (S02).
  - `search.instagram_results()` returns each result's URL and title, and `places.profile_name()` reads the profile name from the title, the text before " (@" (S03).
  - `places.short_name()` picks the shortest name for the second search, and `searched_profile` counts distinct handles (S03).

## Tasks
### S01: Match a place on Google by any name its pages use
- **Status:** `DONE`
- **Measured:** Madrid (Maps entry links, no `maps/contrib`): 67 on `main`, 75 on the branch, 8 gained: Museo Nacional del Prado, Restaurante San Mamés, Rastro de Madrid, Picalagartos, Casa Amadeo de los Caracoles, Thyssen-Bornemisza National Museum, Churrería Chocolateria 1902, Catedral de la Almudena. Instagram links 28 to 31, from the newly matched places' websites. The `main` build was 0 Google asked (cache of 2026-12-17); the branch build asked 15 Google and 1 Tavily, for the new places' photos. Amsterdam evals: 46 passed (1 run), 2 min 26 s. The `.cache` grew by 135 files, all `places` and `place-photos` (refreshed Google answers, 7 days); no Claude or Tavily file was added.
- **Covers:** BR-021, BR-009, BR-017, AC-057
- **Depends on:** the spec amendment from `/codehelm:specify` merged (`main` at `248be9a` or later)
- **Branch:** `fix/0010-city-travel-guide-s01-match-every-name`
- **Scope:** `places.find_place` compares Google's name with the item's English and local names only, and the item keeps only its group's names, so "Picalagartos Sky Bar" rejects "Picalagartos · Restaurant & Azotea Bar" (A-051).
  - **`city_explorer/guide.py`:** `Item` gets `other_names: list[str]`, defaulting to empty, commented as "every other name its pages use, for matching links (BR-021)".
  - **`city_explorer/rank.py`, `rank_items`:**
    - A new `names: dict[str, set[str]]` collects each mention's `english_name` and `local_name` under its group key, in the recommendations loop next to `mentions`.
    - Each `Item` built gets `other_names`: those names, sorted, without the item's shown English and local names.
    - The docstring says so.
  - **`city_explorer/places.py`:** `names_match` checks `item.other_names` too. `names_equal` doesn't change, so dishes and gifts still need an exact match (BR-014). The module docstring cites BR-021.
  - **`city_explorer/food.py`:** doesn't change. A restaurant gets its links in `research_section` before `food.py` copies them.
  - **Unit tests:**
    - `tests/unit/test_rank.py`: new `test_an_item_keeps_every_name_its_pages_use`, with grouped names.
    - `tests/unit/test_places.py`: new `test_a_place_matches_google_by_another_name_its_pages_use` (AC-057, Picalagartos). New `test_other_names_that_do_not_match_give_no_link` (AC-057).
  - **Docs:** `docs/how-it-works.md`, the links list: Google's name may match any name the place's pages use.
- **Extra checks:**
  1. **Madrid, free:** with the cache full, build `uv run city-explorer "Madrid, Spain"` on `main` and on the branch. A throwaway script, kept out of the repo, counts each PDF's Maps entry links, excluding the photographers' `maps/contrib` links. It also lists the items that gained a link. Record both counts and the list in Measured. Picalagartos must gain its link. Build on `main` first, so that expired Google answers are refreshed before the branch build replays them.
  2. **Amsterdam:** the Amsterdam check under Test commands.
- **Commit:** `fix: match a place on Google by any name its pages use`

### S02: Take the place's own profile from a website with several
- **Status:** `DONE`
- **Measured:** Amsterdam evals: 46 passed (1 run), 1 min 38 s. The `.cache` grew by 3 files, all `place-photos` (refreshed Google photos); no Claude or Tavily file was added.
- **Covers:** BR-022, BR-009, AC-058
- **Depends on:** S01
- **Branch:** `fix/0010-city-travel-guide-s02-profile-from-several`
- **Scope:** a website that links to two profiles gives no link today (`places.find_instagram_url`), even when one of them is clearly the place's.
  - **`city_explorer/places.py`:**
    - New `handle_matches(handle, names) -> bool`, the BR-022 rule: letters and digits only, through `normalize` with spaces removed; containment either way; 4 characters at least.
    - `instagram_links` becomes `website_profiles: dict[str, set[str]]`, a website's profiles memoized per website. `find_instagram_url` becomes `find_website_profiles(website) -> set[str]`, with the same fetch and failure rules.
    - `instagram_url(website, names)`: one profile gives it, as before. Several give the one that matches, when exactly one does. Otherwise "".
    - `open_places` passes the item's English, local and other names, and Google's `displayName`.
    - `forget_answers` and the docstrings are updated.
  - **Unit tests** (`tests/unit/test_places.py`):
    - `test_a_site_linking_to_two_profiles_gets_no_link` keeps two profiles that don't match.
    - New `test_a_site_linking_to_a_group_and_the_place_gets_the_place` (AC-058).
    - New `test_two_matching_profiles_give_no_link` (AC-058).
    - New parametrized `test_handle_matches` cases: `picalagartosmad` against "Picalagartos" matches; `azoteagrupo` against "Picalagartos Sky Bar" doesn't; a name shorter than 4 characters doesn't; accents, dots and underscores are ignored.
  - **Docs:** `docs/how-it-works.md`, the Instagram bullet: a site with several profiles gives the one named like the place.
- **Extra checks:** the Amsterdam check under Test commands.
- **Commit:** `fix: take the place's own profile from a website with several`

### S03: Search Instagram for a place's profile
- **Status:** `DONE`
- **Measured (build):** with the cache full, Madrid and Amsterdam built on this branch with the Instagram search off, then on. The search cost 75 new `instagram` cache files for both cities, so about 37 Tavily searches per city, fewer than the 40 to 60 expected. `NO_CACHE` and the audit totals are not remeasured here. Instagram links: Madrid 32 to 50 (+18), Amsterdam 44 to 54 (+10); none lost. `evals/test_links.py`: 1 passed (1 run), Picalagartos gets `picalagartosmad`. Not run this time: the full `evals` suite and the Amsterdam check on a fresh cache.
- **Added links, for the engineer to check by eye:**
  - Madrid: bar.sanmames, barpostas, borda_berri, casalucio, centrocentrocibeles, chocosangines, confiterialaideal, granviademadrid, hotelepichueca, hotelsabatini, laardosamalasana, losrotosmadrid, museoprado, pastelerialamallorquina, picalagartosmad, rastro_madrid, restaurantecasajorge, salaelsol.
  - Amsterdam: amsterdamredlightdistricttour, bitterzoet, cafedetuin, damsquaresouvenirs, foam_amsterdam, heyamsterdamnoord, maloemelo, thejordaancollection, tulip_more614, vondelpark_amsterdam. The least sure are damsquaresouvenirs, tulip_more614, heyamsterdamnoord and vondelpark_amsterdam, which may be fan or shop accounts.
- **Measured:** the probe of 2026-12-18, about 25 Tavily searches limited to instagram.com, 5 results each, all with `url` and `title`:
  - A profile result has a URL such as `instagram.com/picalagartosmad?hl=en` and a title such as "Picalagartos (@picalagartosmad)", or "Picalagartos (@picalagartosmad) • Instagram photos and videos". Posts, reels and tags come as `/p/`, `/reel/` and `/popular/` links, with other titles. A title can use fancy Unicode letters before the " (@", such as for `picalagartossevilla`.
  - "<English name> Madrid instagram" returned the profile for Museo del Prado (`museoprado`), Chocolatería San Ginés (`chocosangines`), Teatro Real (`teatro_real`), Casa Lucio (`casalucio`) and Mercado de San Miguel (`mercadosanmiguel`). It returned none for "Picalagartos Sky Bar Madrid instagram" and for Sobrino de Botín.
  - "Picalagartos Madrid instagram" and "Picalagartos Madrid" returned `picalagartosmad`. "Picalagartos instagram", with no city, returned none, and "Picalagartos" alone returned only `picalagartossevilla`.
  - "Mercado de San Miguel instagram", with no city, returned 5 profiles, 3 of them in other countries. "Mercado San Miguel Madrid instagram" returned `mercadosanmiguel` twice, as `MERCADOSANMIGUEL` and `mercadosanmiguel`.
  - A `site:instagram.com` query with no domain limit returned the same results as the domain limit.
- **Covers:** FR-032, BR-009, BR-016, NFR-002, AC-059
- **Depends on:** S02
- **Branch:** `feat/0010-city-travel-guide-s03-search-instagram`
- **Scope:** a place whose website gives no profile has no Instagram link today, though Instagram may hold its own profile under another handle (A-051).
  - **The probe is done** (Measured): results carry `url` and `title`, and a profile's title holds its profile name before " (@". The query form matters, so the search below has a second step.
  - **`city_explorer/search.py`:** new `instagram_results(query) -> list[dict]`. It runs a Tavily search with `include_domains=["instagram.com"]` and 5 results, with no raw content, and returns each result's `url` and `title`. It is cached as kind `instagram` for 30 days (ADR-0006). Tavily finding nothing gives `[]`.
  - **`city_explorer/places.py`:**
    - New `profile_name(title) -> str`: the text before " (@", or "" when the title doesn't have one.
    - New `short_name(item) -> str`: the shortest of the item's English name, local name and other names that has at least 4 letters or digits and is shorter than its English name, or "" when none is.
    - New `searched_profile(item, google_name, city) -> str`. It searches `"<english name> <city.search_name> instagram"` (BR-016) and keeps the results whose URL is a profile (`instagram_profiles`). Each result counts when `profile_name` matches a name as `names_match` compares names, or its handle matches by `handle_matches`. Counting is by distinct handle in lower case, so one profile shown twice counts once.
      - Exactly one counting profile gives its URL.
      - Two or more give "", with no second search.
      - None counting gives a second search with `short_name(item)` in place of the English name, when it isn't "". It follows the same rules, and gives "" when it finds none.
    - `open_places` calls it only for a place found on Google whose website gave no profile. A Tavily error is printed with `say` and leaves the item without a link.
    - The module docstring cites FR-032 and ADR-0015, instead of ADR-0003.
    - Titles are compared only in code and never go into a prompt (NFR-002).
  - **Tests:**
    - `tests/conftest.py`: a new autouse fixture stubs `places.instagram_results` to return `[]`, so no test calls Tavily.
    - `tests/unit/test_search.py`: the query, domain, result count and cache kind.
    - `tests/unit/test_places.py`:
      - New `test_a_profile_found_by_its_profile_name_is_linked` (AC-059, "Picalagartos (@picalagartosmad) • Instagram photos and videos").
      - New `test_a_profile_found_by_its_handle_is_linked`.
      - New `test_a_second_search_with_the_shortest_name_finds_the_profile` (AC-059): the stub answers "Picalagartos Madrid instagram" only, and the search for "Picalagartos Sky Bar Madrid instagram" must come first.
      - New `test_two_counting_profiles_give_no_link_and_no_second_search` (AC-059).
      - New `test_the_same_profile_twice_counts_once` (AC-059, `MERCADOSANMIGUEL` and `mercadosanmiguel`).
      - New `test_no_counting_result_gives_no_link` (AC-059), after both searches.
      - New parametrized `test_short_name` cases: a shorter other name is chosen; a name under 4 characters is not; no shorter name gives "".
      - New `test_a_website_profile_skips_the_search`.
      - New `test_a_place_not_on_google_is_not_searched`.
      - New `test_a_failed_instagram_search_keeps_the_item`.
      - New `test_profile_name` cases.
    - `tests/integration/test_cli_pdf.py`: `stub_services` stubs `places.instagram_results`, and one place gets its Instagram link from the search.
  - **Evals:** new `evals/test_links.py`, a fixed-input case with the real Google and Tavily. Picalagartos Sky Bar in Madrid, as an `Item` with the names of AC-057, goes through `open_places` and must get `https://www.instagram.com/picalagartosmad/` and a Maps link (AC-057, AC-059). That's 1 Google search and 2 Tavily searches per run: the English name's, then the short name's.
  - **Docs:**
    - `docs/how-it-works.md`, the Instagram bullet: the search, the second search with the shortest name, and the profile name or handle rule.
    - `docs/development.md`: the Evals costs, with the measured Tavily counts.
    - `README.md`, only where it describes how Instagram links are found.
- **Extra checks:**
  1. **Madrid and Amsterdam:** with the cache full, build both guides on `main`, then on the branch. Count each PDF's Instagram links, and count the new `instagram` cache files, which is the real search cost. List every Instagram link that the search added, as "Item → profile", in Measured, for the engineer to check by eye for fan accounts. Picalagartos must link to `picalagartosmad`.
- **Commit:** `feat: search Instagram for a place's profile`

## Risks
- A short page name such as "Picalagartos", or a profile name such as "Madrid", could match another place that contains it. Page names come only from pages Opus grouped as this item, Google's search is biased to the city, and "exactly one match" leaves out ties.
- A fan account named like the place can be the only match and get linked. S03 lists every added link for review. If many are wrong, revisit ADR-0015.
- Tavily may not index a small place's profile, or may change its title format. The place then keeps no link, which BR-009 allows. The handle rule still works without the title. Its results also depend on the query's wording, so a hit rate measured once may change.
- A sibling account, such as `picalagartossevilla` next to `picalagartosmad`, can match too. Two different matches give no link, so the place loses a correct link rather than getting a wrong one.
- Each new city costs about 40 to 60 more Tavily searches on its first run, and the audit about 120 to 195 more.
