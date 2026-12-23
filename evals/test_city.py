"""Finding the city with the real Opus model (AC-010, AC-011).

These cases also check that `effort` and `method="json_schema"` work through
LangChain with Claude Opus 5.6 (ADR-0018).
"""

import pytest

from city_explorer.city import find_cities


def test_valencia_lists_spain_and_venezuela():
    # AC-010, AC-034
    by_country = {city.country: city for city in find_cities("Valencia")}
    assert {"Spain", "Venezuela"} <= by_country.keys()
    assert by_country["Spain"].search_name == "Valencia"
    venezuela = by_country["Venezuela"].search_name
    assert venezuela.startswith("Valencia,") and venezuela != "Valencia"


def test_portland_lists_oregon_and_maine():
    # AC-033
    cities = [c for c in find_cities("Portland") if c.country == "United States"]
    by_region = {city.region: city for city in cities}
    assert {"Oregon", "Maine"} <= by_region.keys()
    assert len({city.label() for city in cities}) == len(cities)
    assert by_region["Maine"].search_name == "Portland, Maine"


def test_amsterdam_is_one_dutch_city():
    cities = find_cities("Amsterdam")
    assert [
        (c.name, c.region, c.search_name, c.country, c.language) for c in cities
    ] == [("Amsterdam", "", "Amsterdam", "Netherlands", "Dutch")]


@pytest.mark.parametrize(
    "name, country", [("Dubrovnik", "Croatia"), ("Hallstatt", "Austria")]
)
def test_small_cities_travelers_visit_are_found(name, country):
    # AC-035: a small city isn't turned away for its size (A-041).
    cities = find_cities(name)
    assert [(c.name, c.country) for c in cities] == [(name, country)]


@pytest.mark.parametrize(
    "name, country, language",
    [
        ("Barcelona", "Spain", "Spanish"),
        ("Brussels", "Belgium", "French"),
        ("Montreal", "Canada", "French"),
        ("London", "United Kingdom", "English"),
    ],
)
def test_language_of_local_pages(name, country, language):
    # AC-017, A-043: the language most of the city's local travel pages use.
    # Other cities of the name, such as London, Ontario, may be listed too.
    by_country = {city.country: city for city in find_cities(name)}
    assert by_country[country].language == language


def test_made_up_name_finds_no_city():
    assert find_cities("Zorblaxville") == []
