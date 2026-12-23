"""Google Places API (New): each place's Maps link, Instagram link and photos,
and permanently closed places (ADR-0003, ADR-0015, ADR-0016, ADR-0020, FR-005,
FR-009, FR-032, BR-008, BR-009, BR-023).

A place is searched as "<name>, <city>", biased to the city's area, and the 5
results are read. Of the open entries whose name matches one of the names the
item's pages use (BR-021), the one with the most information is chosen, so an
uncertain link or photo is left out (BR-023). When Google returns entries and no
name matches, Opus picks the one that is the same place, or none (BR-021,
ADR-0020). Google sometimes returns the rich
entry only when the query names the country, so an entry with no business status
makes a second search "<name>, <city>, <country>" (A-054). The Instagram link comes
from the place's own website: its only profile, or the one named like the place
when the site links to several (BR-022). When the site gives none, an Instagram
search finds the one profile whose name or handle matches (FR-032). A place shows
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
from urllib.parse import urlparse

import httpx
from langsmith import traceable

from city_explorer import cache
from city_explorer.city import City
from city_explorer.config import google_maps_key
from city_explorer.guide import MAX_PHOTOS, Item, Photo, add_photos
from city_explorer.log import say
from city_explorer.names import match_entry
from city_explorer.rank import normalize
from city_explorer.search import instagram_results

SEARCH_URL = "https://places.googleapis.com/v1/places:searchText"
PHOTO_URL = "https://places.googleapis.com/v1/{name}/media"
PLACE_FIELDS = (
    "places.displayName,places.googleMapsUri,places.photos,"
    "places.businessStatus,places.websiteUri,places.userRatingCount,"
    "places.nationalPhoneNumber,places.regularOpeningHours"
)
RESULTS = 5  # BR-023: how many entries a place's lookup reads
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
MIN_MATCH = 4  # characters; "bar" must not match every handle (BR-022)
NOT_PROFILES = {"p", "reel", "reels", "explore", "stories", "tv", "accounts"}

http = httpx.Client(timeout=30, follow_redirects=True)

# This run's answers. An error raises before it is saved, so it is asked again.
searches: dict[tuple[str, str], dict | None] = {}  # by search text and fields
result_lists: dict[str, list[dict]] = {}  # by search text, for place_results
website_profiles: dict[str, set[str]] = {}  # by website, whatever the place
downloads: dict[str, Photo | None] = {}  # by photo name


def forget_answers() -> None:
    """Empty this run's answers; tests start each case with none."""
    searches.clear()
    result_lists.clear()
    website_profiles.clear()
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
            lambda: (ask_google(query, fields, area) or [{}])[0],
            max_age_days=CACHE_DAYS,
        )
        searches[key] = found or None
    return searches[key]


@traceable
def place_results(query: str, area: dict | None = None) -> list[dict]:
    """The first 5 results of a Google Places Text Search for a place (BR-023),
    in Google's order. Kept on disk as {"places": [...]}, because the cache never
    keeps None, and an empty list is an answer too."""
    if query not in result_lists:
        found = cache.cached(
            "places",
            [query, PLACE_FIELDS],
            lambda: {"places": ask_google(query, PLACE_FIELDS, area, RESULTS)},
            max_age_days=CACHE_DAYS,
        )
        result_lists[query] = found.get("places", [])
    return result_lists[query]


def ask_google(query: str, fields: str, area: dict | None, size: int = 1) -> list[dict]:
    """The first `size` results of a search, without remembering them."""
    body = {"textQuery": query, "languageCode": "en", "pageSize": size}
    if area:
        body["locationBias"] = {"rectangle": area}
    headers = {"X-Goog-Api-Key": google_maps_key(), "X-Goog-FieldMask": fields}
    response = http.post(SEARCH_URL, json=body, headers=headers)
    response.raise_for_status()
    return response.json().get("places", [])


def city_place(label: str) -> dict:
    """The city itself on Google: its area (viewport) and photos. Looked up
    once per city."""
    return text_search(label, CITY_FIELDS) or {}


def names_match(found: str, item: Item) -> bool:
    """True when Google's name and any name the item's pages use match, ignoring
    case and accents, one containing the other (BR-009, BR-021)."""
    return any_name_matches(found, all_names(item))


def all_names(item: Item) -> list[str]:
    """Every name the item's pages use, its shown names first."""
    return [item.english_name, item.local_name, *item.other_names]


POSSESSIVE = re.compile(r"['\u2019]s\b", re.IGNORECASE)


def match_form(name: str) -> str:
    """The name as the BR-021 match compares it: normalized, without a possessive
    "'s", so Google's "Moncloa's Lighthouse" matches "Moncloa Lighthouse"
    (A-055)."""
    return normalize(POSSESSIVE.sub("", name))


