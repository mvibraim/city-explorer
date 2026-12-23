import threading
import time
from pathlib import Path

import pytest
from langsmith import get_current_run_tree, tracing_context

from city_explorer import cache, cli, config
from city_explorer.city import City
from city_explorer.guide import Item, Photo

AMSTERDAM = City(
    name="Amsterdam",
    region="",
    search_name="Amsterdam",
    country="Netherlands",
    language="Dutch",
)
VALENCIA_SPAIN = City(
    name="Valencia",
    region="",
    search_name="Valencia",
    country="Spain",
    language="Spanish",
)
VALENCIA_VENEZUELA = City(
    name="Valencia",
    region="",
    search_name="Valencia, Venezuela",
    country="Venezuela",
    language="Spanish",
)


@pytest.fixture(autouse=True)
def in_tmp_path(monkeypatch, tmp_path):
    """`main` writes its log file under the current folder."""
    monkeypatch.chdir(tmp_path)


@pytest.fixture(autouse=True)
def researched(monkeypatch):
    """Stub the research and record the sections researched, and for which city."""
    asked = []

    def fake_research_section(section, city, shown=None):
        if shown:
            shown()
        asked.append((section.key, city.label()))
        return [Item("Rijksmuseum", "Dutch art.")] if section.key == "museums" else []

    def fake_research_food(section, city):
        asked.append((section.key, city.label()))
        return []

    monkeypatch.setattr(cli, "research_section", fake_research_section)
    monkeypatch.setattr(cli, "research_food", fake_research_food)
    monkeypatch.setattr(cli, "write_overview", lambda city: f"About {city.name}.")
    monkeypatch.setattr(cli, "city_photos", lambda city: [CITY_PHOTO])
    return asked


CITY_PHOTO = Photo("data:image/jpeg;base64,anBlZw==", "Jan de Vries")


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
    assert saved[0].title == AMSTERDAM.label()  # FR-005
    assert "Guide saved to" in out
    assert "amsterdam-2026-12-07.pdf" in out
    assert "Empty sections:" in out
    assert "- Soccer stadiums" in out
    assert "- Bars, parties, concerts and festivals" in out
    assert "  - Museums\n" not in out  # not listed as empty


OTHER_SECTIONS = {
    "food",
    "places_to_eat",
    "museums",
    "gifts",
    "sunset_spots",
    "bars",
    "neighborhoods",
    "stadiums",
    "tips",
}


def test_researched_sections_fill_the_guide(monkeypatch, saved, researched):
    stub_find_cities(monkeypatch, [AMSTERDAM])

    assert cli.main(["Amsterdam"]) == 0

    # all ten run together, in any order (NFR-020)
    keys = [key for key, _ in researched]
    assert sorted(keys) == sorted(OTHER_SECTIONS | {"attractions"})
    museums = next(s for s in saved[0].sections if s.section.key == "museums")
    assert museums.items == [Item("Rijksmuseum", "Dutch art.")]


def test_the_other_sections_are_researched_together(monkeypatch, saved):
    # S15: two sections that each wait for the other only finish when they run
    # at the same time; one after the other, the wait times out and they fail.
    stub_find_cities(monkeypatch, [AMSTERDAM])
    both_started = threading.Barrier(2, timeout=5)

    def research_section(section, city, shown=None):
        if section.key in ("museums", "sunset_spots"):
            both_started.wait()
        if shown:
            shown()
        return [Item(f"{section.key} item", "")]

    monkeypatch.setattr(cli, "research_section", research_section)

    assert cli.main(["Amsterdam"]) == 0

    failed = [s.section.key for s in saved[0].sections if s.research_failed]
    assert failed == []


