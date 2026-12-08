import pytest
from langchain_core.tools import ToolException

from city_explorer import search
from city_explorer.search import Page


def stub_tavily(monkeypatch, result):
    seen = {}

    class FakeTavily:
        def __init__(self, **settings):
            seen["settings"] = settings

        def invoke(self, args):
            seen["args"] = args
            if isinstance(result, Exception):
                raise result
            return result

    monkeypatch.setattr(search, "TavilySearch", FakeTavily)
    return seen


def test_returns_each_page_url_and_text(monkeypatch):
    seen = stub_tavily(
        monkeypatch,
        {
            "results": [
                {"url": "https://a.com", "content": "snippet", "raw_content": "full a"},
                {
                    "url": "https://b.com",
                    "content": "only snippet",
                    "raw_content": None,
                },
            ]
        },
    )

    pages = search.search_pages("best museums to visit in Amsterdam")

    assert pages == [
        Page("https://a.com", "full a"),
        Page("https://b.com", "only snippet"),
    ]
    assert seen["settings"]["max_results"] == 15
    assert seen["settings"]["include_raw_content"] == "text"
    assert seen["args"] == {"query": "best museums to visit in Amsterdam"}


def test_never_returns_more_than_15_pages(monkeypatch):
    results = [{"url": f"https://{n}.com", "content": "t"} for n in range(20)]
    stub_tavily(monkeypatch, {"results": results})

    assert len(search.search_pages("q")) == 15


def test_no_results_is_an_empty_list(monkeypatch):
    stub_tavily(monkeypatch, ToolException("No search results found for 'q'."))

    assert search.search_pages("q") == []


def test_other_errors_are_raised(monkeypatch):
    stub_tavily(monkeypatch, {"error": ValueError("bad key")})

    with pytest.raises(ValueError, match="bad key"):
        search.search_pages("q")


def test_max_results_can_be_lowered(monkeypatch):
    # The overview reads only 5 pages.
    results = [{"url": f"https://{n}.com", "content": "t"} for n in range(8)]
    seen = stub_tavily(monkeypatch, {"results": results})

    pages = search.search_pages("Amsterdam history", max_results=5)

    assert seen["settings"]["max_results"] == 5
    assert len(pages) == 5
