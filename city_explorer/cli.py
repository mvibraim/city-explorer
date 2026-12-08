"""Terminal entry point: `city-explorer <city>`."""

import argparse
from datetime import date
from pathlib import Path

from city_explorer.city import City, find_cities
from city_explorer.food import research_food
from city_explorer.guide import Guide, empty_guide
from city_explorer.pdf import write_pdf
from city_explorer.places import city_photos
from city_explorer.research import research_section
from city_explorer.writing import write_overview


def choose_city(cities: list[City]) -> City:
    """Show the matching cities as a numbered list and return the traveler's pick."""
    print("Several cities match that name:")
    for number, city in enumerate(cities, start=1):
        print(f"  {number}. {city.label()}")
    while True:
        answer = input(f"Which one? Enter a number from 1 to {len(cities)}: ")
        if answer.strip().isdigit() and 1 <= int(answer) <= len(cities):
            return cities[int(answer) - 1]
        print("Please enter one of the numbers above.")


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


def build_guide(city: City) -> Guide:
    """Write the overview and research every section, printing progress as it goes.

    Attractions go last, so they can leave out items shown elsewhere (BR-012).
    A section whose research fails stays empty and is marked, and the others
    go ahead (AC-012).
    """
    guide = empty_guide(city.name, date.today())
    try:
        guide.overview = write_overview(city)
    except Exception as error:  # noqa: BLE001  the guide goes ahead without it
        print(f"Overview · writing failed: {error}")
    try:
        guide.photos = city_photos(city)
    except Exception as error:  # noqa: BLE001  the guide goes ahead without them
        print(f"City photos · failed: {error}")
    # False sorts before True, so attractions move to the end.
    in_order = sorted(guide.sections, key=lambda p: p.section.key == "attractions")
    for part in in_order:
        shown = shown_elsewhere(guide) if part.section.key == "attractions" else []
        try:
            if part.section.key == "food":
                part.items = research_food(part.section, city)
            else:
                part.items = research_section(part.section, city, shown)
        except Exception as error:  # noqa: BLE001  any failure only empties it
            print(f"{part.section.heading} · research failed: {error}")
            part.research_failed = True
    return guide


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="city-explorer", description="Write a PDF travel guide for a city."
    )
    parser.add_argument(
        "city", help='the city name, for example "Amsterdam" or "Valencia, Spain"'
    )
    args = parser.parse_args(argv)
    name = args.city.strip()

    cities = find_cities(name)
    if not cities:
        print(
            f'No city found for "{name}". Check the spelling, or add the country, '
            'for example "Valencia, Spain".'
        )
        return 1
    city = cities[0] if len(cities) == 1 else choose_city(cities)
    print(f"Guide for {city.label()}")

    guide = build_guide(city)
    path = write_pdf(guide, Path("guides"))

    print(f"Guide saved to {path.resolve()}")
    empty = guide.empty_sections()
    if empty:
        print("Empty sections:")
        for heading in empty:
            print(f"  - {heading}")
    missing = guide.items_without_photo()
    if missing:
        print("Items without a photo:")
        for name in missing:
            print(f"  - {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
