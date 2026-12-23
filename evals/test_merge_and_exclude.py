"""Merging names and spotting traps and closed places, with the real Claude
models on fixed inputs (S04)."""

import pytest

from city_explorer.city import City
from city_explorer.extract import ExtractedItem, read_pages
from city_explorer.food import restaurants_section
from city_explorer.names import group_names, match_entry
from city_explorer.rank import Source, name_key, normalize, rank_items
from city_explorer.research import rank_sources
from city_explorer.search import Page
from city_explorer.sections import SECTIONS, Section

AMSTERDAM = City(
    name="Amsterdam",
    region="",
    search_name="Amsterdam",
    country="Netherlands",
    language="Dutch",
)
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


VALENCIA_VENEZUELA = City(
    name="Valencia",
    region="",
    search_name="Valencia, Venezuela",
    country="Venezuela",
    language="Spanish",
)
MUSEUMS = next(s for s in SECTIONS if s.key == "museums")
SPAIN_PAGE = """Museums in Valencia, Spain

The IVAM, the Valencian Institute of Modern Art, shows modern art in the heart
of the city. The City of Arts and Sciences has a science museum and an
aquarium on the old Turia riverbed. Both are an easy metro ride from the beach.
"""
VENEZUELA_PAGE = """Museums in Valencia, Venezuela

Casa Páez is a historic house museum in the centre of Valencia, in the state of
Carabobo. The Casa de los Celis, a colonial house, shows how the city's
families lived in the 18th century.
"""


def test_a_page_about_another_valencia_gives_nothing():
    # AC-034, BR-018
    pages = [Page("https://a.com", SPAIN_PAGE), Page("https://b.com", VENEZUELA_PAGE)]

    spain, venezuela = read_pages(pages, MUSEUMS, VALENCIA_VENEZUELA)

    assert spain == [], [i.english_name for i in spain]
    names = " ".join(normalize(i.english_name) for i in venezuela)
    assert normalize("Casa Páez") in names
    assert normalize("Casa de los Celis") in names


MADRID = City(
    name="Madrid",
    region="",
    search_name="Madrid",
    country="Spain",
    language="Spanish",
)
FOOD = next(s for s in SECTIONS if s.key == "food")


def test_the_same_food_shows_once():
    # AC-065, BR-024: Churros with chocolate ranks above Churros
    traditional = ["Churros with chocolate", "Croissant", "Bitterballen", "Churros"]
    sweets = ["Churros with chocolate", "Pain au chocolat", "Croquettes"]
    sources = [
        Source(
            f"https://{site}.com/a",
            "English",
            [item(name, n) for n, name in enumerate(names, start=1)],
        )
        for site, names in [("traditional", traditional), ("sweets", sweets)]
    ]

    titles = [normalize(i.title) for i in rank_sources(sources, FOOD, MADRID)]

    churros = [t for t in titles if "churros" in t]
    assert len(churros) == 1 and "chocolate" in churros[0], titles
    for name in ["Croissant", "Pain au chocolat", "Bitterballen", "Croquettes"]:
        assert any(normalize(name) in t for t in titles), (name, titles)
    assert len(titles) == 5, titles


# The names the Amsterdam pages gave for stroopwafels on 2026-12-23, in order.
# Opus 5.6 kept the last four of RUDIS as two stalls, and Rudi's lost first place.
STROOPWAFEL_NAMES = """\
Rudi's Original Stroopwafels; Albert Cuyp Market (Other Stalls); Lanskroon;
Croissanterie Egstorf; Noordermarkt; Dappermarkt; Melly's Stroopwafels;
Queens Stroopwafel; Albert Heijn (Fresh Bakery); Van Wonderen; Albert Cuyp Market;
The Stroopwafel Workshop; Albert Cuyp Market stroopwafel stalls;
Lanskroon Banketbakkerij; Van Wonderen Stroopwafels; Hans Egstorf;
The guy in Albert Cuypmarkt; Rudi's; Hans Egstorf Bakery; Firma Stroop;
Lanskroon Bakery; Daelmans Café; The Original Stroopwafels; Melly's;
Queens Stroopwafels; Punselie's; Original Stroopwafels;
Van Holland Stroopwafels; Bakkerij Hans Egstorf; Banketbakkerij Lanskroon;
Albert Heijn; Bakkerij Egstorf; Patisserie Holtkamp
"""
RUDIS = [
    "Rudi's Original Stroopwafels",
    "Rudi's",
    "The Original Stroopwafels",
    "Original Stroopwafels",
]


