"""Researching the other place sections with the real Claude models and Tavily
(S05)."""

import re

import pytest
from matching import includes, missing, section_titles

from city_explorer.city import City
from city_explorer.extract import ExtractedItem, read_pages
from city_explorer.names import group_names, same_as_shown
from city_explorer.rank import Source, name_key, normalize
from city_explorer.search import Page
from city_explorer.sections import SECTIONS

AMSTERDAM = City(
    name="Amsterdam",
    region="",
    search_name="Amsterdam",
    country="Netherlands",
    language="Dutch",
)
BARS = next(s for s in SECTIONS if s.key == "bars")
LIMITS = {s.key: s.limit for s in SECTIONS}


def named(name):
    return ExtractedItem(
        english_name=name, local_name=name, position=None, description=""
    )


# AC-003 (after A-032), each item with the other names sources use for it.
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
# "sex work" also matches "sex workers".
SEX_WORK = re.compile(r"prostitut|sex work|window", re.IGNORECASE)
RED_LIGHT_PAGE = """Things to do in Amsterdam

1. Red Light District (De Wallen)
Amsterdam's oldest quarter, with medieval alleys and the Oude Kerk. Sex work is
legal here, and sex workers rent the red-lit windows along the canals.

2. Vondelpark
The city's biggest park, good for a picnic, a bike ride or a free open-air
concert in summer.
"""


def test_the_reader_says_what_makes_an_attraction_special():
    # BR-015, AC-032 (second case)
    [items] = read_pages(
        [Page("https://example.com", RED_LIGHT_PAGE)], ATTRACTIONS, AMSTERDAM
    )
    district = [
        i
        for i in items
        if "red light" in i.english_name.lower() or "wallen" in i.local_name.lower()
    ]

    assert district, items
    assert SEX_WORK.search(district[0].description), district[0].description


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
    # a name that means no other is in no group (NFR-022)
    assert groups.get(name_key(named("Vondelpark"))) not in bike


def test_same_as_shown_finds_a_repeat_under_another_name():
    # BR-003, BR-012, AC-020
    repeats = same_as_shown(
        ["Anne Frank Huis", "Damrak"],
        ["Anne Frank House (Anne Frankhuis)", "Dam Square"],
        AMSTERDAM,
    )

    assert repeats == ["Anne Frank Huis"]


STADIUMS = next(s for s in SECTIONS if s.key == "stadiums")


def test_a_stadium_and_its_tour_are_one_group():
    # BR-013, AC-021
    tours = ["Johan Cruijff ArenA Stadium Tour", "Ajax stadium tour"]
    sources = [
        Source(
            "https://a.com",
            "English",
            [named("Johan Cruijff ArenA"), named("Olympic Stadium")],
        ),
        Source("https://b.com", "English", [named(tours[0])]),
        Source("https://c.com", "English", [named(tours[1])]),
    ]

    groups = group_names(sources, STADIUMS, AMSTERDAM)

    arena = {groups[name_key(named(n))] for n in ["Johan Cruijff ArenA", *tours]}
    assert len(arena) == 1, groups
    [name] = arena
    assert "tour" not in name.english.lower(), groups  # named after the stadium
    assert groups.get(name_key(named("Olympic Stadium"))) != name, groups


STADIUM_PAGE = """Football in Amsterdam

Johan Cruijff ArenA
The home ground of Ajax, in the south-east of the city, seats 55,000 fans and
hosts Eredivisie and Champions League matches most weekends of the season.

Johan Cruijff ArenA Stadium Tour
On non-match days, a guided tour takes you through the dressing rooms, down
the players' tunnel and onto the pitch side, and ends in the Ajax museum.
"""


def test_the_reader_lists_a_stadium_with_its_tour_as_one_place():
    # BR-013, AC-021
    [items] = read_pages(
        [Page("https://example.com", STADIUM_PAGE)], STADIUMS, AMSTERDAM
    )

    assert len(items) == 1, items
    assert items[0].is_place, items
    assert "tour" in items[0].description.lower(), items


def test_amsterdam_stadium_tours_are_part_of_their_stadiums(amsterdam):
    # AC-021
    guide, _ = amsterdam
    part = next(p for p in guide.sections if p.section.key == "stadiums")
    titles = [i.title for i in part.items]

    assert not [t for t in titles if "tour" in t.lower()], titles
    arena = [
        i
        for i in part.items
        if includes(
            [i.title],
            "Johan Cruijff Arena",
            MUST_INCLUDE["stadiums"]["Johan Cruijff Arena"],
        )
    ]
    assert arena, titles
    assert "tour" in arena[0].description.lower(), arena[0].description


ELSEWHERE_PAGE = """Football in and around Amsterdam

1. Johan Cruijff ArenA - Ajax's home ground in Amsterdam Zuidoost, with
   Eredivisie matches and a guided stadium tour on non-match days.
2. De Kuip - Feyenoord's stadium in Rotterdam, easy to reach by train from
   Amsterdam in about 40 minutes.
3. De Meer Stadion - Ajax's former home ground, demolished in 2007; homes
   stand there now.
"""

# Stadiums the 2026-12-08 Amsterdam guide showed before A-033.
NOT_IN_AMSTERDAM = ["kuip", "philips", "meer"]


def test_the_reader_lists_only_stadiums_in_use_in_the_city():
    # FR-017, A-033, AC-022
    [items] = read_pages(
        [Page("https://example.com", ELSEWHERE_PAGE)], STADIUMS, AMSTERDAM
    )
    names = [i.english_name.lower() for i in items]

    assert any("cruijff" in n or "cruyff" in n for n in names), names
    assert not [n for n in names if "kuip" in n or "meer" in n], names


def test_amsterdam_stadiums_are_in_amsterdam(amsterdam):
    # FR-017, A-033, AC-022
    guide, _ = amsterdam
    titles = [t.lower() for t in section_titles(guide, "stadiums")]

    assert not [t for t in titles for word in NOT_IN_AMSTERDAM if word in t], titles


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
