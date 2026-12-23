# Development

Tracing, tests, evals and checks. Setup and running are in the [README](../README.md).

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
  ten sections, named after their headings;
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
| `merge_repeats` | finds the foods that repeat a higher-ranked one, then `rank_items` runs again (food only) |
| `review_tips` | drops weak tips (practical tips only) |
| `same_as_shown` | drops items other sections show (attractions only) |
| `open_places` | adds Maps links, Instagram links (`instagram_results` is a Tavily search) and Google photos |
| `add_web_photos` | adds photos from the web |
| `add_google_photos` | adds Google photos to items that aren't places |
| `add_photos_without_city` | searches a food still short of photos without the city |

Under these, `text_search` is a Google Places search, `download_photo`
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
- Tavily's count holds the page, image and Instagram searches.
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
- the Amsterdam guide, once per run: 67 Tavily page searches (28 for the place
  sections and gifts, 36 for food and its restaurants, 2 for practical tips,
  all half in English and half in Dutch, and 1 English search for the
  overview), about 600 pages read by Haiku (at most 672), and short Opus calls
  to translate queries, group names, find the attractions shown elsewhere,
  review the tips and write the overview.
  Measured on 2026-12-10, before the gifts section: a whole eval run with
  `NO_CACHE=1` and `EVAL_RUNS=1` took 8 minutes 15 seconds, of which building
  the guide took 6 minutes 57 seconds, with every section researched in
  parallel, attractions included. Replaying a run from the cache takes about a
  minute and a half and calls no service. With the default 3 runs and
  `NO_CACHE=1`, expect at least 25 minutes and about 400 Tavily searches: 201
  for pages, the rest for Instagram profiles and photos. That is 3 times the 134
  Tavily answers one Amsterdam guide used on 2026-12-23 (S05 of plan 0017). The
  Claude cost was not measured; run the evals with tracing on and read it in
  LangSmith.
- Instagram searches (S03 of plan 0010): measured on 2026-12-19, building Madrid and Amsterdam 
  on top of a full cache made 75 new `instagram` searches in all, about 37 per city, kept 
  30 days. The eval run adds 2 for `evals/test_links.py`. With `NO_CACHE=1`, each run of
  the Amsterdam guide makes about 37 of them, so about 110 of the audit's 400 Tavily searches.
- places to eat (S04 of plan 0017): measured on 2026-12-23 on top of a full
  cache, the Amsterdam guide grew from 15 to 17 pages. The section read 34 pages
  in 4 searches. The build took 2 minutes 46 seconds and asked Claude 38 times,
  Tavily 6 times and Google 38 times.
- Google place lookups (S01 of plan 0011, BR-023): a place's lookup reads 5
  results and asks for reviews, phone and opening hours, so every `places` cache
  key changes and each place is asked again once, about 70 for the Amsterdam
  guide. An entry with no business status, or only closed ones, adds a second
  lookup with the country, about 1 place in 9. Not yet measured: S01's extra
  checks count them.
- grouping names (S04 of plan 0008): measured on 2026-12-10, the one Opus call
  that groups the 821 names of Amsterdam's attractions took 84 seconds and
  answered with 11.9 KB. When it also wrote out every name that stood alone, it
  took 174 seconds and 38.7 KB.
- photos from both sources (S20): measured on 2026-12-09 on top of a full
  cache, the Amsterdam guide made 7 more Tavily image searches, for the items
  with fewer than 3 photos, and no Google Places search, because the web filled
  every item. An item still short after the web would cost one more Google
  search, plus up to 3 photo downloads at about $7 per 1,000. No Claude calls.
- Paris food photos (S02 of plan 0018): `evals/test_food_photos.py` makes up to
  6 Tavily searches and 2 Google lookups a run, plus one lookup of Paris's area
  and the photo downloads. No Claude calls.
- raising the limits to 20 attractions and 8 sunset spots (A-039): measured on
  2026-12-09 on top of a full cache, the Amsterdam guide grew from 11 pages and
  12.7 MB to 12 pages and 14.9 MB, with one more Opus call to find the
  attractions shown elsewhere and Google lookups with photos for the new items.
