"""Terminal entry point: `city-explorer <city>`."""

import argparse
import time
from collections.abc import Callable
from concurrent.futures import wait
from datetime import date
from pathlib import Path

from langsmith import get_current_run_tree, trace, traceable
from langsmith.utils import ContextThreadPoolExecutor

from city_explorer import cache
from city_explorer.city import City, find_cities
from city_explorer.config import RESEARCH_WORKERS
from city_explorer.food import research_food
from city_explorer.guide import Guide, GuideSection, empty_guide
from city_explorer.log import logger, say, start_log, stop_log
from city_explorer.pdf import write_pdf
from city_explorer.places import city_photos
from city_explorer.research import research_section
from city_explorer.writing import write_overview


def choose_city(cities: list[City]) -> City:
    """Show the matching cities as a numbered list and return the traveler's pick."""
    say("Several cities match that name:")
    for number, city in enumerate(cities, start=1):
        say(f"  {number}. {city.label()}")
    while True:
        answer = input(f"Which one? Enter a number from 1 to {len(cities)}: ")
        if answer.strip().isdigit() and 1 <= int(answer) <= len(cities):
            return cities[int(answer) - 1]
        say("Please enter one of the numbers above.")


def shown_elsewhere(guide: Guide) -> list[str]:
    """The titles shown in every section except attractions and practical tips,
    restaurants under dishes included, which attractions leave out (BR-012)."""
    return [
        shown.title
        for part in guide.sections
        if part.section.key not in ("attractions", "tips")
        for item in part.items
        for shown in [item, *item.restaurants]
    ]


def research_part(
    part: GuideSection, city: City, shown: Callable[[], list[str]] | None = None
) -> None:
    """Fill one section. If its research fails, it stays empty and is marked,
    and the others go ahead (AC-012). `shown` is for attractions only: see
    `research_section`."""
    try:
        # The section's step in the trace. An error shows on it, and then the
        # `except` marks the section (ADR-0009).
        with trace(part.section.heading, inputs={"city": city.name}):
            if part.section.key == "food":
                part.items = research_food(part.section, city)
            else:
                part.items = research_section(part.section, city, shown)
    except Exception as error:  # noqa: BLE001  any failure only empties it
        say(f"{part.section.heading} · research failed: {error}", error)
        part.research_failed = True


@traceable
def build_guide(city: City) -> Guide:
    """Write the overview and research every section, printing progress as it goes.

    The overview, the city photos and every section run together (S15), so their
    progress lines may interleave. Attractions leave out items shown elsewhere
    (BR-012), so they wait for the other sections, but only once their own pages
    are read and ranked, which is most of their time (NFR-020).
    """
    guide = empty_guide(city.name, date.today(), city.label(), city.search_name)
    attractions = next(p for p in guide.sections if p.section.key == "attractions")
    others = [p for p in guide.sections if p is not attractions]
    # Leaving the `with` block waits for every job to finish. This pool carries
    # the trace into its threads, so the sections stay inside the run's trace.
    with ContextThreadPoolExecutor(max_workers=RESEARCH_WORKERS) as pool:
        overview = pool.submit(write_overview, city)
        photos = pool.submit(city_photos, city)
        researching = [pool.submit(research_part, part, city) for part in others]

        def shown() -> list[str]:
            wait(researching)  # never raises: research_part catches every error
            return shown_elsewhere(guide)

        # On this thread, not in the pool: while attractions wait, they must not
        # hold a worker that another section needs.
        research_part(attractions, city, shown)
    try:
        guide.overview = overview.result()
    except Exception as error:  # noqa: BLE001  the guide goes ahead without it
        say(f"Overview · writing failed: {error}", error)
    try:
        guide.photos = photos.result()
    except Exception as error:  # noqa: BLE001  the guide goes ahead without them
        say(f"City photos · failed: {error}", error)
    return guide


def summary_line(seconds: float, counts: dict[str, dict[str, int]]) -> str:
    """Such as "Run time 46 s · Claude 0 asked, 412 from the cache · …"."""
    minutes, rest = divmod(round(seconds), 60)
    parts = [f"Run time {minutes} min {rest} s" if minutes else f"Run time {rest} s"]
    for service, count in counts.items():
        parts.append(
            f"{service} {count['asked']} asked, {count['cached']} from the cache"
        )
    return " · ".join(parts)


def report_run(seconds: float) -> None:
    """Show the run's time and service calls, and put the same figures on its
    trace (NFR-008). LangSmith shows Claude's tokens, but knows nothing of
    Google or of the cache."""
    counts = cache.counts()
    say(summary_line(seconds, counts))
    run = get_current_run_tree()  # None when tracing is off
    if run:
        figures = {"run_seconds": round(seconds)}
        for service, count in counts.items():
            figures[f"{service.lower()}_asked"] = count["asked"]
            figures[f"{service.lower()}_cached"] = count["cached"]
        run.add_metadata(figures)


@traceable  # the run: the top of the trace
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="city-explorer", description="Write a PDF travel guide for a city."
    )
    parser.add_argument(
        "city", help='the city name, for example "Amsterdam" or "Valencia, Spain"'
    )
    args = parser.parse_args(argv)
    name = args.city.strip()

    log_path = start_log(name)
    try:
        return write_guide_for(name)
    except Exception:
        # The terminal shows the crash as usual; this keeps it in the file too.
        logger.exception("The run failed")
        raise
    finally:
        say(f"Log saved to {log_path.resolve()}")
        stop_log()


def write_guide_for(name: str) -> int:
    """Find the city, write its guide, and return the exit code."""
    cities = find_cities(name)
    if not cities:
        say(
            f'No city found for "{name}". Check the spelling, or add the country, '
            'for example "Valencia, Spain".'
        )
        return 1
    city = cities[0] if len(cities) == 1 else choose_city(cities)
    say(f"Guide for {city.label()}")
    # Counted and timed from here, so the traveler's choice isn't in the run time.
    cache.reset_counts()
    started = time.monotonic()
    run = get_current_run_tree()  # None when tracing is off
    if run:
        run.add_metadata({"city": city.label()})

    guide = build_guide(city)
    path = write_pdf(guide, Path("guides"))
    seconds = time.monotonic() - started

    say(f"Guide saved to {path.resolve()}")
    empty = guide.empty_sections()
    if empty:
        say("Empty sections:")
        for heading in empty:
            say(f"  - {heading}")
    missing = guide.items_without_photo()
    if missing:
        say("Items without a photo:")
        for title in missing:
            say(f"  - {title}")
    report_run(seconds)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
