"""Finding the city with the real Opus model (AC-010, AC-011).

These cases also check that `effort` and `method="json_schema"` work through
LangChain with Claude 5.5 (ADR-0002).
"""

from city_explorer.city import find_cities


def test_valencia_lists_spain_and_venezuela():
    countries = {city.country for city in find_cities("Valencia")}
    assert {"Spain", "Venezuela"} <= countries


def test_amsterdam_is_one_dutch_city():
    cities = find_cities("Amsterdam")
    assert [(c.name, c.country, c.language) for c in cities] == [
        ("Amsterdam", "Netherlands", "Dutch")
    ]


def test_made_up_name_finds_no_city():
    assert find_cities("Zorblaxville") == []
