"""Web photos for the items that aren't places: dishes, activities and events
(FR-008, FR-012, FR-022).

Places get their photos from Google Places (places.py). Every other item is
searched on Tavily as "<item> <city>", and gets up to 3 of its image results,
in order: each must download as an image and differ from the ones already
taken, because sites often reuse an image under several links (BR-014). Each is
credited to its website. An item with no such image shows without a photo.
"""

import base64
from urllib.parse import urlparse

import httpx
from langchain_core.tools import ToolException
from langchain_tavily import TavilySearch

from city_explorer import cache
from city_explorer.city import City
from city_explorer.guide import MAX_PHOTOS, Item, Photo

MAX_IMAGE_BYTES = 5_000_000  # a larger image would bloat the PDF
CACHE_DAYS = 30  # image searches are kept like page searches (ADR-0006)

http = httpx.Client(
    timeout=15,
    follow_redirects=True,
    headers={"User-Agent": "Mozilla/5.0 (compatible; city-explorer)"},
)


def image_urls(query: str) -> list[str]:
    """The image links Tavily finds for `query`, web links only. Cached on disk
    for 30 days, keyed by the query and the number of results."""
    return cache.cached(
        "images", [query, 1], lambda: tavily_images(query), max_age_days=CACHE_DAYS
    )


def tavily_images(query: str) -> list[str]:
    tool = TavilySearch(max_results=1, include_images=True)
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


def web_photos(item: Item, city: City, wanted: int) -> list[Photo]:
    """Up to `wanted` images found for the item, in the search's order. A link
    that doesn't download, or whose image was already taken, is skipped."""
    found = []
    taken = set()  # the images' bytes, base64, whatever their content type
    for url in image_urls(f"{item.english_name} {city.name}"):
        if len(found) == wanted:
            break
        photo = download_image(url)
        image = photo.data_uri.partition(",")[2] if photo else None
        if photo and image not in taken:
            found.append(photo)
            taken.add(image)
    return found


def add_web_photos(items: list[Item], city: City) -> None:
    """Fill each item that isn't a place up to 3 web photos. A failed search
    leaves the item with the photos it had."""
    for item in items:
        wanted = MAX_PHOTOS - len(item.photos)
        if item.is_place or wanted <= 0:
            continue
        try:
            item.photos += web_photos(item, city, wanted)
        except Exception as error:  # noqa: BLE001  the item keeps what it had
            print(f"Photos · photo search failed for {item.title}: {error}")
