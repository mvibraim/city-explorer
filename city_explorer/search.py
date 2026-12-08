"""Web search with Tavily: one query, at most 15 pages with their text (ADR-0003)."""

from dataclasses import dataclass

from langchain_core.tools import ToolException
from langchain_tavily import TavilySearch

MAX_RESULTS = 15  # FR-024: each search reads at most 15 websites


@dataclass
class Page:
    url: str
    text: str


def search_pages(query: str, max_results: int = MAX_RESULTS) -> list[Page]:
    """The pages Tavily finds for `query`, each with its URL and text."""
    tool = TavilySearch(max_results=max_results, include_raw_content="text")
    try:
        response = tool.invoke({"query": query})
    except ToolException:  # Tavily found nothing
        return []
    if "error" in response:
        raise response["error"]
    return [
        # raw_content is the whole page; some pages only have a snippet.
        Page(result["url"], result.get("raw_content") or result.get("content", ""))
        for result in response["results"][:max_results]
    ]
