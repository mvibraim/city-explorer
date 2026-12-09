"""Web search with Tavily: one query, at most 15 pages with their text (ADR-0003).
Answers are cached on disk for 30 days (ADR-0006)."""

from dataclasses import dataclass

from langchain_core.tools import ToolException
from langchain_tavily import TavilySearch
from langsmith import traceable

from city_explorer import cache

MAX_RESULTS = 15  # FR-024: each search reads at most 15 websites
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
