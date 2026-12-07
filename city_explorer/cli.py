"""Terminal entry point: `city-explorer <city>`."""

import argparse
from datetime import date
from pathlib import Path

from city_explorer.guide import empty_guide
from city_explorer.pdf import write_pdf


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="city-explorer", description="Write a PDF travel guide for a city."
    )
    parser.add_argument("city", help='the city name, for example "Amsterdam"')
    args = parser.parse_args(argv)

    guide = empty_guide(args.city.strip(), date.today())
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
