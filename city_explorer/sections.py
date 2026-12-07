"""The eight sections of the guide, in the order they appear (FR-006)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Section:
    key: str
    heading: str


SECTIONS = [
    Section("attractions", "Touristic attractions"),
    Section("food", "Food"),
    Section("museums", "Museums"),
    Section("sunset_spots", "Sunset spots"),
    Section("bars", "Bars, parties, concerts and festivals"),  # FR-007
    Section("neighborhoods", "Neighborhoods"),
    Section("stadiums", "Soccer stadiums"),
    Section("tips", "Practical tips"),
]
