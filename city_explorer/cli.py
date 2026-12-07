"""Terminal entry point: `city-explorer <city>`."""

import argparse
from datetime import date
from pathlib import Path

from city_explorer.city import City, find_cities
from city_explorer.guide import empty_guide
from city_explorer.pdf import write_pdf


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

    guide = empty_guide(city.name, date.today())
    path = write_pdf(guide, Path("guides"))

    print(f"Guide saved to {path.resolve()}")
    empty = guide.empty_sections()
    if empty:
        print("Empty sections:")
        for heading in empty:
            print(f"  - {heading}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
