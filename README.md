# City Explorer

Give it a city name in the terminal and it writes an English PDF travel guide.

Right now it finds the city you mean and creates the guide: the title, the
creation date and the eight sections. Only the museums section is researched so
far; the other sections are still empty.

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

## Run

```
uv run city-explorer Amsterdam
uv run city-explorer "Valencia, Spain"
```

You can add the country after a comma. If the name matches several cities, the
terminal lists them and asks you to pick one by number. If it matches no city,
the terminal says so, no PDF is created and the command exits with code 1.

While it researches, the terminal prints one line per search, such as
`Museums · Dutch · "beste musea in Amsterdam" · 15 websites read`.

The PDF is saved as `guides/<city>-<yyyy-mm-dd>.pdf`, for example
`guides/amsterdam-2026-12-07.pdf`. The terminal prints where it was saved and
lists the sections that are empty.

## How a section is ranked

Each section is searched twice: in English, and in the city's main language
(Dutch for Amsterdam). Each search reads at most 15 websites. Claude Haiku reads
every page and lists the items it recommends or warns against, in the page's
order, and notes any place the page says has permanently closed.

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

The section keeps its top items, up to its limit (10 museums). Page text is
treated as data: Claude is told never to follow instructions written in it.

## Tests

```
uv run pytest tests/unit
uv run pytest tests/integration
uv run ruff check .
uv run ruff format --check .
```

The unit and integration tests replace Claude and Tavily with stubs, so they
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

Today an eval run costs about:
- finding the city: 9 short Opus calls, a few cents;
- museums: 3 Amsterdam guides, each with 2 Tavily searches (6 credits in all)
  and up to 30 pages read by Haiku and one Opus call to group names, plus one
  short page with planted instructions read 3 times. Expect well under $1.
- merging names and spotting traps and closed places: 3 Opus calls on a fixed
  list of names and 6 short fixed pages read by Haiku, a few cents.