def any_name_matches(found: str, names: list[str]) -> bool:
    """True when `found` and any of the names match, ignoring case, accents and
    a possessive "'s", one containing the other (BR-021)."""
    found = match_form(found)
    names = [match_form(name) for name in names]
    return any(found and name and (name in found or found in name) for name in names)


def names_equal(found: str, item: Item) -> bool:
    """True when Google's name is the item's English or local name, ignoring
    case and accents; a name that only contains it doesn't count (BR-014)."""
    found = normalize(found)
    names = {normalize(item.english_name), normalize(item.local_name)}
    return bool(found) and found in names


def info_score(place: dict) -> tuple[int, int]:
    """How much Google knows of an entry: one point each for reviews, photos, a
    phone number, a website, opening hours and a business status, then the
    review count to break a tie (BR-023). Google's API gives no popular times."""
    fields = [
        "userRatingCount",
        "photos",
        "nationalPhoneNumber",
        "websiteUri",
        "regularOpeningHours",
        "businessStatus",
    ]
    return sum(bool(place.get(field)) for field in fields), place.get(
        "userRatingCount", 0
    )


def is_thin(place: dict) -> bool:
    """True when the entry has no business status, as a bare landmark or a
    district has, so the country search may find a richer one (A-054)."""
    return not place.get("businessStatus")


def richest(entries: list[dict]) -> dict | None:
    """The open entry with the most information, or None. An entry listed as
    permanently closed is never chosen. A tie keeps the earlier entry (BR-023)."""
    open_entries = [
        e for e in entries if e.get("businessStatus") != "CLOSED_PERMANENTLY"
    ]
    return max(open_entries, key=info_score, default=None)


def second_query(item: Item, city: City) -> str:
    """ "<English name>, <search name>, <country>"; the country is left out when
    the search name already ends with it, such as "Valencia, Venezuela"."""
    query = f"{item.english_name}, {city.search_name}"
    if city.search_name.lower().endswith(city.country.lower()):
        return query
    return f"{query}, {city.country}"


def matching_entries(query: str, item: Item, area: dict | None) -> list[dict]:
    """The search's entries whose name matches the item (BR-021)."""
    return [
        entry
        for entry in place_results(query, area)
        if names_match(entry.get("displayName", {}).get("text", ""), item)
    ]


def picked_entries(entries: list[dict], item: Item, city: City) -> list[dict]:
    """For entries whose names code can't match, such as "Albert Cuyp Markt",
    the one Opus says is the place, as a list of one; empty when it picks none,
    the call fails or there are no entries (BR-021, ADR-0020)."""
    if not entries:
        return []
    names = list(dict.fromkeys(all_names(item)))  # each name once, in order
    found = [entry.get("displayName", {}).get("text", "") for entry in entries]
    try:
        picked = match_entry(names, found, city)
    except Exception as error:  # noqa: BLE001  the place only loses its link
        say(f"Claude · Maps match failed for {item.title}: {error}", error)
        return []
    return [] if picked is None else [entries[picked]]


def find_place(item: Item, city: City) -> dict | None:
    """The item's own Google Maps entry (BR-023): the richest open entry that
    matches it, from one search, or from two when the first gives a thin entry
    or only closed ones. An entry matches by name, or else by Opus's pick among
    the first search's entries. None when no entry matches. When every matching
    entry is permanently closed, one of them, so the place is left out
    (BR-008)."""
    area = city_place(city.label()).get("viewport")
    # BR-016: the search name can't mean another city of the same name
    first_query = f"{item.english_name}, {city.search_name}"
    found = matching_entries(first_query, item, area)
    if not found:
        found = picked_entries(place_results(first_query, area), item, city)
    if not found:
        return None
    chosen = richest(found)
    second = second_query(item, city)
    if (chosen is None or is_thin(chosen)) and second != first_query:
        try:
            found += matching_entries(second, item, area)
        except httpx.HTTPError as error:  # the first search's answer stays
            say(
                f"Google Places · second search failed for {item.title}: {error}", error
            )
        chosen = richest(found)
    return chosen or found[0]


def instagram_profiles(text: str) -> set[str]:
    """The Instagram profiles that `text` links to, in lower case; links to
    posts, reels and the explore page don't count."""
    found = {name.lower() for name in INSTAGRAM.findall(text)}
    return found - NOT_PROFILES


