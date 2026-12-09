"""S14: Opus's judgment and writing calls are cached on disk like the page
reads (ADR-0006): the second identical call is served from the cache, and a
changed prompt calls Opus again."""

import pytest
from pydantic import Field

from city_explorer import city, names, tips, writing
from city_explorer.city import City, CityMatches
from city_explorer.extract import ExtractedItem
from city_explorer.names import NameGroup, NameGroups, Repeats
from city_explorer.rank import Name, Source, name_key
from city_explorer.search import Page
from city_explorer.sections import SECTIONS

AMSTERDAM = City(
    name="Amsterdam",
    region="",
    search_name="Amsterdam",
    country="Netherlands",
    language="Dutch",
)
ROTTERDAM = City(
    name="Rotterdam",
    region="",
    search_name="Rotterdam",
    country="Netherlands",
    language="Dutch",
)
NEIGHBORHOODS = next(s for s in SECTIONS if s.key == "neighborhoods")


@pytest.fixture(autouse=True)
def disk(disk_cache):
    return disk_cache


def counting_writer(monkeypatch, module, answer):
    """Stub Opus in `module`; returns the list of prompts it was sent."""
    prompts = []

    class FakeStructured:
        def invoke(self, prompt):
            prompts.append(prompt)
            return answer

    class FakeModel:
        def with_structured_output(self, schema, method):
            return FakeStructured()

    monkeypatch.setattr(module, "writer_model", FakeModel)
    return prompts


def item(name):
    return ExtractedItem(
        english_name=name, local_name=name, position=None, description=""
    )


def test_find_cities_is_cached(monkeypatch):
    prompts = counting_writer(monkeypatch, city, CityMatches(cities=[AMSTERDAM]))

    assert city.find_cities("Amsterdam") == [AMSTERDAM]
    assert city.find_cities("Amsterdam") == [AMSTERDAM]
    assert len(prompts) == 1

    city.find_cities("Rotterdam")
    assert len(prompts) == 2


def test_group_names_is_cached(monkeypatch):
    answer = NameGroups(
        groups=[NameGroup(english_name="Jordaan", local_name="Jordaan", members=[1])]
    )
    prompts = counting_writer(monkeypatch, names, answer)
    sources = [Source("https://a.com", "English", [item("Jordaan")])]

    expected = {name_key(item("Jordaan")): Name("Jordaan", "Jordaan")}
    assert names.group_names(sources, NEIGHBORHOODS, AMSTERDAM) == expected
    assert names.group_names(sources, NEIGHBORHOODS, AMSTERDAM) == expected
    assert len(prompts) == 1

    names.group_names(sources, NEIGHBORHOODS, ROTTERDAM)
    assert len(prompts) == 2


def test_same_as_shown_is_cached(monkeypatch):
    prompts = counting_writer(monkeypatch, names, Repeats(numbers=[1]))
    titles = ["Anne Frank Huis", "Damrak"]
    shown = ["Anne Frank House"]

    assert names.same_as_shown(titles, shown, AMSTERDAM) == ["Anne Frank Huis"]
    assert names.same_as_shown(titles, shown, AMSTERDAM) == ["Anne Frank Huis"]
    assert len(prompts) == 1

    names.same_as_shown(titles, ["Dam Square"], AMSTERDAM)
    assert len(prompts) == 2


def test_review_tips_is_cached(monkeypatch):
    verdict = tips.TipVerdict(
        number=1,
        practical=True,
        specific=True,
        clear_on_its_own=True,
        repeats=None,
        reason="Because.",
    )
    answer = tips.TipsReview(tips=[verdict], kinds=["sightseeing"])
    prompts = counting_writer(monkeypatch, tips, answer)

    assert tips.review_tips(["Book ahead."], AMSTERDAM) == answer
    assert tips.review_tips(["Book ahead."], AMSTERDAM) == answer
    assert len(prompts) == 1

    tips.review_tips(["Rent a bike."], AMSTERDAM)
    assert len(prompts) == 2


def test_the_overview_is_cached(monkeypatch):
    prompts = counting_writer(monkeypatch, writing, writing.Overview(text="Canals."))
    pages = [Page("https://a.com", "Canals and bikes.")]

    assert writing.overview_from_pages(pages, AMSTERDAM) == "Canals."
    assert writing.overview_from_pages(pages, AMSTERDAM) == "Canals."
    assert len(prompts) == 1

    writing.overview_from_pages([Page("https://b.com", "Museums.")], AMSTERDAM)
    assert len(prompts) == 2


def test_the_key_holds_the_model_and_effort(monkeypatch):
    prompts = counting_writer(monkeypatch, city, CityMatches(cities=[AMSTERDAM]))
    city.find_cities("Amsterdam")

    monkeypatch.setattr(city, "WRITER_EFFORT", "high")
    city.find_cities("Amsterdam")

    assert len(prompts) == 2


def test_a_changed_schema_misses_the_cache(monkeypatch):
    prompts = counting_writer(monkeypatch, city, CityMatches(cities=[AMSTERDAM]))
    city.find_cities("Amsterdam")

    # The schema is sent to Claude with the prompt, so a new field description
    # is a new question, even with the same prompt.
    class Described(CityMatches):
        cities: list[City] = Field(description="Another description.")

    monkeypatch.setattr(city, "CityMatches", Described)
    city.find_cities("Amsterdam")

    assert len(prompts) == 2