def test_a_business_under_a_shorter_name_is_the_same_business():
    # BR-003, AC-004
    names = [n.strip() for n in STROOPWAFEL_NAMES.split(";")]
    items = [item(name, n) for n, name in enumerate(names, start=1)]
    sources = [Source("https://travel.com/a", "English", items)]

    groups = group_names(sources, restaurants_section("Stroopwafel"), AMSTERDAM)

    def group(name):
        return groups.get(name_key(item(name, 1)))

    assert group(RUDIS[0]), groups
    assert {group(name) for name in RUDIS} == {group(RUDIS[0])}, groups
    for other in ["Lanskroon", "Van Wonderen", "Hans Egstorf", "Melly's"]:
        assert group(other) != group(RUDIS[0]), (other, groups)


# The Amsterdam places of 2026-12-23 whose Maps entry the name check rejected:
# the place's names, Google's entries, and the right one, or None. The entries
# beside the right one are its neighbors and namesakes.
MAPS_CASES = {
    "market": (
        ["Albert Cuyp Market", "Albert Cuypmarkt"],
        ["Albert Cuyp Markt", "Poffertjes Albert Cuyp", "Foodhallen"],
        "Albert Cuyp Markt",
    ),
    "spaced-name": (
        ["Le Laboratoire SIX7"],
        ["Le Laboratoire SIX 7", "Café de Klos"],
        "Le Laboratoire SIX 7",
    ),
    "other-words": (
        ["Upstairs Pancakes", "Pannenkoekenhuis Upstairs"],
        ["Pancakehouse Upstairs", "The Pancake Bakery"],
        "Pancakehouse Upstairs",
    ),
    "longer-name": (
        ["Bakery Ad Straathof"],
        ["Firma Ad Straathof Marktbakkerij", "Bakkerij Wolf"],
        "Firma Ad Straathof Marktbakkerij",
    ),
    "translated": (
        ["Proeflokaal A. van Wees"],
        ["A. van Wees Tasting Locality", "Proeflokaal De Admiraal"],
        "A. van Wees Tasting Locality",
    ),
    "stall": (
        ["Albert Cuyp Market poffertjes stall"],
        ["Poffertjes Albert Cuyp", "Albert Cuyp Markt", "Rudi's Stroopwafels"],
        "Poffertjes Albert Cuyp",
    ),
    # Google didn't return the right entry
    "same-food": (
        ["Stamppot Amsterdam"],
        ["Moeders", "The Pantry", "Haesje Claes"],
        None,
    ),
    # Controls: the right entry is removed
    "no-market": (
        ["Albert Cuyp Market", "Albert Cuypmarkt"],
        ["Poffertjes Albert Cuyp", "Foodhallen", "Flower Market"],
        None,
    ),
    "no-hall": (
        ["Foodhallen"],
        ["Food Center Amsterdam", "De Hallen Studios", "Albert Cuyp Markt"],
        None,
    ),
    "no-flower-market": (
        ["Flower Market", "Bloemenmarkt"],
        ["Albert Cuyp Markt", "Noordermarkt", "The Flower Shop"],
        None,
    ),
}


@pytest.mark.parametrize("case", MAPS_CASES)
def test_opus_picks_the_maps_entry_that_is_the_place(case):
    # AC-071, BR-021, BR-009
    names, entries, right = MAPS_CASES[case]

    picked = match_entry(names, entries, AMSTERDAM)

    assert (None if picked is None else entries[picked]) == right
