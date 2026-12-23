<p align="center">
  <img src="docs/images/logo.svg" width="128" alt="City Explorer logo">
</p>

<h1 align="center">City Explorer</h1>

<p align="center"><strong>Type a city. Get a ranked PDF travel guide.</strong></p>

## What you get

Give it a city name in the terminal and it writes an English PDF travel guide:

- An opening titled with the city and its country, such as "Amsterdam,
  Netherlands", with the creation date, a short overview of the city and 3
  photos.
- Ten ranked sections: up to 20 attractions, 16 foods (the city's sweets
  included), 10 places to eat (restaurants, cafés and breakfast places), 10
  museums, 8 gifts to buy, 8 sunset spots, 10 bars, parties, concerts and
  festivals, 6 neighborhoods, 4 soccer stadiums and 10 practical tips.
- A line of the sections with their item counts. Click one to jump to it.
- Under each section's heading, a short description of what it shows.
- A rank number on every item, starting at 1.
- 3 photos per item, from Google Maps and the web. The terminal lists any item
  with fewer. Tips have none.
- Links on each card, each its own chip with an icon: "Map" for a place's Google
  Maps entry, and, when the place's website or an Instagram search finds exactly
  one profile that is the place's own, "@handle".
  Each dish lists its top 3 restaurants, with the same chips.

## Example guide

<p align="center">
  <a href="docs/images/amsterdam-opening.jpg"><img src="docs/images/amsterdam-opening.jpg" width="8.5%" alt="The first page: an overview of Amsterdam and 3 photos"></a>
  <a href="docs/images/amsterdam-attractions.jpg"><img src="docs/images/amsterdam-attractions.jpg" width="8.5%" alt="The first page of touristic attractions"></a>
  <a href="docs/images/amsterdam-food.jpg"><img src="docs/images/amsterdam-food.jpg" width="8.5%" alt="The first page of food"></a>
  <a href="docs/images/amsterdam-places-to-eat.jpg"><img src="docs/images/amsterdam-places-to-eat.jpg" width="8.5%" alt="The first page of places to eat"></a>
  <a href="docs/images/amsterdam-museums.jpg"><img src="docs/images/amsterdam-museums.jpg" width="8.5%" alt="The first page of museums"></a>
  <a href="docs/images/amsterdam-gifts.jpg"><img src="docs/images/amsterdam-gifts.jpg" width="8.5%" alt="The first page of gifts to buy"></a>
  <a href="docs/images/amsterdam-sunset-spots.jpg"><img src="docs/images/amsterdam-sunset-spots.jpg" width="8.5%" alt="The first page of sunset spots"></a>
  <a href="docs/images/amsterdam-bars.jpg"><img src="docs/images/amsterdam-bars.jpg" width="8.5%" alt="The first page of bars, parties, concerts and festivals"></a>
  <a href="docs/images/amsterdam-neighborhoods.jpg"><img src="docs/images/amsterdam-neighborhoods.jpg" width="8.5%" alt="The first page of neighborhoods"></a>
  <a href="docs/images/amsterdam-stadiums.jpg"><img src="docs/images/amsterdam-stadiums.jpg" width="8.5%" alt="The first page of soccer stadiums"></a>
</p>
<p align="center">
  <sub>Example: pages of the Amsterdam guide of 23 December 2026. Click one to enlarge it.<br>
  Photos belong to the people and sites credited under them.</sub>
</p>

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

You can enter any city or town that travelers visit, however small. You can add
the country, state or region after a comma. If the name matches several cities,
the terminal lists them and asks you to pick one by number. When two cities of
one name are in the same country, the list shows the state or region, such as
"Portland, Maine, United States". If it matches no city, the terminal says so,
no PDF is created and the command exits with code 1.

While it researches, the terminal prints one line per search, such as
`Museums · Dutch · "beste musea in Amsterdam" · 10 websites read`.

To save time, the overview, the city photos and every section except
attractions are researched together, 4 at a time (`RESEARCH_WORKERS` in
`city_explorer/config.py`), and so are each dish's restaurant searches. Lines
from different sections may therefore interleave; each names its section and
language. Attractions run at the same time, outside those 4. Once ranked, they
wait for the other sections, because they leave out items shown elsewhere. If a
call is rate-limited, LangChain retries it; a section that still fails shows as
`(research failed)`.

The PDF is saved as `guides/<city>-<yyyy-mm-dd>.pdf`, for example
`guides/amsterdam-2026-12-07.pdf`. The terminal prints where it was saved and
lists the sections that are empty. If a section's research fails, for example
because a service is down, the terminal says so, the section stays empty with
its note, the rest of the guide is still written, and the list marks it as
`(research failed)`.

The run ends with its [run summary](docs/development.md#run-summary), the time
and service calls it took, then where its [log](docs/development.md#logs) was
saved, under `logs/`.

## How it works

- Each section is [searched in English and in the city's local
  language](docs/how-it-works.md#how-a-section-is-ranked).
- Claude Haiku reads every page and lists what it recommends or warns against.
- Claude Opus groups the names that mean the same item, and the pages'
  [rankings are combined](docs/how-it-works.md#how-a-section-is-ranked).
- Tourist traps and closed places are left out, and attractions don't repeat
  what other sections show.
- [Photos and links](docs/how-it-works.md#maps-links-and-photos) come from
  Google Maps and the web.

Answers are [cached on disk](docs/how-it-works.md#the-cache), so a second run
costs less and takes less time.

## Built with CodeHelm

This project was built with the [CodeHelm](https://github.com/mvibraim/codehelm)
plugin for Claude Code, in its specify → plan-tasks → implement → audit flow, with one
reviewed pull request per task. You can read the
[spec](docs/specs/0001-city-travel-guide.md), the [plans](docs/plans/) and the
[design decisions](docs/adr/).

## Docs

- [How it works](docs/how-it-works.md): the overview, photos and links, ranking
  and the cache.
- [Development](docs/development.md): tracing, logs, tests, evals with their
  costs, and checks.
- [Spec](docs/specs/0001-city-travel-guide.md): what the agent must do.
- [Plans](docs/plans/): the tasks it was built in.
- [ADRs](docs/adr/): why it is designed this way.

## License

[MIT](LICENSE)
