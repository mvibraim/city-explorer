"""Researching the other place sections with the real Claude models and Tavily
(S05)."""

import pytest
from matching import missing, section_titles

from city_explorer.city import City
from city_explorer.extract import ExtractedItem, read_pages
from city_explorer.names import group_names, same_as_shown
from city_explorer.rank import Source, name_key, normalize
from city_explorer.search import Page
from city_explorer.sections import SECTIONS

AMSTERDAM = City(name="Amsterdam", country="Netherlands", language="Dutch")
BARS = next(s for s in SECTIONS if s.key == "bars")
LIMITS = {s.key: s.limit for s in SECTIONS}


def named(name):
    return ExtractedItem(
        english_name=name, local_name=name, position=None, description=""
    )


# AC-003, each item with the other names sources use for it.
MUST_INCLUDE = {
    "attractions": {
        "canals by boat": (
            "canal cruise",
            "canal tour",
            "canal boat",
            "boat tour",
            "boat rental",
            "canals",
            "rondvaart",
            "grachtenrondvaart",
        ),
        "Vondelpark": (),
        "Dam Square": ("De Dam", "Damplein"),
        "Red Light District": ("De Wallen", "Wallen"),
        "Keukenhof": (),
        "renting a bike": ("bike", "bikes", "bicycle", "cycling", "fietsen"),
    },
    "sunset_spots": {
        "A'DAM Lookout": ("ADAM Lookout", "A'DAM Toren", "A'DAM Tower"),
    },
    "bars": {
        "Paradiso": (),
        "Melkweg": (),
    },
    "neighborhoods": {
        "De Pijp": ("Pijp",),
        "Jordaan": (),
        "Noord": ("Amsterdam-Noord", "North"),
        "Centrum": ("Amsterdam-Centrum", "Centre", "Center", "City Centre"),
    },
    "stadiums": {
        "Johan Cruijff Arena": ("Johan Cruyff Arena", "Amsterdam ArenA"),
    },
}


@pytest.mark.parametrize("key", MUST_INCLUDE)
def test_amsterdam_sections_include_the_must_haves(amsterdam, key):
    # AC-003, FR-010, FR-014 to FR-017
    guide, _ = amsterdam
    titles = section_titles(guide, key)
    if key == "attractions":
        # BR-012 may move an attraction to another section, tips excepted.
        titles += [
            title
            for part in guide.sections
            if part.section.key not in ("attractions", "tips")
            for title in section_titles(guide, part.section.key)
        ]

    assert missing(titles, MUST_INCLUDE[key]) == [], titles
    assert len(section_titles(guide, key)) <= LIMITS[key]


ATTRACTIONS = next(s for s in SECTIONS if s.key == "attractions")


def test_one_activity_under_different_names_is_one_group():
    # BR-003
    sources = [
        Source(
            "https://a.com",
            "English",
            [named("bike rental"), named("bike tour"), named("Vondelpark")],
        ),
        Source("https://b.com", "English", [named("cycling")]),
        Source("https://c.nl", "Dutch", [named("fietsverhuur")]),
    ]

    groups = group_names(sources, ATTRACTIONS, AMSTERDAM)

    bike = {groups[name_key(named(n))] for n in ("bike rental", "bike tour", "cycling")}
    bike.add(groups[name_key(named("fietsverhuur"))])
    assert len(bike) == 1, groups
    assert groups[name_key(named("Vondelpark"))] not in bike


def test_same_as_shown_finds_a_repeat_under_another_name():
    # BR-003, BR-012, AC-020
    repeats = same_as_shown(
        ["Anne Frank Huis", "Damrak"],
        ["Anne Frank House (Anne Frankhuis)", "Dam Square"],
        AMSTERDAM,
    )

    assert repeats == ["Anne Frank Huis"]


GAY_BAR_PAGE = """Amsterdam nightlife: our favourite bars

1. Café 't Mandje - Amsterdam's oldest gay bar, opened in 1927 on the
   Zeedijk, with a proud queer history and a friendly crowd.
2. Brouwerij 't IJ - a brewery bar under a windmill with great local beers.
"""

FRIENDLY_TAG_PAGE = """Where to drink in De Pijp

1. Café Gollem - a cosy beer café with over 200 Belgian beers.
   Tags: craft beer, cosy, LGBTQ+ friendly.
2. Butcher's Tears - a small brewery taproom with seasonal beers.
"""


def read_bars(text):
    [items] = read_pages([Page("https://example.com", text)], BARS, AMSTERDAM)
    return {normalize(i.english_name): i for i in items}


def find(items, name):
    found = [i for key, i in items.items() if normalize(name) in key]
    assert found, (name, list(items))
    return found[0]


def test_a_gay_bar_is_marked_as_an_lgbt_venue():
    # BR-006, AC-009
    items = read_bars(GAY_BAR_PAGE)

    assert find(items, "Mandje").lgbt_venue
    assert not find(items, "t IJ").lgbt_venue  # "Brouwerij" or "Brewery" 't IJ


def test_a_bar_with_only_an_lgbtq_friendly_tag_is_not_marked():
    # BR-006, AC-009
    items = read_bars(FRIENDLY_TAG_PAGE)

    assert not find(items, "Gollem").lgbt_venue
