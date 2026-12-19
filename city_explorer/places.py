"""Google Places API (New): each place's Maps link, Instagram link and photos,
and permanently closed places (ADR-0003, FR-005, FR-009, BR-008, BR-009).

A place is searched as "<name>, <city>", biased to the city's area. The top
result is used only when its name matches one of the names the item's pages use
(BR-021), so an uncertain link or photo is left out. The Instagram link comes from the place's
own website, only when the site links to exactly one profile. A place shows
its first 3 Google photos, and the web fills the rest (photos.py). An item
that isn't a place, such as a dish, takes Google photos only after the web, and
only from an entry whose name is exactly the item's (FR-029, BR-014).

Each answer is remembered for the rest of the run, so a place shown twice, such
as a restaurant under two dishes, costs one search, one website fetch and one
download per photo (Q-002). Searches and photo downloads are also kept on disk
for 7 days (ADR-0006). The expiry is short because Google's "permanently closed"
status drives BR-008 (A-029).
"""

import base64
import re
from dataclasses import asdict

import httpx
from langsmith import traceable

from city_explorer import cache
from city_explorer.city import City
from city_explorer.config import google_maps_key
from city_explorer.guide import MAX_PHOTOS, Item, Photo, add_photos
from city_explorer.log import say
from city_explorer.rank import normalize

SEARCH_URL = "https://places.googleapis.com/v1/places:searchText"
PHOTO_URL = "https://places.googleapis.com/v1/{name}/media"
PLACE_FIELDS = (
    "places.displayName,places.googleMapsUri,places.photos,"
    "places.businessStatus,places.websiteUri"
)
CITY_FIELDS = "places.viewport,places.photos"
PHOTO_FIELDS = "places.displayName,places.photos"  # items that aren't places
PHOTO_WIDTH = 800  # pixels; enough for print, small enough to embed
CITY_PHOTOS = MAX_PHOTOS  # FR-005
CACHE_DAYS = 7  # A-029: a place's Google status may be up to 7 days old

WEBSITE_TIMEOUT = 10  # seconds; a slow site only costs its Instagram link
BROWSER = {"User-Agent": "Mozilla/5.0 (compatible; city-explorer)"}

# instagram.com/<profile>, ending there or with "/", "?" or "#". A post such as
# instagram.com/p/<id> doesn't match, because a path follows the first name.
INSTAGRAM = re.compile(
    r"instagram\.com/([A-Za-z0-9._]+)/?(?=[\"'?#\s<>]|$)", re.IGNORECASE
)
NOT_PROFILES = {"p", "reel", "reels", "explore", "stories", "tv", "accounts"}

http = httpx.Client(timeout=30, follow_redirects=True)

# This run's answers. An error raises before it is saved, so it is asked again.
searches: dict[tuple[str, str], dict | None] = {}  # by search text and fields
instagram_links: dict[str, str] = {}  # by website
downloads: dict[str, Photo | None] = {}  # by photo name


def forget_answers() -> None:
    """Empty this run's answers; tests start each case with none."""
    searches.clear()
    instagram_links.clear()
    downloads.clear()


@traceable
def text_search(query: str, fields: str, area: dict | None = None) -> dict | None:
    """The top result of a Google Places Text Search, or None."""
    key = (query, fields)
    if key not in searches:
        # Not found is saved as {}, because the disk cache never keeps None.
        found = cache.cached(
            "places",
            [query, fields],
            lambda: ask_google(query, fields, area) or {},
            max_age_days=CACHE_DAYS,
        )
        searches[key] = found or None
    return searches[key]


def ask_google(query: str, fields: str, area: dict | None) -> dict | None:
    """text_search, without remembering the answer."""
    body = {"textQuery": query, "languageCode": "en", "pageSize": 1}
    if area:
        body["locationBias"] = {"rectangle": area}
    headers = {"X-Goog-Api-Key": google_maps_key(), "X-Goog-FieldMask": fields}
    response = http.post(SEARCH_URL, json=body, headers=headers)
    response.raise_for_status()
    found = response.json().get("places", [])
    return found[0] if found else None


def city_place(label: str) -> dict:
    """The city itself on Google: its area (viewport) and photos. Looked up
    once per city."""
    return text_search(label, CITY_FIELDS) or {}


def names_match(found: str, item: Item) -> bool:
    """True when Google's name and any name the item's pages use match, ignoring
    case and accents, one containing the other (BR-009, BR-021)."""
    found = normalize(found)
    all_names = [item.english_name, item.local_name, *item.other_names]
    names = [normalize(name) for name in all_names]
    return any(found and name and (name in found or found in name) for name in names)


def names_equal(found: str, item: Item) -> bool:
    """True when Google's name is the item's English or local name, ignoring
    case and accents; a name that only contains it doesn't count (BR-014)."""
    found = normalize(found)
    names = {normalize(item.english_name), normalize(item.local_name)}
    return bool(found) and found in names


