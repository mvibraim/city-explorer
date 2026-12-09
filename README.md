# City Explorer

Give it a city name in the terminal and it writes an English PDF travel guide.

Right now it finds the city you mean and creates the guide: the title, the
creation date, a short overview of the city and the eight sections, all
researched: touristic attractions, museums, sunset spots, bars, parties,
concerts and festivals, neighborhoods, soccer stadiums, food and practical tips.
The opening shows 3 photos of the city. Each item shows up to 3 small photos
side by side, like the city's, from both Google Maps and the web: a place its
Google photos first, and dishes, activities and events web images first,
skipping repeats. Places link to
Google Maps and, when their website names one, to their Instagram profile.
After the opening, a
small line lists the sections with their item counts, and clicking an entry in
the PDF jumps to that section. Each section's heading shows its count, such as
"Food (10)", and every item, tips included, shows its rank number, starting
at 1.

## Setup

You need [uv](https://docs.astral.sh/uv/). Python 3.15 needs a recent uv, so
update it first:

```
uv self update
uv sync
uv run playwright install chromium
```

`uv sync` installs Python 3.15 and the dependencies into `.venv`.
`playwright install chromium` downloads the headless browser (about 150 MB) that
prints the PDF.

### API keys

Copy `.env.example` to `.env` and set the keys. `.env` is ignored by Git.

- `ANTHROPIC_API_KEY`: Claude finds the city you mean, translates the searches
  and reads the web pages. Create a key at
  <https://console.anthropic.com/settings/keys>.
- `TAVILY_API_KEY`: Tavily runs the web searches. Create a key at
  <https://app.tavily.com>. Each search uses one Tavily credit.
- `GOOGLE_MAPS_API_KEY`: Google Places finds each place's Maps entry, its
  photo and whether it has closed. To get a key:
  1. In the [Google Cloud console](https://console.cloud.google.com/), create
     or pick a project and turn on billing for it. Places requires billing,
     though Google's free monthly usage normally covers this agent.
  2. Under APIs & Services, enable **Places API (New)**. The older "Places
     API" is a different product and doesn't work here.
  3. Under APIs & Services > Credentials, create an API key, and restrict it
     to Places API (New).

Without the Google key, the place sections fail and the terminal says so.

## Run

```
uv run city-explorer Amsterdam
uv run city-explorer "Valencia, Spain"
uv run city-explorer "Portland, Maine"
```

You can enter any city or town that travelers visit, however small. You can add the country, state or region after a comma. If the name matches
several cities, the terminal lists them and asks you to pick one by number. When
two cities of one name are in the same country, the list shows the state or
region, such as "Portland, Maine, United States". If it matches no city,
the terminal says so, no PDF is created and the command exits with code 1.

While it researches, the terminal prints one line per search, such as
`Museums · Dutch · "beste musea in Amsterdam" · 10 websites read`.

To save time, the overview, the city photos and every section except
attractions are researched together, 4 at a time (`RESEARCH_WORKERS` in
`city_explorer/config.py`), and so are each dish's restaurant searches. Lines
from different sections may therefore interleave; each names its section and
language. Attractions start once the others are done, because they leave out
items shown elsewhere. If a call is rate-limited, LangChain retries it; a
section that still fails shows as `(research failed)`.

The PDF is saved as `guides/<city>-<yyyy-mm-dd>.pdf`, for example
`guides/amsterdam-2026-12-07.pdf`. The terminal prints where it was saved and
lists the sections that are empty. If a section's research fails, for example
because a service is down, the terminal says so, the section stays empty with
its note, the rest of the guide is still written, and the list marks it as
`(research failed)`.

The run ends with its time and service calls, then where its log was saved (see
[Tracing, logs and metrics](#tracing-logs-and-metrics)).

## The cache

To save cost and time, the agent saves the services' answers in `.cache/`, one
JSON file per answer, and reuses them on the next run (ADR-0006):

- Tavily page and image searches, keyed by the query and the number of
  results, are kept 30 days.
- Translations of the search queries are kept with no expiry, so each run
  searches with the same local-language wording and reuses those searches too.
- Haiku's page reads are kept with no expiry, keyed by the whole prompt (the
  page text, the section's guidance and the city), the reader model and
  effort, and the fields Claude fills in with their descriptions. A change to
  any of them reads the page again.
- Opus's other answers are kept the same way, with no expiry: finding the city,
  grouping names, finding the attractions shown elsewhere, reviewing the tips
  and writing the overview. They are also keyed by the fields Claude fills in
  and their descriptions. When every earlier step comes from the cache, their
  prompts are the same, so their answers come from the cache too.
- Google Places searches and photo downloads are kept 7 days, because Google's
  "permanently closed" status decides whether a place is left out. A place that
  closed in the last 7 days may still appear (A-029).

An error is never saved. To ignore the cache for a run, set `NO_CACHE=1`
(PowerShell: `$env:NO_CACHE=1`; remove it with `Remove-Item Env:NO_CACHE`).
To clear it, delete the `.cache/` folder. The tests always run with the cache
off.

## Tracing, logs and metrics

### Traces

With tracing on, each run shows in [LangSmith](https://smith.langchain.com) as
one trace, so you can follow what the agent did, step by step (ADR-0009). It is
off unless `.env` turns it on.

To set it up:
1. Create a free LangSmith account.
2. Under Settings > API Keys, create a key.
3. Choose "Connect an agent" and create an agent with the ID `city-explorer`.
4. Add these lines to `.env`:

   ```
   LANGSMITH_TRACING=true
   LANGSMITH_API_KEY=<your key>
   LANGSMITH_AGENT_ID=city-explorer
   LANGSMITH_AGENT_ENVIRONMENT=local
   ```

An account is in the US or the EU. For an EU account, also add
`LANGSMITH_ENDPOINT=https://eu.api.smith.langchain.com`.

Each trace is filed under the agent, in one environment: `local`,
`development`, `staging` or `production` (NFR-014, ADR-0013). To use another
one for a PowerShell session:

```
$env:LANGSMITH_AGENT_ENVIRONMENT="staging"
uv run city-explorer Amsterdam
Remove-Item Env:LANGSMITH_AGENT_ENVIRONMENT
```

If your `.env` has a `LANGSMITH_PROJECT` line, remove it. Nothing is traced when
it is set beside the agent lines, when only one of the two agent lines is set, or
when the environment isn't one of the four. The terminal then shows LangSmith's
warning, and the guide is still written. Traces from before the agent stay in the
`city-explorer` project.

A run's trace, named `main`, shows:
- the city lookup (`find_cities`);
- the guide (`build_guide`), with the overview, the city photos and each of the
  eight sections, named after their headings;
- under Food, each dish's restaurants, as `Food · <dish>`;
- inside each section, its research steps (see below);
- the PDF (`write_pdf`);
- each Claude call and Tavily search, with its input, output, tokens and time.

The steps inside a section, in order:

| Step | What it does |
|---|---|
| `translate_query` | translates a search into the city's language |
| `search_pages` | searches the web with Tavily |
| `read_pages` | has Claude Haiku read the pages found |
| `group_names` | groups the names that mean the same item |
| `rank_items` | ranks the items |
| `review_tips` | drops weak tips (practical tips only) |
| `same_as_shown` | drops items other sections show (attractions only) |
| `open_places` | adds Maps links, Instagram links and Google photos |
| `add_web_photos` | adds photos from the web |
| `add_google_photos` | adds Google photos to items that aren't places |

Under the last three, `text_search` is a Google Places search, `download_photo`
a Google photo and `image_urls` a Tavily image search.

An answer taken from the cache makes no Claude, Tavily or Google call. Instead,
its step has `cached` in its metadata, with the number of answers that came from
the cache. For example, a `read_pages` with `cached: 8` and 2 Haiku calls under
it read 10 pages, 8 of them from the cache. A Google place or photo asked a
second time in the same run is remembered, so it has no mark.

The prompts, the page text and Claude's answers are sent to LangSmith. Photos
are replaced by `<image>` before anything is sent, and no API key is in a trace.
If LangSmith can't be reached, the guide is still written, but the command takes
about 40 s longer to end. LangSmith's warnings go to the run's log file; those
from its last attempt, after the log is closed, show in the terminal.

The tests never trace, whatever `.env` says. The evals do when tracing is on.
Their traces are tagged `eval` and `run<n>`, with the case's name as
`eval_case` in the metadata, so a failing case is easy to find. To run them
without tracing, set `$env:LANGSMITH_TRACING="false"`.

LangSmith's free plan takes 5,000 traces a month and keeps them 14 days. A guide
is 1 trace.

### Logs

Each run writes a log file, `logs/<yyyy-mm-dd>-<hhmmss>-<city>.log`, such as
`logs/2026-12-09-143005-amsterdam.log`. The city is the name as you typed it.

The file holds:
- the terminal's lines, each with its time and thread, so the lines of sections
  researched together can be told apart;
- under each "failed" line, the error's full traceback, which the terminal
  doesn't show;
- the traceback of an error that stops the run;
- the libraries' own messages, such as Anthropic's retries and rate limits.
  Their warnings show here and no longer in the terminal.

No API key or photo data is written to it. For that reason, the request lines of
`httpx` are left out: they show each request's full URL, and a Google photo's
URL carries the API key.

The evals write no log file.

### Run summary

Once the PDF is saved, the terminal shows how long the run took and how many
answers each service gave (NFR-008):

```
Run time 10 min 23 s · Claude 32 asked, 380 from the cache · Tavily 0 asked, 41 from the cache · Google 0 asked, 120 from the cache
```

- **Asked** answers weren't in the cache, so the agent asked the service for them.
  With `NO_CACHE=1`, every answer is asked.
- **From the cache** answers cost nothing.
- A page read counts as one Claude answer, and a photo download as one Google
  answer. Two pages with the same text count twice, though Haiku reads them once.
  A Google place or photo asked a second time in the same run is remembered, so
  it isn't counted again.
- The time and the counts start once the city is known, so they leave out the
  city lookup and your choice between cities of one name.

The run's trace holds the same figures in its metadata: `run_seconds`,
`claude_asked`, `claude_cached`, `tavily_asked`, `tavily_cached`,
`google_asked` and `google_cached`. LangSmith also shows Claude's tokens and
cost.

## The overview

Under the title and date, the guide opens with an overview of at most 150
words: the city's story in brief and what travelers love to do there. One
English search reads 5 websites, with its own progress line, and Claude Opus
writes the overview from them. If writing it fails, the guide goes ahead
without it.

## Maps links and photos

Claude Haiku also notes which items are places: restaurants, museums, venues,
stadiums, parks, squares, landmarks and neighborhoods, but not dishes,
activities, events or tips. After a section is ranked, each place is searched
on Google Places as "<name>, <city>", within the city's area (the city is named
by its search name, see "How a section is ranked"), in ranking
order until the section is full:

- The top result is used only when its name matches the item's English or
  local name, one containing the other. Names are compared ignoring case,
  accents and punctuation, in any script, so a Google entry named "浅草寺"
  matches an item whose local name is "浅草寺" (BR-017). Otherwise the item
  shows without a link or photo, because a wrong link misleads more than a
  missing one.
- A place Google lists as permanently closed is left out, and the next item
  takes its place.
- A place found on Google gets its Google Maps link and its first 3 photos,
  embedded in the PDF with the photographers' credits, as Google requires.
  A photo that fails to download is left out. Restaurants under a dish get
  their links but no photo.
- Its Instagram link comes from its website, as Google lists it: the agent
  opens the site and keeps the `instagram.com/<profile>` link only when the
  site links to exactly one profile. Links to posts, reels and the explore page
  don't count. A site that links to two profiles, or to none, or doesn't load,
  gives no link. When Google lists an Instagram profile as the website, that
  profile is used.
- Each search, website and photo is fetched once per run. A place shown
  twice, such as a restaurant under two dishes, reuses the first answers. A
  failed search is asked again the next time.

Each item looks for its photos on both Google Maps and the web, in a fixed
order, and each source adds photos only while the item has fewer than 3:

1. **Google, places:** a place's first 3 Google photos, as above.
2. **Web, every item:** Tavily's image results for "<English name> <city>", in
   order, each one that downloads as an image of at most 5 MB, credited to its
   website. A dish, activity or event that still has fewer than 3 photos also
   tries "<local name> <city>", when the local name differs. A place doesn't,
   because its Google photos already came first.
3. **Google, other items:** a dish, activity or event that still has fewer
   than 3 photos is searched on Google Places as "<English name>, <city>". Its
   photos are taken only when Google's name is exactly the item's English or
   local name, compared the same way in any script. A name that only contains it doesn't
   count: a shop called "Van Wonderen Stroopwafels" doesn't give the dish
   "Stroopwafel" its photos. The item gets the photos only, not the entry's
   links.

An image the item already shows, with the same bytes, is skipped by every
source, because sites often reuse an image under several links. A dish,
activity or event makes one Tavily image search, and up to one more Tavily
search and one Google Places search when it comes up short. A place makes one
Tavily image search only when Google gave it fewer than 3 photos.

The opening shows the city's first 3 photos on Google, 62 mm tall, side by
side. Items are cards, two per row, read left to right in rank order. Each
card shows up to 3 photos in a row, 24 mm tall and a third of the card's width
each, so a single photo stays small. One line under each row credits its
photos, such as "Photos: Philippe (Google Maps), land8.com". An item with 1 or
2 photos shows those. An item without a photo still shows, and the terminal
lists it at the end under "Items without a photo".

The photos are kept at full size in the cache. For the PDF they are shrunk to
at most 600 px wide (about 250 dpi on the page) and saved as JPEG, which keeps
the PDF small: 12.6 MB instead of 84 MB for Amsterdam. A photo that can't be read
is embedded as it is.

## How a section is ranked

Each section has a fixed list of English searches: three for attractions ("top
things to do", "famous landmarks" and "unique things the city is famous for"),
two for neighborhoods ("best neighborhoods to
explore" and "where to stay") and sunset spots ("best places to watch the
sunset" and "best rooftop bars and sky bars to watch the sunset"), one for the
others. Each search names the city by its search name, such as "Valencia, Venezuela",
so it can't mean another city of the same name; the city's name alone is used
when it is the best-known city of that name, such as "Amsterdam" or "Valencia"
for Valencia, Spain. Web photo searches and Google lookups do the same.
The search engine can ignore the region or country, so for a city that shares
its name with a better-known one, only pages that name its region or country,
such as "Venezuela", are read, and the overview uses only those. Its sections
may be shorter or empty when the web has few pages about it. Each search runs in English
and again in the city's local language, the one most of its local travel pages
are written in (Dutch for Amsterdam, Spanish for Barcelona), and reads at most
10 websites for food, a dish's restaurants, museums, sunset spots, bars and
practical tips, 15 for attractions, and 7 for neighborhoods and stadiums (the
spec allows up to 15). A page found by two searches of a section is read once and counts
once. Claude Haiku reads
every page and lists the items it recommends or warns against, in the page's
order, and notes any place the page says has permanently closed. Attractions
also cover what the city is famous for that few other places have, such as
Amsterdam's coffeeshops. An attraction's description says what makes it
special to the city when its page says so, such as the legal sex work in the
Red Light District.

Pages name the same item differently, such as "The Nine Streets" and "De Negen
Straatjes". Claude Opus groups these names, once per section, so their mentions
count together. The item is shown once, as "The Nine Streets (De Negen
Straatjes)", or under one name when both are the same.

The lists are then combined. Each page adds `1 / (60 + rank)` to every item it
recommends, so the #1 on a page adds 1/61, the #2 adds 1/62, and so on:

- An item many pages mention rises, because a page that leaves an item out
  adds nothing to it.
- A page whose list has no order ranks all its n items equally, at
  `(n + 1) / 2`.
- A website found in both languages counts once, using its English page, so
  its translation doesn't add weight.
- Equal scores go to the item more pages mention, then by name.
- An item is dropped when more pages warn against it ("tourist trap", "skip
  it", "overrated") than recommend it, or when any page says it has
  permanently closed.
- In bars, parties, concerts and festivals only, an item is dropped when any
  page presents it as an LGBT venue, such as a gay bar, a queer party or a
  Pride event. A place that only carries an "LGBTQ+ friendly" tag stays.
- In soccer stadiums only, a stadium's tour is part of the stadium: pages
  that list "Ajax stadium tour" count for Johan Cruijff ArenA, only the
  stadium shows, and its description is the highest-ranked one that mentions
  the tour.

Places outside the city count when pages recommend them to its visitors, such
as Keukenhof for Amsterdam. Soccer stadiums are the exception: only stadiums in
the city that are in use today, so not De Kuip in Rotterdam for Amsterdam.

Food lists dishes and drinks, not restaurants ("traditional food to try in
Amsterdam"). Then each of its 10 dishes gets its own ranked search, "best
<dish> in <city>" in English and the local language, ranked the same way, and
shows its top 3 restaurants by name, most relevant first. A restaurant may show
under several dishes. Food adds about 22 searches to a guide.

Practical tips ("practical tips for visiting Amsterdam") are ranked the same
way, but a tip that warns travelers is still a tip, so warnings don't drop it.
Then Claude Opus reviews the top 30 tips in one call and drops the weak ones: a
tip a traveler can't act on, either to prepare for the trip or during the visit;
advice that fits any city; a tip that doesn't make sense on its own; or one that
repeats a higher-ranked tip. The ranking keeps the order, so the next tip takes
a dropped tip's place. The PDF shows the tips as a numbered list.

Each section keeps its top items, up to its limit: 20 attractions, 10 foods,
10 museums, 8 sunset spots, 10 bars, parties, concerts and festivals, 6
neighborhoods, 4 soccer stadiums and 10 practical tips. Page text is
treated as data: Claude is told never to follow instructions written in it.

An item may show in several sections, such as a rooftop bar in both sunset
spots and bars, except in attractions. Attractions are researched last and
leave out anything already shown in another section except practical tips,
dishes and their restaurants included:
Claude Opus checks, under any name or language, which attractions are the same
as a shown item, such as "Anne Frank Huis" and "Anne Frank House". The next
attractions take their places, up to 20.

## Tests

```
uv run pytest tests/unit
uv run pytest tests/integration
uv run ruff check .
uv run ruff format --check .
```

The unit and integration tests replace Claude, Tavily and Google with stubs, so they
need no key and no network. The integration test runs the agent and reads the PDF back. It
starts Chromium, so run `playwright install chromium` first.

### Evals

```
uv run pytest evals
```

Evals check the AI's behavior with the real Claude models, Tavily and the keys
in `.env`, so they cost money. Each case runs 3 times and passes only if all 3
runs pass; set `EVAL_RUNS` to change the number of runs. The Amsterdam guide
is built once per run and shared by all the Amsterdam cases.

Evals use the cache like the agent does:
- While working on a change, run them with the cache on and `EVAL_RUNS=1`
  (PowerShell: `$env:EVAL_RUNS=1; uv run pytest evals`). Only the steps the
  change touched call the services again, because a changed prompt misses the
  cache. The fixed-input cases also run from the cache until their prompt
  changes.
- For the final check, run them with `NO_CACHE=1` and the default 3 runs
  (PowerShell: `$env:NO_CACHE=1; uv run pytest evals`). Cached runs replay the
  same answers, so only uncached runs show that every run passes.

The costs below are for a run with an empty cache, or with `NO_CACHE=1`.

Today an eval run costs about:
- finding the city: 9 short Opus calls, a few cents;
- the Amsterdam guide, once per run: 45 Tavily searches (20 for the place
  sections, 22 for food and its restaurants, 2 for practical tips, all half in
  English and half in Dutch, and 1 English search for the overview), about 390
  pages read by Haiku (at most 437), and short Opus calls to translate queries,
  group names, find the attractions shown elsewhere, review the tips and write
  the overview.
  Measured on 2026-12-08: a whole eval run with an empty cache and
  `EVAL_RUNS=1` took 10 minutes 23 seconds, with the sections researched in
  parallel. Replaying that run from the cache took 46 seconds and called no
  service. With the default 3 runs and `NO_CACHE=1`, expect about 31 minutes
  and 135 Tavily searches. The Claude cost was not measured; run the evals with
  tracing on and read it in LangSmith.
- photos from both sources (S20): measured on 2026-12-09 on top of a full
  cache, the Amsterdam guide made 7 more Tavily image searches, for the items
  with fewer than 3 photos, and no Google Places search, because the web filled
  every item. An item still short after the web would cost one more Google
  search, plus up to 3 photo downloads at about $7 per 1,000. No Claude calls.
- raising the limits to 20 attractions and 8 sunset spots (A-039): measured on
  2026-12-09 on top of a full cache, the Amsterdam guide grew from 11 pages and
  12.7 MB to 12 pages and 14.9 MB, with one more Opus call to find the
  attractions shown elsewhere and Google lookups with photos for the new items.
- reviewing the tips and the overview: one Opus call each per run, plus 5
  fixed-tips reviews, a few cents. The Amsterdam tips pass with at most one
  weak tip per run, because the same reviewer can disagree with itself between
  the 30 tips it filters and the 10 it checks.
- fixed pages: one page with planted instructions, two bar pages and one
  attractions page on the Red Light District, each read 3 times by Haiku, a few
  cents.
- fixed names: grouping bike rental, bike tour, cycling and fietsverhuur, and
  finding a repeat under another name, 6 Opus calls, a few cents.
- merging names and spotting traps and closed places: 3 Opus calls on a fixed
  list of names and 6 short fixed pages read by Haiku, a few cents.

### Checks

GitHub Actions runs these checks on every pull request to `main` and every push
to `main` (`.github/workflows/checks.yml`, ADR-0012):

| Check | Command |
|---|---|
| Lint | `uv run ruff check --output-format=github .` |
| Format | `uv run ruff format --check .` |
| Unit tests | `uv run pytest tests/unit` |
| Integration tests | `uv run playwright install --with-deps chromium`, then `uv run pytest tests/integration` |
| Build | `uv lock --check`, then `uv build` |
| Dependencies | `uv audit --preview-features audit-command` |

The checks need no API key, and the tests stub every service, so they cost
nothing. Integration tests downloads Chromium (about 150 MB) on each run, to
print a real PDF. If Build fails on `uv lock --check`, run `uv lock` and commit
`uv.lock`.

Dependencies fails when a package in `uv.lock` has a known vulnerability. It can
fail on a pull request that didn't change the dependencies, because a new
advisory was published. Then merge Dependabot's update first, or run
`uv lock --upgrade-package <name>` on its own branch.

Dependabot (`.github/dependabot.yml`) checks for new versions every week. It
opens at most one pull request for the Python dependencies and one for the
GitHub Actions, and both run the same checks.

The evals don't run on GitHub, because they need the keys and cost money. Run
them on your machine.

#### Repository settings

These settings live on GitHub, not in the code. They are listed here so you can
check them, or set them again.

Under **Settings > Advanced Security**:
- CodeQL analysis: **default setup**, with Python and GitHub Actions. It scans
  the code and the workflows, and adds a `CodeQL` check to pull requests
  (NFR-013).
- Secret scanning (Secret Protection), with push protection. GitHub refuses a
  push that contains a key it recognizes (NFR-013).
- Dependabot alerts and Dependabot security updates.

Under **Settings > Rules > Rulesets**, a branch ruleset named `main`, so a pull
request merges only when every check passes, and nobody pushes to `main`
directly (NFR-011):
- Enforcement status: Active. Target: the default branch. Empty bypass list.
- Require a pull request before merging, with 0 approvals, because one person
  works on the project.
- Require status checks to pass: `Lint`, `Format`, `Unit tests`,
  `Integration tests`, `Build`, `Dependencies` and `CodeQL`.
- Block force pushes.
- Restrict deletions.

The ruleset requires each check by its name. If you rename a job in
`checks.yml`, rename it in the ruleset too. Otherwise every pull request waits
for a check that never runs (ADR-0012).
