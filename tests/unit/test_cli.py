from pathlib import Path

import pytest

from city_explorer import cli
from city_explorer.city import City
from city_explorer.guide import Item

AMSTERDAM = City(name="Amsterdam", country="Netherlands", language="Dutch")
VALENCIA_SPAIN = City(name="Valencia", country="Spain", language="Spanish")
VALENCIA_VENEZUELA = City(name="Valencia", country="Venezuela", language="Spanish")


@pytest.fixture(autouse=True)
def researched(monkeypatch):
    """Stub the research and record the sections researched, and for which city."""
    asked = []

    def fake_research_section(section, city, shown=()):
        asked.append((section.key, city.label()))
        return [Item("Rijksmuseum", "Dutch art.")] if section.key == "museums" else []

    def fake_research_food(section, city):
        asked.append((section.key, city.label()))
        return []

    monkeypatch.setattr(cli, "research_section", fake_research_section)
    monkeypatch.setattr(cli, "research_food", fake_research_food)
    monkeypatch.setattr(cli, "write_overview", lambda city: f"About {city.name}.")
    return asked


@pytest.fixture
def saved(monkeypatch):
    """Stub the PDF writer and collect the guides it would save."""
    guides = []

    def fake_write_pdf(guide, folder):
        guides.append(guide)
        return Path(f"guides/{guide.city.lower()}-2026-12-07.pdf")

    monkeypatch.setattr(cli, "write_pdf", fake_write_pdf)
    return guides


def stub_find_cities(monkeypatch, cities):
    """Stub the Claude lookup and record the names it was asked about."""
    asked = []

    def fake_find_cities(name):
        asked.append(name)
        return cities

    monkeypatch.setattr(cli, "find_cities", fake_find_cities)
    return asked


def test_cli_prints_pdf_location_and_empty_sections(monkeypatch, capsys, saved):
    stub_find_cities(monkeypatch, [AMSTERDAM])

    assert cli.main(["Amsterdam"]) == 0

    out = capsys.readouterr().out
    assert saved[0].city == "Amsterdam"
    assert "Guide saved to" in out
    assert "amsterdam-2026-12-07.pdf" in out
    assert "Empty sections:" in out
    assert "- Soccer stadiums" in out
    assert "- Bars, parties, concerts and festivals" in out
    assert "- Museums" not in out


RESEARCHED_SECTIONS = [  # attractions last, so it can leave out repeats (BR-012)
    "food",
    "museums",
    "sunset_spots",
    "bars",
    "neighborhoods",
    "stadiums",
    "tips",
    "attractions",
]


def test_researched_sections_fill_the_guide(monkeypatch, saved, researched):
    stub_find_cities(monkeypatch, [AMSTERDAM])

    assert cli.main(["Amsterdam"]) == 0

    assert [key for key, _ in researched] == RESEARCHED_SECTIONS
    museums = next(s for s in saved[0].sections if s.section.key == "museums")
    assert museums.items == [Item("Rijksmuseum", "Dutch art.")]


def test_the_guide_gets_its_overview(monkeypatch, saved):
    # FR-005
    stub_find_cities(monkeypatch, [AMSTERDAM])

    assert cli.main(["Amsterdam"]) == 0

    assert saved[0].overview == "About Amsterdam."


def test_a_failed_overview_leaves_it_empty(monkeypatch, capsys, saved):
    stub_find_cities(monkeypatch, [AMSTERDAM])

    def write_overview(city):
        raise RuntimeError("search service unavailable")

    monkeypatch.setattr(cli, "write_overview", write_overview)

    assert cli.main(["Amsterdam"]) == 0

    assert saved[0].overview == ""
    assert (
        "Overview · writing failed: search service unavailable"
        in capsys.readouterr().out
    )


def test_failed_research_leaves_the_section_empty_and_is_listed(
    monkeypatch, capsys, saved
):
    # AC-012: the other sections and the PDF still go ahead.
    stub_find_cities(monkeypatch, [AMSTERDAM])

    def research_section(section, city, shown=()):
        if section.key == "stadiums":
            raise RuntimeError("search service unavailable")
        return [Item("Rijksmuseum", "Dutch art.")]

    monkeypatch.setattr(cli, "research_section", research_section)

    assert cli.main(["Amsterdam"]) == 0

    stadiums = next(s for s in saved[0].sections if s.section.key == "stadiums")
    assert stadiums.items == []
    out = capsys.readouterr().out
    assert "Soccer stadiums · research failed: search service unavailable" in out
    assert "  - Soccer stadiums (research failed)" in out
    assert "  - Museums" not in out


