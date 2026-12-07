"""Plain data for one guide: the city, its creation date and its sections."""

from dataclasses import dataclass, field
from datetime import date

from city_explorer.sections import SECTIONS, Section


@dataclass
class Item:
    title: str
    description: str = ""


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
