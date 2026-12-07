# City Explorer

Give it a city name in the terminal and it writes an English PDF travel guide.

Right now it creates the skeleton of the guide: the title, the creation date and
the eight sections, each one still empty.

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

## Run

```
uv run city-explorer Amsterdam
```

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

The integration test runs the agent from the terminal and reads the PDF back.
It starts Chromium, so run `playwright install chromium` first.
