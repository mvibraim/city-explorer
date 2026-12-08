"""The eight sections of the guide, in the order they appear (FR-006).

A section with `queries` is researched; the others stay empty for now. Each search
also runs in the city's language (ADR-0005).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Section:
    key: str
    heading: str
    queries: tuple[str, ...] = ()  # English searches, with {city} for the city's name
    limit: int = 0  # the most items the section shows
    guidance: str = ""  # what the page reader should list
    drops_lgbt_venues: bool = False  # BR-006: only the bars section


SECTIONS = [
    Section(
        "attractions",
        "Touristic attractions",
        queries=("top things to do in {city}", "famous landmarks in {city}"),
        limit=15,  # FR-010
        guidance="the things every traveler must do and see: the most famous "
        "places, local activities and outdoor activities",
    ),
    Section(
        "food",
        "Food",
        queries=("traditional food to try in {city}",),
        limit=10,  # FR-011
        guidance="the traditional dishes, snacks, sweets and drinks the city is "
        "known for, not restaurants",
    ),
    Section(
        "museums",
        "Museums",
        queries=("best museums to visit in {city}",),
        limit=10,  # FR-013
        guidance="the city's most famous museums",
    ),
    Section(
        "sunset_spots",
        "Sunset spots",
        queries=("best places to watch the sunset in {city}",),
        limit=5,  # FR-014
        guidance="places to watch the sunset and have a drink with friends during "
        "golden hour, such as high-up bars, viewpoints over the city and "
        "seafront spots",
    ),
    Section(
        "bars",
        "Bars, parties, concerts and festivals",  # FR-007
        queries=("best bars, parties, concerts and festivals in {city}",),
        limit=10,  # FR-015
        guidance="the best and most famous bars, parties, concert venues and "
        "festivals to have fun with friends, drink a beer or meet people to "
        "date; only events that happen every year, described without dates",
        drops_lgbt_venues=True,
    ),
    Section(
        "neighborhoods",
        "Neighborhoods",
        queries=(
            "best neighborhoods to explore in {city}",
            "where to stay in {city}",
        ),
        limit=6,  # FR-016
        guidance="the city's most important neighborhoods for travelers to explore",
    ),
    Section(
        "stadiums",
        "Soccer stadiums",
        queries=("soccer stadium tours and football matches in {city}",),
        limit=4,  # FR-017
        guidance="soccer (football) stadiums where travelers can watch a game or "
        "take a stadium tour",
    ),
    Section("tips", "Practical tips"),
]