def handle_matches(handle: str, names: list[str]) -> bool:
    """True when the handle's letters and digits contain a name's, or the
    reverse, ignoring case, accents, spaces, dots and underscores. Anything
    shorter than 4 characters never matches (BR-022)."""
    letters = normalize(handle).replace(" ", "")
    for name in names:
        other = normalize(name).replace(" ", "")
        long_enough = len(letters) >= MIN_MATCH and len(other) >= MIN_MATCH
        if long_enough and (letters in other or other in letters):
            return True
    return False


def website_name(website: str) -> str:
    """The website's host without "www." and without its last part, such as
    "museodelprado" for `https://www.museodelprado.es/`; "" for a bad URL.
    It tells whether the site is the place's own (BR-022)."""
    host = (urlparse(website).hostname or "").removeprefix("www.")
    return host.rsplit(".", 1)[0]


def instagram_url(website: str, names: list[str]) -> str:
    """The place's Instagram profile. A website that is itself a profile gives
    it. A website that links to one profile gives it only when the handle or
    the website's own name matches a name of the place, so a club's or a tourist
    portal's site doesn't lend its profile to a stadium. With several profiles,
    the one whose handle matches when exactly one does. Otherwise ""
    (BR-009, BR-022)."""
    if website not in website_profiles:
        website_profiles[website] = find_website_profiles(website)
    profiles = website_profiles[website]
    if instagram_profiles(website):  # the website is the profile
        return profile_url(next(iter(profiles)))
    if len(profiles) == 1 and handle_matches(website_name(website), names):
        return profile_url(next(iter(profiles)))
    profiles = {p for p in profiles if handle_matches(p, names)}
    if len(profiles) != 1:
        return ""
    return profile_url(next(iter(profiles)))


def profile_url(handle: str) -> str:
    return f"https://www.instagram.com/{handle}/"


def find_website_profiles(website: str) -> set[str]:
    """The Instagram profiles a website links to, or that it is, without
    remembering the answer. A failed fetch gives none."""
    profiles = instagram_profiles(website)
    if not profiles and website:
        try:
            response = http.get(website, headers=BROWSER, timeout=WEBSITE_TIMEOUT)
            response.raise_for_status()
        except httpx.HTTPError, httpx.InvalidURL:
            return set()
        profiles = instagram_profiles(response.text)
    return profiles


def profile_name(title: str) -> str:
    """The profile name in a result's title, the text before " (@", such as
    "Picalagartos" in "Picalagartos (@picalagartosmad)"; "" when it has none."""
    return title.split(" (@")[0].strip() if " (@" in title else ""


def short_name(item: Item) -> str:
    """The shortest name the item's pages use that is shorter than its English
    name and has at least 4 letters or digits; "" when none is (FR-032)."""
    shorter = [
        name
        for name in all_names(item)
        if len(name) < len(item.english_name)
        and len(normalize(name).replace(" ", "")) >= MIN_MATCH
    ]
    return min(shorter, key=len, default="")


def counting_profiles(query: str, names: list[str]) -> set[str]:
    """The distinct profiles, in lower case, among an Instagram search's results
    whose profile name or handle matches a name (FR-032). The same profile shown
    twice counts once, and posts and reels don't count."""
    counting = set()
    for result in instagram_results(query):
        for handle in instagram_profiles(result["url"]):
            name = profile_name(result.get("title", ""))
            if any_name_matches(name, names) or handle_matches(handle, names):
                counting.add(handle)
    return counting


def searched_profile(item: Item, google_name: str, city: City) -> str:
    """The item's Instagram profile from a search for its English name and city,
    then, when no profile counts, for its shortest name. Exactly one counting
    profile gives its URL; two or more end the lookup with "" (FR-032, BR-009)."""
    names = [*all_names(item), google_name]
    for name in (item.english_name, short_name(item)):
        if not name:
            continue
        # BR-016: the search name can't mean another city of the same name
        found = counting_profiles(f"{name} {city.search_name} instagram", names)
        if found:  # a tie is uncertain, so no second search either
            return profile_url(found.pop()) if len(found) == 1 else ""
    return ""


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
    website, or by search, only when Google lists it as a business (FR-032) and,
    `with_photos`, its first 3 photos. An item that isn't a place, or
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
            google_name = place.get("displayName", {}).get("text", "")
            # A district, square or street has no business status and no
            # profile of its own, so no website or search is read (FR-032).
            if place.get("businessStatus"):
                names = [*all_names(item), google_name]
                item.instagram_url = instagram_url(place.get("websiteUri", ""), names)
                if not item.instagram_url:
                    try:
                        item.instagram_url = searched_profile(item, google_name, city)
                    except Exception as error:  # noqa: BLE001  no link kept
                        say(
                            f"Instagram · search failed for {item.title}: {error}",
                            error,
                        )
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
