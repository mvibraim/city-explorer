"""Plain data for one guide: the city, its creation date and its sections."""

from dataclasses import dataclass, field
from datetime import date

from city_explorer.sections import SECTIONS, Section


@dataclass
class Photo:
    data_uri: str  # the downloaded image, embedded in the PDF
    credit: str  # the photographer's name, or a web photo's website
    credit_url: str = ""  # the photographer's Google Maps profile, or the image
    source: str = "Google Maps"  # empty for a web photo, credited to its site


@dataclass
class Item:
    title: str
    description: str = ""
    english_name: str = ""  # the name to search with, such as "Apple pie"
    restaurants: list[Item] = field(default_factory=list)  # food only (FR-011)
    local_name: str = ""  # such as "De Negen Straatjes"
    is_place: bool = False  # a spot on the map, looked up on Google Maps (FR-009)
    maps_url: str = ""  # the place's own Google Maps entry, when found (BR-009)
    instagram_url: str = ""  # its own Instagram profile, when found (BR-009)
    photo: Photo | None = None  # FR-008; None when no photo was found (FR-022)


@dataclass
class GuideSection:
    section: Section
    items: list[Item] = field(default_factory=list)
    research_failed: bool = False


@dataclass
class Guide:
    city: str
    created: date
    sections: list[GuideSection]
    overview: str = ""  # the city's story and what travelers love (FR-005)
    photos: list[Photo] = field(default_factory=list)  # the city's photos (FR-005)

    def empty_sections(self) -> list[str]:
        """Headings of the sections that have no items, each marked when its
        research failed (FR-023)."""
        return [
            s.section.heading + (" (research failed)" if s.research_failed else "")
            for s in self.sections
            if not s.items
        ]

    def items_without_photo(self) -> list[str]:
        """Every item that should have a photo but has none, as "Section · Item"
        (FR-022, FR-023). Tips and the restaurants under dishes show no photo."""
        return [
            f"{s.section.heading} · {item.title}"
            for s in self.sections
            if s.section.key != "tips"
            for item in s.items
            if item.photo is None
        ]


def empty_guide(city: str, created: date) -> Guide:
    """A guide with every section present and empty."""
    return Guide(city, created, [GuideSection(section) for section in SECTIONS])
