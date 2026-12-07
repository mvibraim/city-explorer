"""The eight sections of the guide, in the order they appear (FR-006).

A section with a `query` is researched; the others stay empty for now.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Section:
    key: str
    heading: str
    query: str = ""  # the English search, with {city} for the city's name
    limit: int = 0  # the most items the section shows
    guidance: str = ""  # what the page reader should list


SECTIONS = [
    Section("attractions", "Touristic attractions"),
    Section("food", "Food"),
    Section(
        "museums",
        "Museums",
        query="best museums to visit in {city}",
        limit=10,  # FR-013
        guidance="the city's most famous museums",
    ),
    Section("sunset_spots", "Sunset spots"),
    Section("bars", "Bars, parties, concerts and festivals"),  # FR-007
    Section("neighborhoods", "Neighborhoods"),
    Section("stadiums", "Soccer stadiums"),
    Section("tips", "Practical tips"),
]