def test_the_overview_and_city_photos_run_with_the_sections(monkeypatch, saved):
    # S15: the overview, the city photos and a section all run at once.
    stub_find_cities(monkeypatch, [AMSTERDAM])
    all_started = threading.Barrier(3, timeout=5)

    def write_overview(city):
        all_started.wait()
        return "About Amsterdam."

    def city_photos(city):
        all_started.wait()
        return [CITY_PHOTO]

    def research_section(section, city, shown=None):
        if section.key == "museums":
            all_started.wait()
        if shown:
            shown()
        return []

    monkeypatch.setattr(cli, "write_overview", write_overview)
    monkeypatch.setattr(cli, "city_photos", city_photos)
    monkeypatch.setattr(cli, "research_section", research_section)

    assert cli.main(["Amsterdam"]) == 0

    assert saved[0].overview == "About Amsterdam."
    assert saved[0].photos == [CITY_PHOTO]
    museums = next(s for s in saved[0].sections if s.section.key == "museums")
    assert not museums.research_failed


def test_attractions_start_before_the_other_sections_finish(monkeypatch, saved):
    # NFR-020, AC-047: museums only finish once attractions have started.
    stub_find_cities(monkeypatch, [AMSTERDAM])
    attractions_started = threading.Event()

    def research_section(section, city, shown=None):
        if section.key == "attractions":
            attractions_started.set()
        if section.key == "museums" and not attractions_started.wait(timeout=5):
            raise TimeoutError("attractions haven't started")
        if shown:
            shown()
        return []

    monkeypatch.setattr(cli, "research_section", research_section)

    assert cli.main(["Amsterdam"]) == 0

    failed = [s.section.key for s in saved[0].sections if s.research_failed]
    assert failed == []


def test_attractions_check_repeats_only_after_every_other_section_finishes(
    monkeypatch, saved
):
    # BR-012, AC-047: the repeat check needs every other section's items.
    stub_find_cities(monkeypatch, [AMSTERDAM])
    finished = []
    at_check = {}

    def other_section(key):
        time.sleep(0.05)  # still busy when attractions reach their check
        finished.append(key)
        return [Item(f"{key} item", "")]

    def research_section(section, city, shown=None):
        if not shown:
            return other_section(section.key)
        titles = shown()
        at_check.update(finished=set(finished), titles=set(titles))
        return []

    monkeypatch.setattr(cli, "research_section", research_section)
    monkeypatch.setattr(cli, "research_food", lambda s, c: other_section("food"))

    assert cli.main(["Amsterdam"]) == 0

    assert at_check["finished"] == OTHER_SECTIONS
    # tips don't count as shown
    assert at_check["titles"] == {f"{key} item" for key in OTHER_SECTIONS - {"tips"}}


def test_the_workers_are_set_in_config():
    # S15: each section already reads 8 pages at a time, so few sections at once.
    assert config.RESEARCH_WORKERS == 4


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


def test_the_guide_gets_the_city_photos(monkeypatch, saved):
    # FR-005, AC-001
    stub_find_cities(monkeypatch, [AMSTERDAM])

    assert cli.main(["Amsterdam"]) == 0

    assert saved[0].photos == [CITY_PHOTO]


def test_failed_city_photos_leave_the_opening_without_them(monkeypatch, capsys, saved):
    stub_find_cities(monkeypatch, [AMSTERDAM])

    def city_photos(city):
        raise RuntimeError("GOOGLE_MAPS_API_KEY is not set")

    monkeypatch.setattr(cli, "city_photos", city_photos)

    assert cli.main(["Amsterdam"]) == 0

    assert saved[0].photos == []
    assert "City photos · failed: GOOGLE_MAPS_API_KEY" in capsys.readouterr().out


