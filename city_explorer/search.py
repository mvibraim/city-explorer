"""Web search with Tavily: one query, at most 15 pages with their text (ADR-0003),
and a search limited to instagram.com for a place's profile (FR-032, ADR-0015).
Answers are cached on disk for 30 days (ADR-0006)."""

from dataclasses import dataclass

from langchain_core.tools import ToolException
from langchain_tavily import TavilySearch
from langsmith import traceable

from city_explorer import cache

MAX_RESULTS = 15  # FR-024: each search reads at most 15 websites
INSTAGRAM_RESULTS = 5  # FR-032: an Instagram search reads 5 results
CACHE_DAYS = 30


@dataclass
class Page:
    url: str
    text: str


@traceable
def search_pages(query: str, max_results: int = MAX_RESULTS) -> list[Page]:
    """The pages Tavily finds for `query`, each with its URL and text."""
    found = cache.cached(
        "search",
        [query, max_results],
        lambda: tavily_pages(query, max_results),
        max_age_days=CACHE_DAYS,
    )
    return [Page(page["url"], page["text"]) for page in found]


def tavily_pages(query: str, max_results: int) -> list[dict]:
    """Tavily's pages for `query`, as JSON for the cache."""
    tool = TavilySearch(max_results=max_results, include_raw_content="text")
    try:
        response = tool.invoke({"query": query})
    except ToolException:  # Tavily found nothing
        return []
    if "error" in response:
        raise response["error"]
    return [
        # raw_content is the whole page; some pages only have a snippet.
        {
            "url": result["url"],
            "text": result.get("raw_content") or result.get("content", ""),
        }
        for result in response["results"][:max_results]
    ]


@traceable
def instagram_results(query: str) -> list[dict]:
    """The `url` and `title` of each Instagram result Tavily finds for `query`
    (FR-032). Cached on disk for 30 days, as kind `instagram`."""
    return cache.cached(
        "instagram",
        [query, INSTAGRAM_RESULTS],
        lambda: tavily_instagram(query),
        max_age_days=CACHE_DAYS,
    )


def tavily_instagram(query: str) -> list[dict]:
    """Tavily's Instagram results for `query`, as JSON for the cache."""
    tool = TavilySearch(
        max_results=INSTAGRAM_RESULTS,
        include_domains=["instagram.com"],
        include_raw_content=False,
    )
    try:
        response = tool.invoke({"query": query})
    except ToolException:  # Tavily found nothing
        return []
    if "error" in response:
        raise response["error"]
    return [
        {"url": result["url"], "title": result.get("title", "")}
        for result in response["results"][:INSTAGRAM_RESULTS]
    ]
