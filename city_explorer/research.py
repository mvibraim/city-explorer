"""Research one section: search in English and the local language, read the
pages, group the names that mean the same item, and rank what they list
(ADR-0001, FR-024 to FR-026)."""

from pydantic import BaseModel, Field

from city_explorer.city import City
from city_explorer.config import writer_model
from city_explorer.extract import read_pages
from city_explorer.guide import Item
from city_explorer.names import group_names, same_as_shown
from city_explorer.rank import Source, rank_items
from city_explorer.search import search_pages
from city_explorer.sections import Section


class Translation(BaseModel):
    query: str = Field(description="The translated search query.")


TRANSLATE_PROMPT = """Translate this web search query into {language}, the way a
local would type it into a search engine. Keep place names as locals write them.

{query}
"""


def translate_query(query: str, language: str) -> str:
    model = writer_model().with_structured_output(Translation, method="json_schema")
    return model.invoke(TRANSLATE_PROMPT.format(language=language, query=query)).query


def searches(section: Section, city: City) -> list[tuple[str, str]]:
    """Each of the section's searches as (language, query): in English, then in
    the city's language unless that is English (ADR-0005)."""
    found = []
    for query in section.queries:
        english_query = query.format(city=city.name)
        found.append(("English", english_query))
        if city.language != "English":
            local_query = translate_query(english_query, city.language)
            found.append((city.language, local_query))
    return found


def research_section(
    section: Section, city: City, shown: list[str] | None = None
) -> list[Item]:
    """The section's top items for `city`, most relevant first.

    Items that are the same as one of the `shown` titles, from other sections,
    are left out before the limit (BR-012).
    """
    sources = []
    seen_urls = set()  # a page found by two searches is read and counted once
    for language, query in searches(section, city):
        pages = [p for p in search_pages(query) if p.url not in seen_urls]
        seen_urls.update(p.url for p in pages)
        lists = read_pages(pages, section, city)
        print(
            f'{section.heading} · {language} · "{query}" · {len(pages)} websites read'
        )
        sources += [Source(p.url, language, items) for p, items in zip(pages, lists)]
    groups = group_names(sources, section, city)
    if not shown:
        return rank_items(sources, section.limit, groups, section.drops_lgbt_venues)

    items = rank_items(sources, None, groups, section.drops_lgbt_venues)
    repeats = set(same_as_shown([i.title for i in items], shown, city))
    return [i for i in items if i.title not in repeats][: section.limit]