def test_items_short_of_photos_are_listed(monkeypatch, capsys, saved):
    # FR-022, FR-023, AC-013: an item with 0, 1 or 2 photos still shows, and the
    # terminal lists it with its count. An item with 3 isn't listed.
    stub_find_cities(monkeypatch, [AMSTERDAM])
    found = {
        "museums": [
            Item("NEMO Science Museum", ""),
            Item("Van Gogh Museum", "", photos=[CITY_PHOTO]),
            Item("Anne Frank House", "", photos=[CITY_PHOTO] * 2),
            Item("Rijksmuseum", "", photos=[CITY_PHOTO] * 3),
        ],
        "tips": [Item("Bike lanes", "Keep out of the bike lanes.")],
    }

    def research_food(section, city):
        return [Item("Apple pie", "", restaurants=[Item("Winkel 43")])]

    def research_section(section, city, shown=None):
        if shown:
            shown()
        return found.get(section.key, [])

    monkeypatch.setattr(cli, "research_food", research_food)
    monkeypatch.setattr(cli, "research_section", research_section)

    assert cli.main(["Amsterdam"]) == 0

    out = capsys.readouterr().out
    museums = next(s for s in saved[0].sections if s.section.key == "museums")
    assert len(museums.items) == 4
    assert "Items with fewer than 3 photos:" in out
    assert "  - Museums · NEMO Science Museum (0 of 3)" in out
    assert "  - Museums · Van Gogh Museum (1 of 3)" in out
    assert "  - Museums · Anne Frank House (2 of 3)" in out
    assert "  - Food · Apple pie (0 of 3)" in out
    assert "Rijksmuseum" not in out
    assert "Winkel 43" not in out  # restaurants show their names only
    assert "Bike lanes" not in out  # tips have no photo (FR-019)


def test_failed_research_leaves_the_section_empty_and_is_listed(
    monkeypatch, capsys, saved
):
    # AC-012: the other sections and the PDF still go ahead.
    stub_find_cities(monkeypatch, [AMSTERDAM])

    def research_section(section, city, shown=None):
        if section.key == "stadiums":
            raise RuntimeError("search service unavailable")
        if shown:
            shown()
        return [Item("Rijksmuseum", "Dutch art.")]

    monkeypatch.setattr(cli, "research_section", research_section)

    assert cli.main(["Amsterdam"]) == 0

    stadiums = next(s for s in saved[0].sections if s.section.key == "stadiums")
    assert stadiums.items == []
    out = capsys.readouterr().out
    assert "Soccer stadiums · research failed: search service unavailable" in out
    assert "  - Soccer stadiums (research failed)" in out
    assert "  - Museums\n" not in out  # not listed as empty


def test_attractions_get_the_items_shown_in_other_sections(monkeypatch, saved):
    # BR-004, BR-012, AC-020
    stub_find_cities(monkeypatch, [AMSTERDAM])
    found = {
        "places_to_eat": [Item("De Kas", "")],
        "museums": [Item("Rijksmuseum", "")],
        "sunset_spots": [Item("LuminAir", "")],
        "bars": [Item("LuminAir", ""), Item("Waterhole", "")],
    }
    given = {}

    def research_section(section, city, shown=None):
        given[section.key] = shown() if shown else None
        return found.get(section.key, [Item("Dam Square", "")])

    monkeypatch.setattr(cli, "research_section", research_section)

    assert cli.main(["Amsterdam"]) == 0

    assert given["attractions"] == [
        "De Kas",  # places to eat
        "Rijksmuseum",
        "Dam Square",  # gifts
        "LuminAir",
        "LuminAir",
        "Waterhole",
        "Dam Square",  # neighborhoods
        "Dam Square",  # stadiums
    ]  # tips don't count as shown
    assert all(shown is None for key, shown in given.items() if key != "attractions")
    sections = {s.section.key: s.items for s in saved[0].sections}
    # the same item may stay in both sunset spots and bars
    assert sections["sunset_spots"][0] == sections["bars"][0]


def test_attractions_leave_out_dishes_and_restaurants(monkeypatch, saved):
    # BR-012: attractions wait for food too, which counts as shown.
    stub_find_cities(monkeypatch, [AMSTERDAM])
    given = {}

    def research_food(section, city):
        return [Item("Apple pie", "", restaurants=[Item("Winkel 43")])]

    def research_section(section, city, shown=None):
        given[section.key] = shown() if shown else None
        return []

    monkeypatch.setattr(cli, "research_food", research_food)
    monkeypatch.setattr(cli, "research_section", research_section)

    assert cli.main(["Amsterdam"]) == 0

    assert given["attractions"] == ["Apple pie", "Winkel 43"]


