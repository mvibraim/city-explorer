import pytest

from city_explorer import research
from city_explorer.city import City
from city_explorer.extract import ExtractedItem
from city_explorer.rank import Name, name_key
from city_explorer.search import Page
from city_explorer.sections import SECTIONS

AMSTERDAM = City(name="Amsterdam", country="Netherlands", language="Dutch")
LONDON = City(name="London", country="United Kingdom", language="English")
MUSEUMS = next(s for s in SECTIONS if s.key == "museums")


def ranked(*names):
    return [
        ExtractedItem(
            english_name=n, local_name=n, position=p, description=f"About {n}"
        )
        for p, n in enumerate(names, start=1)
    ]


@pytest.fixture
def services(monkeypatch):
    """Stub Tavily and Claude; record the queries asked."""
    calls = {"translated": [], "searched": []}

    def fake_translate(query, language):
        calls["translated"].append((query, language))
        return "beste musea in Amsterdam"

    results = {
        "best museums to visit in Amsterdam": [
            Page("https://en1.com/a", "en1"),
            Page("https://shared.com/en", "shared-en"),
        ],
        "beste musea in Amsterdam": [
            Page("https://shared.com/nl", "shared-nl"),
            Page("https://nl1.nl/a", "nl1"),
        ],
        "best museums to visit in London": [Page("https://uk.com/a", "uk")],
    }

    def fake_search(query):
        calls["searched"].append(query)
        return results[query]

    lists = {
        "en1": ranked("Rijksmuseum", "Van Gogh Museum"),
        "shared-en": ranked("Rijksmuseum", "Van Gogh Museum"),
        "shared-nl": ranked("Rijksmuseum", "Van Gogh Museum"),  # same site: ignored
        "nl1": ranked("Van Gogh Museum", "Rijksmuseum", "NEMO Science Museum"),
        "uk": ranked("British Museum"),
    }

    def fake_read(pages, section, city):
        return [lists[page.text] for page in pages]

    def fake_group(sources, section, city):
        calls["grouped"] = sources
        return calls.get("groups", {})

    monkeypatch.setattr(research, "translate_query", fake_translate)
    monkeypatch.setattr(research, "search_pages", fake_search)
    monkeypatch.setattr(research, "read_pages", fake_read)
    monkeypatch.setattr(research, "group_names", fake_group)
    return calls


def test_searches_in_english_and_the_local_language(services):
    research.research_section(MUSEUMS, AMSTERDAM)

    assert services["translated"] == [("best museums to visit in Amsterdam", "Dutch")]
    assert services["searched"] == [
        "best museums to visit in Amsterdam",
        "beste musea in Amsterdam",
    ]


def test_items_are_ranked_across_both_languages(services):
    items = research.research_section(MUSEUMS, AMSTERDAM)

    assert [i.title for i in items] == [
        "Rijksmuseum",
        "Van Gogh Museum",
        "NEMO Science Museum",
    ]
    assert items[0].description == "About Rijksmuseum"


def test_names_are_grouped_before_ranking(services):
    # BR-003, BR-010
    services["groups"] = {
        name_key(i): Name("NEMO Science Museum", "NEMO")
        for i in ranked("NEMO Science Museum")
    }

    items = research.research_section(MUSEUMS, AMSTERDAM)

    assert len(services["grouped"]) == 4  # every page's list, both languages
    assert items[-1].title == "NEMO Science Museum (NEMO)"


def test_prints_one_progress_line_per_search(services, capsys):
    research.research_section(MUSEUMS, AMSTERDAM)

    lines = capsys.readouterr().out.splitlines()
    assert lines == [
        'Museums · English · "best museums to visit in Amsterdam" · 2 websites read',
        'Museums · Dutch · "beste musea in Amsterdam" · 2 websites read',
    ]


def test_english_speaking_city_has_one_search(services, capsys):
    items = research.research_section(MUSEUMS, LONDON)

    assert services["translated"] == []
    assert services["searched"] == ["best museums to visit in London"]
    assert [i.title for i in items] == ["British Museum"]
    assert len(capsys.readouterr().out.splitlines()) == 1


def test_museums_section_is_limited_to_10():
    assert MUSEUMS.limit == 10


def test_translate_query_uses_structured_output(monkeypatch):
    seen = {}

    class FakeStructured:
        def invoke(self, prompt):
            seen["prompt"] = prompt
            return research.Translation(query="beste musea in Amsterdam")

    class FakeModel:
        def with_structured_output(self, schema, method):
            seen["method"] = method
            return FakeStructured()

    monkeypatch.setattr(research, "writer_model", FakeModel)

    query = research.translate_query("best museums to visit in Amsterdam", "Dutch")

    assert query == "beste musea in Amsterdam"
    assert seen["method"] == "json_schema"
    assert "Dutch" in seen["prompt"]
    assert "best museums to visit in Amsterdam" in seen["prompt"]
