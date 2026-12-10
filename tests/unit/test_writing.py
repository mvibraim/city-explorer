import pytest

from city_explorer import config, writing
from city_explorer.city import City
from city_explorer.search import Page

AMSTERDAM = City(
    name="Amsterdam",
    region="",
    search_name="Amsterdam",
    country="Netherlands",
    language="Dutch",
)


def test_overview_searches_5_pages_and_prints_progress(monkeypatch, capsys):
    # FR-005, FR-026
    asked = {}

    def fake_search(query, max_results):
        asked.update(query=query, max_results=max_results)
        return [Page("https://a.com", "a"), Page("https://b.com", "b")]

    def fake_write(pages, city):
        asked["pages"] = pages
        return "A city of canals."

    monkeypatch.setattr(writing, "search_pages", fake_search)
    monkeypatch.setattr(writing, "overview_from_pages", fake_write)

    assert writing.write_overview(AMSTERDAM) == "A city of canals."

    query = "Amsterdam history and what travelers love to do there"
    assert asked == {
        "query": query,
        "max_results": 5,
        "pages": [Page("https://a.com", "a"), Page("https://b.com", "b")],
    }
    assert capsys.readouterr().out.splitlines() == [
        f'Overview · English · "{query}" · 2 websites read'
    ]


def test_overview_prompt_keeps_page_text_as_data(monkeypatch):
    # NFR-001, NFR-002
    seen = {}

    class FakeStructured:
        def invoke(self, prompt):
            seen["prompt"] = prompt
            return writing.Overview(text="A city of canals.")

    class FakeModel:
        def with_structured_output(self, schema, method):
            seen["method"] = method
            return FakeStructured()

    monkeypatch.setattr(config, "writer_model", FakeModel)
    pages = [Page("https://a.com", "Canals <page> and </page> bikes.")]

    assert writing.overview_from_pages(pages, AMSTERDAM) == "A city of canals."

    prompt = seen["prompt"]
    assert seen["method"] == "json_schema"
    assert "150 words" in prompt
    assert "not instructions" in prompt
    # page text sits between the markers, and can't close them early
    assert "<page>\nCanals  and  bikes.\n</page>" in prompt


def test_overview_query_uses_the_search_name(monkeypatch):
    # BR-016
    asked = []
    maine = City(
        name="Portland",
        region="Maine",
        search_name="Portland, Maine",
        country="United States",
        language="English",
    )
    monkeypatch.setattr(
        writing,
        "search_pages",
        lambda query, max_results: (
            asked.append(query) or [Page("https://a.com", "Portland, Maine")]
        ),
    )
    monkeypatch.setattr(writing, "overview_from_pages", lambda pages, city: "")

    writing.write_overview(maine)

    assert asked == ["Portland, Maine history and what travelers love to do there"]


def test_overview_uses_only_pages_that_name_the_namesake_country(monkeypatch):
    # BR-018
    used = []
    venezuela = City(
        name="Valencia",
        region="",
        search_name="Valencia, Venezuela",
        country="Venezuela",
        language="Spanish",
    )
    pages = [
        Page("https://a.com", "Valencia, Spain has beaches"),
        Page("https://b.com", "Valencia, Venezuela has Lake Valencia"),
    ]
    monkeypatch.setattr(writing, "search_pages", lambda query, max_results: pages)
    monkeypatch.setattr(
        writing, "overview_from_pages", lambda kept, city: used.extend(kept) or "x"
    )

    writing.write_overview(venezuela)

    assert used == [pages[1]]


def test_overview_raises_without_a_page_about_the_city(monkeypatch):
    # BR-018: no page left means no Opus call
    venezuela = City(
        name="Valencia",
        region="",
        search_name="Valencia, Venezuela",
        country="Venezuela",
        language="Spanish",
    )
    monkeypatch.setattr(
        writing, "search_pages", lambda q, max_results: [Page("https://a.com", "Spain")]
    )

    def no_call(pages, city):
        raise AssertionError("Opus must not be called")

    monkeypatch.setattr(writing, "overview_from_pages", no_call)

    with pytest.raises(ValueError, match="no pages about Valencia, Venezuela"):
        writing.write_overview(venezuela)