def test_attractions_leave_out_gifts(monkeypatch, saved):
    # BR-012, AC-053: gifts count as shown; a gift may repeat a dish (BR-004)
    stub_find_cities(monkeypatch, [AMSTERDAM])
    given = {}

    def research_food(section, city):
        return [Item("Stroopwafel", "")]

    def research_section(section, city, shown=None):
        given[section.key] = shown() if shown else None
        return [Item("Stroopwafel", "")] if section.key == "gifts" else []

    monkeypatch.setattr(cli, "research_food", research_food)
    monkeypatch.setattr(cli, "research_section", research_section)

    assert cli.main(["Amsterdam"]) == 0

    assert given["attractions"] == ["Stroopwafel", "Stroopwafel"]  # food, gifts
    sections = {s.section.key: s.items for s in saved[0].sections}
    assert sections["food"] == sections["gifts"] == [Item("Stroopwafel", "")]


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


def test_the_list_tells_two_cities_of_one_country_apart(monkeypatch, capsys, saved):
    # AC-033
    oregon = City(
        name="Portland",
        region="Oregon",
        search_name="Portland, Oregon",
        country="United States",
        language="English",
    )
    maine = City(
        name="Portland",
        region="Maine",
        search_name="Portland, Maine",
        country="United States",
        language="English",
    )
    stub_find_cities(monkeypatch, [oregon, maine])
    monkeypatch.setattr("builtins.input", lambda prompt: "2")

    assert cli.main(["Portland"]) == 0

    out = capsys.readouterr().out
    assert "1. Portland, Oregon, United States" in out
    assert "2. Portland, Maine, United States" in out
    assert "Guide for Portland, Maine, United States" in out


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


@pytest.mark.parametrize(
    ("seconds", "time_shown"),
    [(623, "10 min 23 s"), (60, "1 min 0 s"), (46.4, "46 s")],
)
def test_the_summary_line_shows_the_time_and_each_services_answers(seconds, time_shown):
    # AC-031
    counts = {
        "Claude": {"asked": 32, "cached": 380},
        "Tavily": {"asked": 0, "cached": 41},
        "Google": {"asked": 0, "cached": 120},
    }

    assert cli.summary_line(seconds, counts) == (
        f"Run time {time_shown} · Claude 32 asked, 380 from the cache"
        " · Tavily 0 asked, 41 from the cache"
        " · Google 0 asked, 120 from the cache"
    )


def research_that_looks_up_answers(section, city, shown=None):
    """Looks in the cache once, as the museums' search would."""
    if shown:
        shown()
    if section.key == "museums":
        cache.load("search", ["museums"])
    return []


def test_the_run_ends_with_its_time_and_service_calls(monkeypatch, capsys, saved):
    # AC-031: after the lists, and before the log's path.
    stub_find_cities(monkeypatch, [AMSTERDAM])
    monkeypatch.setattr(cli, "research_section", research_that_looks_up_answers)
    cache.load("search", ["an earlier run"])  # not counted in this run

    assert cli.main(["Amsterdam"]) == 0

    lines = capsys.readouterr().out.splitlines()
    assert lines[-2] == (
        "Run time 0 s · Claude 0 asked, 0 from the cache"
        " · Tavily 1 asked, 0 from the cache"
        " · Google 0 asked, 0 from the cache"
    )
    assert lines[-1].startswith("Log saved to")


def test_the_runs_trace_holds_the_same_figures(monkeypatch, saved):
    # AC-031
    runs = []

    def find_cities(name):
        runs.append(get_current_run_tree())  # not traced once stubbed: main's run
        return [AMSTERDAM]

    monkeypatch.setattr(cli, "find_cities", find_cities)
    monkeypatch.setattr(cli, "research_section", research_that_looks_up_answers)

    with tracing_context(enabled="local"):
        assert cli.main(["Amsterdam"]) == 0

    [run] = runs
    assert run.name == "main"
    figures = {
        "run_seconds": 0,
        "claude_asked": 0,
        "claude_cached": 0,
        "tavily_asked": 1,
        "tavily_cached": 0,
        "google_asked": 0,
        "google_cached": 0,
    }
    assert figures.items() <= run.metadata.items()


def test_a_run_with_no_guide_shows_no_summary(monkeypatch, capsys, saved):
    # AC-031 is about a saved PDF.
    stub_find_cities(monkeypatch, [])

    cli.main(["Zorblaxville"])

    assert "Run time" not in capsys.readouterr().out
