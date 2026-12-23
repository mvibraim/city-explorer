"""Web photos for every item that shows photos (FR-008, FR-012, FR-022, FR-029).

Each item is searched on Tavily as "<English name> <city>", with the section's
photo word, when it has one, before the city (FR-029). It fills up to 3 photos
from the image results, in order: each must download as an image and
differ from the ones the item already shows, because sites often reuse an image
under several links (BR-014). A place comes here after its Google photos
(places.py). An item that isn't a place and still has fewer than 3 photos is
also searched by its local name, when that differs. A food that is still short
after Google is searched once more without the city. Each web photo is credited
to its website. An item with no photo shows without one. The searches leave out
the social sites, and ADR-0019 gives the order of the sources.
"""

import base64
from collections.abc import Iterator
from urllib.parse import urlparse

import httpx
from langchain_core.tools import ToolException
from langchain_tavily import TavilySearch
from langsmith import traceable

from city_explorer import cache
from city_explorer.city import City
from city_explorer.guide import MAX_PHOTOS, Item, Photo, add_photos
from city_explorer.log import say
from city_explorer.rank import normalize

MAX_IMAGE_BYTES = 5_000_000  # a larger image would bloat the PDF
CACHE_DAYS = 30  # image searches are kept like page searches (ADR-0006)

# These sites refuse the image download, so their links would be wasted: Tavily
# gives at most 5 image links per search (ADR-0019).
SOCIAL_SITES = ["instagram.com", "tiktok.com", "facebook.com"]

http = httpx.Client(
    timeout=15,
    follow_redirects=True,
    headers={"User-Agent": "Mozilla/5.0 (compatible; city-explorer)"},
)


@traceable
def image_urls(query: str) -> list[str]:
    """The image links Tavily finds for `query`, web links only. Cached on disk
    for 30 days, keyed by the query, the number of results and the sites left
    out."""
    key = [query, 1, SOCIAL_SITES]
    return cache.cached(
        "images", key, lambda: tavily_images(query), max_age_days=CACHE_DAYS
    )


def tavily_images(query: str) -> list[str]:
    tool = TavilySearch(
        max_results=1, include_images=True, exclude_domains=SOCIAL_SITES
    )
    try:
        response = tool.invoke({"query": query})
    except ToolException:  # Tavily found nothing
        return []
    if "error" in response:
        raise response["error"]
    return [
        url
        for url in response.get("images", [])
        if url.startswith(("https://", "http://"))
    ]


def download_image(url: str) -> Photo | None:
    """The image at `url`, embedded and credited to its website, or None when
    it doesn't download as an image."""
    try:
        response = http.get(url)
        response.raise_for_status()
    except httpx.HTTPError:
        return None
    kind = response.headers.get("content-type", "").split(";")[0]
    if not kind.startswith("image/") or len(response.content) > MAX_IMAGE_BYTES:
        return None
    data = base64.b64encode(response.content).decode()
    site = (urlparse(url).hostname or "").removeprefix("www.")
    return Photo(f"data:{kind};base64,{data}", site, url, source="")


def web_photos(query: str) -> Iterator[Photo | None]:
    """The images found for `query`, in the search's order, each downloaded
    only when asked for; None for one that doesn't download."""
    for url in image_urls(query):
        yield download_image(url)


def search_names(item: Item) -> list[str]:
    """The names to search the web with: the English name, then the local name
    when it differs and the item isn't a place (ADR-0019)."""
    names = [item.english_name]
    local = item.local_name
    if not item.is_place and local and normalize(local) != normalize(names[0]):
        names.append(local)
    return names


@traceable
def add_web_photos(items: list[Item], city: City, photo_word: str = "") -> None:
    """Fill each item up to 3 photos from the web, after the photos it already
    has. A failed search leaves the item with the photos it had."""
    for item in items:
        for name in search_names(item):
            if len(item.photos) >= MAX_PHOTOS:
                break
            # BR-016: the search name can't mean another city
            words = [name, photo_word, city.search_name]
            query = " ".join(word for word in words if word)
            search_photos(item, query)


@traceable
def add_photos_without_city(items: list[Item], photo_word: str) -> None:
    """The last search for a food still short of 3 photos: "<English name>
    food" (FR-029, ADR-0019). It is the one search that doesn't name the city
    (BR-016), because a food looks the same wherever it was photographed."""
    for item in items:
        if len(item.photos) < MAX_PHOTOS:
            search_photos(item, f"{item.english_name} {photo_word}")


def search_photos(item: Item, query: str) -> None:
    """Add the web photos found for `query` to the item, up to 3."""
    try:
        add_photos(item, web_photos(query))
    except Exception as error:  # noqa: BLE001  the item keeps what it had
        say(f"Photos · photo search failed for {item.title}: {error}", error)
