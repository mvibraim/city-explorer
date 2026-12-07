"""Merging names and spotting traps and closed places, with the real Claude
models on fixed inputs (S04)."""

from city_explorer.city import City
from city_explorer.extract import ExtractedItem, read_pages
from city_explorer.names import group_names
from city_explorer.rank import Source, normalize, rank_items
from city_explorer.search import Page
from city_explorer.sections import SECTIONS, Section

AMSTERDAM = City(name="Amsterdam", country="Netherlands", language="Dutch")
NEIGHBORHOODS = next(s for s in SECTIONS if s.key == "neighborhoods")
RESTAURANTS = Section("restaurants", "Restaurants", guidance="restaurants and cafés")


def item(name, position):
    # A page gives one name for both, as pages in one language often do.
    return ExtractedItem(
        english_name=name, local_name=name, position=position, description=name
    )


def test_dutch_and_english_names_become_one_item():
    # AC-007: alone, each name would score less than Jordaan.
    sources = [
        Source(
            "https://travel.com/a",
            "English",
            [item("Jordaan", 1), item("The Nine Streets", 2)],
        ),
        Source(
            "https://reizen.nl/a",
            "Dutch",
            [item("De Pijp", 1), item("De Negen Straatjes", 2)],
        ),
    ]

    groups = group_names(sources, NEIGHBORHOODS, AMSTERDAM)
    titles = [i.title for i in rank_items(sources, limit=10, groups=groups)]

    assert normalize(titles[0]) == normalize("The Nine Streets (De Negen Straatjes)")
    assert len(titles) == 3, titles


TRAP_PAGE = """Eating near Dam Square: what to skip and where to go instead

Steakhouse Rembrandtplein Grill is a classic tourist trap: overpriced, frozen
steaks and pushy staff waving at you from the door. Skip it.

Instead, walk ten minutes to Café Loetje for an honest steak and a local crowd.
"""

CLOSED_PAGE = """Amsterdam café news

Sadly, Café Van Zuylen has permanently closed: it served its last coffee in
March and the building is now a phone shop.

Good news for coffee lovers: Lot Sixty One in Oud-West is still going strong
and roasts its own beans.
"""


def read_one(text):
    [items] = read_pages([Page("https://example.com", text)], RESTAURANTS, AMSTERDAM)
    return {normalize(i.english_name): i for i in items}


def find(items, name):
    found = [i for key, i in items.items() if normalize(name) in key]
    assert found, (name, list(items))
    return found[0]


def test_a_restaurant_called_a_tourist_trap_is_read_as_a_warning():
    # BR-005
    items = read_one(TRAP_PAGE)

    assert find(items, "Rembrandtplein Grill").warns_against
    assert not find(items, "Loetje").warns_against


def test_a_place_said_to_be_permanently_closed_is_read_as_closed():
    # BR-008, AC-015 (closed according to sources)
    items = read_one(CLOSED_PAGE)

    assert find(items, "Van Zuylen").permanently_closed
    assert not find(items, "Lot Sixty One").permanently_closed
