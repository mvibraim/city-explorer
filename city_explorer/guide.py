"""Plain data for one guide: the city, its creation date and its sections."""

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date

from city_explorer.sections import SECTIONS, Section

MAX_PHOTOS = 3  # the city's photos and each item's (FR-005, FR-008)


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
    # every other name its pages use, for matching links (BR-021)
    other_names: list[str] = field(default_factory=list)
    is_place: bool = False  # a spot on the map, looked up on Google Maps (FR-009)
    maps_url: str = ""  # the place's own Google Maps entry, when found (BR-009)
    instagram_url: str = ""  # its own Instagram profile, when found (BR-009)
    photos: list[Photo] = field(default_factory=list)  # up to 3 (FR-008, FR-022)


def image_of(photo: Photo) -> str:
    """The photo's image bytes, base64, whatever its content type."""
    return photo.data_uri.partition(",")[2]


def add_photos(item: Item, found: Iterable[Photo | None]) -> None:
    """Add the photos `found` to the item until it has 3, skipping a missing one
    and any image the item already shows (BR-014). `found` is read only while
    the item has room, so no more photos are downloaded than it needs."""
    if len(item.photos) >= MAX_PHOTOS:
        return
    shown = {image_of(p) for p in item.photos}
    for photo in found:
        if photo and image_of(photo) not in shown:
            item.photos.append(photo)
            shown.add(image_of(photo))
            if len(item.photos) >= MAX_PHOTOS:
                return


@dataclass
class GuideSection:
    section: Section
    items: list[Item] = field(default_factory=list)
    research_failed: bool = False


@dataclass
class Guide:
    city: str  # the name alone, which the PDF's file name uses
    created: date
    sections: list[GuideSection]
    overview: str = ""  # the city's story and what travelers love (FR-005)
    photos: list[Photo] = field(default_factory=list)  # the city's photos (FR-005)
    # The city's label, such as "Portland, Maine, United States", so guides to
    # two cities of one name don't share a title (FR-005).
    title: str = ""
    # The city's name as searches use it, such as "Portland, Maine" (BR-016), for
    # the Explore link's Instagram search (FR-033).
    search_name: str = ""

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
        (FR-022, FR-023). An item with 1 or 2 photos isn't listed (AC-013).
        Tips and the restaurants under dishes show no photo."""
        return [
            f"{s.section.heading} · {item.title}"
            for s in self.sections
            if s.section.key != "tips"
            for item in s.items
            if not item.photos
        ]


def empty_guide(
    city: str, created: date, title: str = "", search_name: str = ""
) -> Guide:
    """A guide with every section present and empty, titled with the city's
    name when no `title` is given."""
    sections = [GuideSection(section) for section in SECTIONS]
    return Guide(city, created, sections, title=title or city, search_name=search_name)
