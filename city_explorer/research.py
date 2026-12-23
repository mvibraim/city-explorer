"""Research one section: search in English and the local language, read the
pages, group the names that mean the same item, and rank what they list
(ADR-0001, FR-024 to FR-026)."""

from collections.abc import Callable

from langsmith import traceable
from pydantic import BaseModel, Field

from city_explorer import cache
from city_explorer.city import City
from city_explorer.config import writer_model
from city_explorer.extract import read_pages
from city_explorer.guide import Item
from city_explorer.log import say
from city_explorer.names import group_names, merge_repeats, same_as_shown
from city_explorer.photos import add_photos_without_city, add_web_photos
from city_explorer.places import add_google_photos, open_places
from city_explorer.rank import Source, rank_items
from city_explorer.search import search_pages
from city_explorer.sections import Section
from city_explorer.tips import weak_tips

TIPS_TO_CHECK = 30  # the top ranked tips sent to weak_tips


class Translation(BaseModel):
    query: str = Field(description="The translated search query.")


TRANSLATE_PROMPT = """Translate this web search query into {language}, the way a
local would type it into a search engine. Keep place names as locals write them.

{query}
"""


@traceable
def translate_query(query: str, language: str) -> str:
    """The query in `language`. Cached on disk with no expiry, so each run
    searches with the same wording and hits the search cache (ADR-0006)."""
    return cache.cached(
        "translation", [query, language], lambda: ask_translation(query, language)
    )


def ask_translation(query: str, language: str) -> str:
    model = writer_model().with_structured_output(Translation, method="json_schema")
    return model.invoke(TRANSLATE_PROMPT.format(language=language, query=query)).query


def searches(section: Section, city: City) -> list[tuple[str, str]]:
    """Each of the section's searches as (language, query): in English, then in
    the city's language unless that is English (ADR-0005)."""
    found = []
    for query in section.queries:
        # BR-016: the search name can't mean another city of the same name
        english_query = query.format(city=city.search_name)
        found.append(("English", english_query))
        if city.language != "English":
            local_query = translate_query(english_query, city.language)
            found.append((city.language, local_query))
    return found


def rank_sources(sources: list[Source], section: Section, city: City) -> list[Item]:
    """Every item the pages list, grouped by name and ranked, most relevant
    first. Food is then ranked again with its repeats merged (BR-024)."""
    groups = group_names(sources, section, city)
    rules = {
        "drop_lgbt_venues": section.drops_lgbt_venues,
        "drop_traps": section.drops_traps,
        "merge_tours": section.merges_tours,
    }
    items = rank_items(sources, None, groups, **rules)
    if section.merges_repeats:
        groups = merge_repeats(sources, groups, items, city)
        items = rank_items(sources, None, groups, **rules)
    return items


def research_section(
    section: Section, city: City, shown: Callable[[], list[str]] | None = None
) -> list[Item]:
    """The section's top items for `city`, most relevant first.

    `shown` returns the titles other sections show, and the items that are the
    same as one of them are left out before the limit (BR-012). It is a function
    because those sections may still be running: it is called only after this
    section's search, reading and ranking, and waits for them then (S01 of plan
    0008).

    For practical tips, the weak tips among the top 30 are left out before the
    limit (FR-018). Places get their Google Maps link, Instagram link and
    photos, and those closed on Google are left out (BR-008). Every item is then
    filled up to 3 photos from the web, the other items from Google's exact name
    match, and a food still short from a search without the city (FR-029).
    """
    sources = []
    seen_urls = set()  # a page found by two searches is read and counted once
    for language, query in searches(section, city):
        found = search_pages(query, max_results=section.pages)  # ADR-0007
        new = [p for p in found if p.url not in seen_urls]
        seen_urls.update(p.url for p in new)
        # BR-018: only pages that name the namesake city's region or country
        pages = [p for p in new if city.page_is_about(p.text)]
        lists = read_pages(pages, section, city)
        # NFR-021: a page that failed to read is neither counted nor ranked
        read = [(p, items) for p, items in zip(pages, lists) if items is not None]
        say(f'{section.heading} · {language} · "{query}" · {len(read)} websites read')
        sources += [Source(p.url, language, items) for p, items in read]
    items = rank_sources(sources, section, city)
    if not section.has_places:
        # FR-031: a gift is never a place, whatever the page reader says, so it
        # gets no Maps or Instagram link, and its photos come from the web first.
        for item in items:
            item.is_place = False
    if section.key == "tips":
        # FR-018: drop the weak tips among the top ones; the ranking keeps the
        # order, so a dropped tip's slot goes to the next-ranked tip.
        # BR-019: a tip is only its advice, so one with no clean description
        # goes too, before the top ones are counted.
        items = [i for i in items if i.description][:TIPS_TO_CHECK]
        weak = set(weak_tips([i.description for i in items], city))
        items = [i for n, i in enumerate(items, start=1) if n not in weak]
        return items[: section.limit]
    if shown:
        repeats = set(same_as_shown([i.title for i in items], shown(), city))
        items = [i for i in items if i.title not in repeats]
    # Maps links and photos; places closed on Google give their slot to the next
    # item (BR-008), before attractions count what is shown (BR-012).
    items = open_places(items, city, section.limit, section.shows_photos)
    if section.shows_photos:
        fill_photos(items, city, section.photo_word)
    return items


def fill_photos(items: list[Item], city: City, photo_word: str) -> None:
    """Fill each item up to 3 photos, in the order of FR-029 (ADR-0019). Places
    took Google's photos before this; the web fills every item, then Google's
    exact name match fills the other items. Last, only a food, which is what has
    a photo word, is searched without the city."""
    add_web_photos(items, city, photo_word)
    add_google_photos(items, city)
    if photo_word:
        add_photos_without_city(items, photo_word)
