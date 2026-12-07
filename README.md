# City Explorer

Give it a city name in the terminal and it writes an English PDF travel guide.

Right now it finds the city you mean and creates the skeleton of the guide: the
title, the creation date and the eight sections, each one still empty.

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

### API key

The agent asks Claude which city you mean, so it needs an Anthropic API key.
Copy `.env.example` to `.env` and set `ANTHROPIC_API_KEY`. Create a key at
<https://console.anthropic.com/settings/keys>. `.env` is ignored by Git.

## Run

```
uv run city-explorer Amsterdam
uv run city-explorer "Valencia, Spain"
```

You can add the country after a comma. If the name matches several cities, the
terminal lists them and asks you to pick one by number. If it matches no city,
the terminal says so, no PDF is created and the command exits with code 1.

The PDF is saved as `guides/<city>-<yyyy-mm-dd>.pdf`, for example
`guides/amsterdam-2026-12-07.pdf`. The terminal prints where it was saved and
lists the sections that are empty.

## Tests

```
uv run pytest tests/unit
uv run pytest tests/integration
uv run ruff check .
uv run ruff format --check .
```

The unit and integration tests replace Claude with stubs, so they need no key
and no network. The integration test runs the agent and reads the PDF back. It
starts Chromium, so run `playwright install chromium` first.

### Evals

```
uv run pytest evals
```

Evals check the AI's behavior with the real Claude models and the key in
`.env`, so they cost money. Each case runs 3 times and passes only if all 3
runs pass; set `EVAL_RUNS` to change the number of runs. Today there are 3
cases about finding the city: 9 short Opus calls, a few cents per eval run.
