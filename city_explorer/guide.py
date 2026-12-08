"""Plain data for one guide: the city, its creation date and its sections."""

from dataclasses import dataclass, field
from datetime import date

from city_explorer.sections import SECTIONS, Section


@dataclass
class Item:
    title: str
    description: str = ""
    english_name: str = ""  # the name to search with, such as "Apple pie"
    restaurants: list[Item] = field(default_factory=list)  # food only (FR-011)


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

    def empty_sections(self) -> list[str]:
        """Headings of the sections that have no items, each marked when its
        research failed (FR-023)."""
        return [
            s.section.heading + (" (research failed)" if s.research_failed else "")
            for s in self.sections
            if not s.items
        ]


def empty_guide(city: str, created: date) -> Guide:
    """A guide with every section present and empty."""
    return Guide(city, created, [GuideSection(section) for section in SECTIONS])