def test_attractions_get_the_items_shown_in_other_sections(monkeypatch, saved):
    # BR-004, BR-012, AC-020
    stub_find_cities(monkeypatch, [AMSTERDAM])
    found = {
        "museums": [Item("Rijksmuseum", "")],
        "sunset_spots": [Item("LuminAir", "")],
        "bars": [Item("LuminAir", ""), Item("Waterhole", "")],
    }
    given = {}

    def research_section(section, city, shown=()):
        given[section.key] = list(shown)
        return found.get(section.key, [Item("Dam Square", "")])

    monkeypatch.setattr(cli, "research_section", research_section)

    assert cli.main(["Amsterdam"]) == 0

    assert list(given)[-1] == "attractions"
    assert given["attractions"] == [
        "Rijksmuseum",
        "LuminAir",
        "LuminAir",
        "Waterhole",
        "Dam Square",  # neighborhoods
        "Dam Square",  # stadiums
    ]  # tips don't count as shown
    assert all(shown == [] for key, shown in given.items() if key != "attractions")
    sections = {s.section.key: s.items for s in saved[0].sections}
    # the same item may stay in both sunset spots and bars
    assert sections["sunset_spots"][0] == sections["bars"][0]


def test_attractions_leave_out_dishes_and_restaurants(monkeypatch, saved):
    # BR-012: food is researched before attractions, and counts as shown.
    stub_find_cities(monkeypatch, [AMSTERDAM])
    given = {}

    def research_food(section, city):
        return [Item("Apple pie", "", restaurants=[Item("Winkel 43")])]

    def research_section(section, city, shown=()):
        given[section.key] = list(shown)
        return []

    monkeypatch.setattr(cli, "research_food", research_food)
    monkeypatch.setattr(cli, "research_section", research_section)

    assert cli.main(["Amsterdam"]) == 0

    assert given["attractions"] == ["Apple pie", "Winkel 43"]


def test_practical_tips_dont_count_as_shown():
    # BR-012: a tip that names an attraction leaves it in attractions.
    guide = cli.empty_guide("Amsterdam", None)
    for part in guide.sections:
        part.items = [Item(f"{part.section.key} item", "")]

    shown = cli.shown_elsewhere(guide)

    assert "tips item" not in shown
    assert "attractions item" not in shown
    assert "museums item" in shown and "food item" in shown


def test_ambiguous_name_lists_cities_and_uses_the_choice(monkeypatch, capsys, saved):
    # AC-010
    stub_find_cities(monkeypatch, [VALENCIA_SPAIN, VALENCIA_VENEZUELA])
    answers = iter(["7", "two", "2"])  # two bad answers, then a valid one
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))

    assert cli.main(["Valencia"]) == 0

    out = capsys.readouterr().out
    assert "1. Valencia, Spain" in out
    assert "2. Valencia, Venezuela" in out
    assert len(saved) == 1
    assert saved[0].city == "Valencia"
    assert "Guide for Valencia, Venezuela" in out


def test_unknown_city_explains_and_creates_no_pdf(monkeypatch, capsys, saved):
    # AC-011
    stub_find_cities(monkeypatch, [])

    assert cli.main(["Zorblaxville"]) != 0

    out = capsys.readouterr().out
    assert 'No city found for "Zorblaxville"' in out
    assert saved == []


def test_research_starts_only_after_the_choice(monkeypatch, saved, researched):
    # AC-010: research is for the chosen city
    stub_find_cities(monkeypatch, [VALENCIA_SPAIN, VALENCIA_VENEZUELA])
    monkeypatch.setattr("builtins.input", lambda prompt: "1")

    assert cli.main(["Valencia"]) == 0

    assert {city for _, city in researched} == {"Valencia, Spain"}


def test_city_and_country_is_passed_on_and_one_match_continues(
    monkeypatch, capsys, saved
):
    asked = stub_find_cities(monkeypatch, [VALENCIA_SPAIN])

    def no_input(prompt):
        raise AssertionError("one match must not ask the traveler")

    monkeypatch.setattr("builtins.input", no_input)

    assert cli.main(["Valencia, Spain"]) == 0

    assert asked == ["Valencia, Spain"]
    assert saved[0].city == "Valencia"