def find_place(item: Item, city: City) -> dict | None:
    """The item's own Google Maps entry, or None when the top result's name
    doesn't match the item."""
    area = city_place(city.label()).get("viewport")
    # BR-016: the search name can't mean another city of the same name
    place = text_search(f"{item.english_name}, {city.search_name}", PLACE_FIELDS, area)
    if place and names_match(place.get("displayName", {}).get("text", ""), item):
        return place
    return None


def instagram_profiles(text: str) -> set[str]:
    """The Instagram profiles that `text` links to, in lower case; links to
    posts, reels and the explore page don't count."""
    found = {name.lower() for name in INSTAGRAM.findall(text)}
    return found - NOT_PROFILES


def instagram_url(website: str) -> str:
    """The place's Instagram profile, when its website links to exactly one,
    or when the website is that profile. Otherwise "" (BR-009)."""
    if website not in instagram_links:
        instagram_links[website] = find_instagram_url(website)
    return instagram_links[website]


def find_instagram_url(website: str) -> str:
    """instagram_url, without remembering the answer."""
    profiles = instagram_profiles(website)
    if not profiles and website:
        try:
            response = http.get(website, headers=BROWSER, timeout=WEBSITE_TIMEOUT)
            response.raise_for_status()
        except httpx.HTTPError, httpx.InvalidURL:
            return ""
        profiles = instagram_profiles(response.text)
    if len(profiles) != 1:
        return ""
    return f"https://www.instagram.com/{profiles.pop()}/"


@traceable
def download_photo(photo: dict) -> Photo | None:
    """One Google photo, downloaded to embed in the PDF, with its photographer's
    credit. None when it can't be downloaded; a failed download isn't saved."""
    name = photo["name"]
    if name not in downloads:
        key = [name, PHOTO_WIDTH]
        saved = cache.load("place-photos", key, max_age_days=CACHE_DAYS)
        found = Photo(**saved) if saved else fetch_photo(photo)
        if found and not saved:
            cache.save("place-photos", key, asdict(found))
        downloads[name] = found
    return downloads[name]


def fetch_photo(photo: dict) -> Photo | None:
    """download_photo, without remembering the answer."""
    try:
        response = http.get(
            PHOTO_URL.format(name=photo["name"]),
            params={"maxWidthPx": PHOTO_WIDTH, "key": google_maps_key()},
        )
        response.raise_for_status()
    except httpx.HTTPError:
        return None
    kind = response.headers.get("content-type", "").split(";")[0]
    if not kind.startswith("image/"):
        return None
    data = base64.b64encode(response.content).decode()
    author = (photo.get("authorAttributions") or [{}])[0]
    return Photo(
        f"data:{kind};base64,{data}",
        author.get("displayName", ""),
        author.get("uri", ""),
    )


def download_photos(photos: list[dict]) -> list[Photo]:
    """The Google photos given, leaving out any that fail to download (FR-022)."""
    return [p for p in map(download_photo, photos) if p]


@traceable
def city_photos(city: City) -> list[Photo]:
    """The city's first 3 photos on Google, for the guide's opening (FR-005)."""
    photos = city_place(city.label()).get("photos", [])[:CITY_PHOTOS]
    return download_photos(photos)


@traceable
def open_places(
    items: list[Item], city: City, limit: int, with_photos: bool = True
) -> list[Item]:
    """The first `limit` items, most relevant first, leaving out the places
    Google says are permanently closed, so the next item takes the slot (BR-008).

    Each place found on Google gets its Maps link, its Instagram link from its
    website and, `with_photos`, its first 3 photos. An item that isn't a place, or
    isn't found, stays as it is.
    """
    kept = []
    for item in items:
        if len(kept) == limit:
            break
        place = None
        if item.is_place:
            try:
                place = find_place(item, city)
            except httpx.HTTPError as error:  # the item stays, without a link
                say(f"Google Places · lookup failed for {item.title}: {error}", error)
        if place and place.get("businessStatus") == "CLOSED_PERMANENTLY":
            say(f"Google Places · {item.title} is permanently closed, left out")
            continue
        if place:
            item.maps_url = place.get("googleMapsUri", "")
            item.instagram_url = instagram_url(place.get("websiteUri", ""))
            if with_photos:
                item.photos = download_photos(place.get("photos", [])[:MAX_PHOTOS])
        kept.append(item)
    return kept


@traceable
def add_google_photos(items: list[Item], city: City) -> None:
    """Fill each item that isn't a place up to 3 photos from the Google Maps
    entry with exactly its name, after the web photos it already has (FR-029,
    BR-014). The item gets photos only, never the entry's links (BR-009). A
    failed search leaves the item with the photos it had."""
    for item in items:
        if item.is_place or len(item.photos) >= MAX_PHOTOS:
            continue
        try:
            area = city_place(city.label()).get("viewport")
            query = f"{item.english_name}, {city.search_name}"  # BR-016
            found = text_search(query, PHOTO_FIELDS, area)
        except httpx.HTTPError as error:
            say(f"Google Places · photo lookup failed for {item.title}: {error}", error)
            continue
        if found and names_equal(found.get("displayName", {}).get("text", ""), item):
            add_photos(item, map(download_photo, found.get("photos", [])))