- merging repeated foods (S02 of plan 0014): one Opus call per food section,
  so one per Amsterdam guide. Measured on 2026-12-21 on the cached rankings of 8
  cities, 126 to 214 foods, it took 12 to 32 seconds. The fixed case in
  `evals/test_merge_and_exclude.py` makes 2 Opus calls per run, a few cents.
- matching Maps names (S04 of plan 0018): one short Opus call per place that
  Google finds under another name, about 7 in an Amsterdam guide. The fixed
  cases in `evals/test_merge_and_exclude.py` make 10 short Opus calls per run.
  Each is a few hundred tokens, so a run costs a few cents.
- judging the gifts and the places to eat: one Opus call each per run, a few
  cents.
- judging descriptions: one Opus call per run on the Amsterdam guide, plus 2
  fixed pages read by Haiku and judged by Opus, a few cents.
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

GitHub Actions runs these checks on every pull request to `main` that changes a
file that isn't a doc, and on every push to `main`
(`.github/workflows/checks.yml`, ADR-0017):

| Check | Command |
|---|---|
| Lint | `uv run ruff check --output-format=github .` |
| Format | `uv run ruff format --check .` |
| Unit tests | `uv run pytest tests/unit` |
| Integration tests | `uv run playwright install --with-deps chromium` (up to two tries of 120 s each), then `uv run pytest tests/integration` |
| Build | `uv lock --check`, then `uv build` |
| Dependencies | `uv audit --preview-features audit-command`, with the ignored advisories below |

A doc is any `*.md` file, a file under `docs/` or `brief/`, or `LICENSE`. A
first job, `Changes`, lists the changed files. When all of them are docs, the
six checks show as "Skipped", which the ruleset accepts, so the pull request can
merge. Any other file runs all six. A push to `main` always runs all six.
CodeQL runs on every pull request, because GitHub's default setup has no file to
filter (NFR-024).

The checks need no API key, and the tests stub every service, so they cost
nothing. Integration tests downloads Chromium (about 150 MB) on each run, to
print a real PDF. If that install fails or stalls, it is tried once more. If
Build fails on `uv lock --check`, run `uv lock` and commit `uv.lock`.

Dependencies fails when a package in `uv.lock` has a known vulnerability. It can
fail on a pull request that didn't change the dependencies, because a new
advisory was published. Then merge Dependabot's update first, or run
`uv lock --upgrade-package <name>` on its own branch.

When there is no fixed version yet, the advisory can be ignored until there is
one, with `--ignore-until-fixed <ID>` in `checks.yml`. Ignored now:
- `GHSA-rr9w-vmjp-9cg9`, in `pillow` 13.0.0, which crops and shrinks the photos
  (2026-12-22). The crash is in Pillow's `ImageMath`, which the code never uses.
  Once a fix is out, the check fails again: upgrade `pillow` and remove the flag.

Dependabot (`.github/dependabot.yml`) checks for new versions every week. It
opens at most one pull request for the Python dependencies and one for the
GitHub Actions, and both run the same checks. It waits until a release is 3 days
old, its default cooldown, so a check can find nothing although a newer version
exists. Security updates don't wait, and they open one pull request per package,
because the groups cover version updates only.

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
for a check that never runs (ADR-0017). `Changes` is not a required check. A new
check job needs the same `needs` and `if:` lines as the others.

Under **Settings > General > Social preview**, upload
`docs/images/social-preview.png`, so a shared link to the repository shows it.

## Refresh the README images

The README shows an Amsterdam guide's first page, then the first page of every
section but practical tips. `guides/` is ignored by Git, so make the PDF first,
which calls the services like any run:

```
uv run city-explorer Amsterdam
uv run --with pypdfium2 python scripts/readme_images.py guides/amsterdam-<yyyy-mm-dd>.pdf
```

The images are written to `docs/images/`, named after what they show, such as
`amsterdam-museums.jpg`. The script finds each section's page by its heading, so
pages that move need no edit (NFR-023). Open each image before you commit it.
Each one should stay under 300 KB (NFR-019). Update the date under the images in
the README. The thumbnails share one row there, each with `width="8.5%"`, so an
eleventh one needs a smaller width.

The same command then remakes the social preview, `social-preview.png`, from
`docs/images/social-preview.html`, which shows the opening, food and museums. If
it changed, upload it again (see [Repository settings](#repository-settings)).
