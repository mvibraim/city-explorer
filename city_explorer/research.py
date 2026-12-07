"""Research one section: search in English and the local language, read the
pages, group the names that mean the same item, and rank what they list
(ADR-0001, FR-024 to FR-026)."""

from pydantic import BaseModel, Field

from city_explorer.city import City
from city_explorer.config import writer_model
from city_explorer.extract import read_pages
from city_explorer.guide import Item
from city_explorer.names import group_names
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


def research_section(section: Section, city: City) -> list[Item]:
    """The section's top items for `city`, most relevant first."""
    english_query = section.query.format(city=city.name)
    searches = [("English", english_query)]
    if city.language != "English":
        searches.append((city.language, translate_query(english_query, city.language)))

    sources = []
    for language, query in searches:
        pages = search_pages(query)
        lists = read_pages(pages, section, city)
        print(
            f'{section.heading} · {language} · "{query}" · {len(pages)} websites read'
        )
        sources += [Source(p.url, language, items) for p, items in zip(pages, lists)]
    groups = group_names(sources, section, city)
    return rank_items(sources, section.limit, groups)
