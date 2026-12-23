import base64
import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest

from city_explorer import places
from city_explorer.city import City
from city_explorer.guide import Item, Photo

AMSTERDAM = City(
    name="Amsterdam",
    region="",
    search_name="Amsterdam",
    country="Netherlands",
    language="Dutch",
)
VIEWPORT = {
    "low": {"latitude": 52.27, "longitude": 4.72},
    "high": {"latitude": 52.43, "longitude": 5.07},
}


def photo(name, author="Jan de Vries"):
    return {
        "name": f"places/abc/photos/{name}",
        "authorAttributions": [
            {"displayName": author, "uri": f"https://maps.google.com/contrib/{name}"}
        ],
    }


def place(name, status="OPERATIONAL", photos=("p1",), website=None):
    found = {
        "displayName": {"text": name},
        "googleMapsUri": f"https://maps.google.com/?cid={len(name)}",
        "businessStatus": status,
        "photos": [photo(p) for p in photos],
    }
    if website:
        found["websiteUri"] = website
    return found


CITY = {"viewport": VIEWPORT, "photos": [photo(f"city{n}") for n in range(1, 6)]}


def a_place(english, local=None):
    return Item(
        english, "", english_name=english, local_name=local or english, is_place=True
    )


@pytest.fixture
def google(monkeypatch):
    """Stub Google Places over HTTP. A text search answers from `found`, keyed by
    its query; a photo downloads as a JPEG unless its name is in `broken`. A
    place's website answers from `sites`, keyed by URL, or with a 404."""
    calls = {"found": {}, "searches": [], "photos": [], "broken": set()}
    calls |= {"sites": {}, "fetched": [], "content": {}}

    def handler(request):
        if request.url.host != "places.googleapis.com":
            calls["fetched"].append(str(request.url))
            page = calls["sites"].get(str(request.url))
            return httpx.Response(200, text=page) if page else httpx.Response(404)
        if request.url.path.endswith("places:searchText"):
            body = json.loads(request.content)
            calls["searches"].append((body, request.headers))
            if body["textQuery"] == "Amsterdam, Netherlands":
                result = CITY
            else:
                result = calls["found"].get(body["textQuery"])
            if result == "error":
                return httpx.Response(500)
            if isinstance(result, list):  # several entries, in Google's order
                return httpx.Response(200, json={"places": result})
            return httpx.Response(200, json={"places": [result]} if result else {})
        name = request.url.path.removeprefix("/v1/").removesuffix("/media")
        calls["photos"].append((name, request.url.params))
        short = name.rsplit("/", 1)[-1]
        if short in calls["broken"]:
            return httpx.Response(404)
        content = calls["content"].get(short, b"jpeg")
        return httpx.Response(
            200, content=content, headers={"content-type": "image/jpeg"}
        )

    monkeypatch.setenv("GOOGLE_MAPS_API_KEY", "test-key")
    client = httpx.Client(transport=httpx.MockTransport(handler))
    monkeypatch.setattr(places, "http", client)
    places.forget_answers()
    return calls


def test_a_matching_place_gets_its_maps_link_and_photo(google):
    # FR-009, FR-008
    google["found"]["Rijksmuseum, Amsterdam"] = place("Rijksmuseum")

    [item] = places.open_places([a_place("Rijksmuseum")], AMSTERDAM, 10)

    assert item.maps_url == "https://maps.google.com/?cid=11"
    [photo] = item.photos
    assert photo.data_uri == "data:image/jpeg;base64,anBlZw=="
    assert photo.credit == "Jan de Vries"  # Google requires the credit
    assert photo.credit_url == "https://maps.google.com/contrib/p1"


def test_a_place_with_5_google_photos_shows_its_first_3(google):
    # FR-008, A-034
    names = ("p1", "p2", "p3", "p4", "p5")
    google["found"]["Rijksmuseum, Amsterdam"] = place("Rijksmuseum", photos=names)

    [item] = places.open_places([a_place("Rijksmuseum")], AMSTERDAM, 10)

    assert len(item.photos) == 3
    assert [p.credit_url for p in item.photos] == [
        f"https://maps.google.com/contrib/p{n}" for n in (1, 2, 3)
    ]
    assert [name for name, _ in google["photos"]] == [
        f"places/abc/photos/p{n}" for n in (1, 2, 3)
    ]


def test_a_photo_that_fails_to_download_leaves_the_others(google):
    # FR-022: the item shows the photos that downloaded
    photos = ("p1", "bad", "p3")
    google["found"]["Rijksmuseum, Amsterdam"] = place("Rijksmuseum", photos=photos)
    google["broken"].add("bad")

    [item] = places.open_places([a_place("Rijksmuseum")], AMSTERDAM, 10)

    assert [p.credit_url for p in item.photos] == [
        "https://maps.google.com/contrib/p1",
        "https://maps.google.com/contrib/p3",
    ]


def test_the_search_asks_for_the_place_biased_to_the_city(google):
    # ADR-0003
    places.open_places([a_place("Rijksmuseum")], AMSTERDAM, 10)

    city_search, place_search = google["searches"]
    assert city_search[0]["textQuery"] == "Amsterdam, Netherlands"
    body, headers = place_search
    assert body["textQuery"] == "Rijksmuseum, Amsterdam"
    assert body["locationBias"] == {"rectangle": VIEWPORT}
    assert headers["X-Goog-Api-Key"] == "test-key"
    for field in [
        "displayName",
        "googleMapsUri",
        "photos",
        "businessStatus",
        "websiteUri",
        "userRatingCount",
        "nationalPhoneNumber",
        "regularOpeningHours",
    ]:
        assert f"places.{field}" in headers["X-Goog-FieldMask"]
    assert body["pageSize"] == 5  # BR-023


def test_the_city_is_looked_up_once(google):
    items = [a_place("Rijksmuseum"), a_place("Van Gogh Museum")]

    places.open_places(items, AMSTERDAM, 10)

    queries = [body["textQuery"] for body, _ in google["searches"]]
    assert queries.count("Amsterdam, Netherlands") == 1


@pytest.mark.parametrize(
    ("english", "local", "on_google"),
    [
        ("Rijksmuseum", "Rijksmuseum", "RIJKSMUSEUM"),  # case
        ("Rijksmuseum", "Rijksmuseum", "Rijksmuseum Amsterdam"),  # one contains
        ("NEMO Science Museum", "NEMO", "NEMO"),  # the other way round
        ("The Nine Streets", "De Negen Straatjes", "De Negen Straatjes"),  # local
    ],
)
def test_names_that_match_are_used(google, english, local, on_google):
    google["found"][f"{english}, Amsterdam"] = place(on_google)

    [item] = places.open_places([a_place(english, local)], AMSTERDAM, 10)

    assert item.maps_url


def test_a_place_matches_google_by_another_name_its_pages_use(google):
    # AC-057, BR-021: neither shown name is in Google's, but a page name is.
    google["found"]["Picalagartos Sky Bar, Amsterdam"] = place(
        "Picalagartos \u00b7 Restaurant & Azotea Bar"
    )
    sky_bar = a_place("Picalagartos Sky Bar")
    sky_bar.other_names = ["Picalagartos", "Picalagartos Restaurant & Azotea Bar"]

    [item] = places.open_places([sky_bar], AMSTERDAM, 10)

    assert item.maps_url == "https://maps.google.com/?cid=38"
    assert len(item.photos) == 1


def test_other_names_that_do_not_match_give_no_link(google):
    # AC-057, BR-009
    google["found"]["Picalagartos Sky Bar, Amsterdam"] = place("Hotel Okura")
    sky_bar = a_place("Picalagartos Sky Bar")
    sky_bar.other_names = ["Picalagartos"]

    [item] = places.open_places([sky_bar], AMSTERDAM, 10)

    assert item.maps_url == ""
    assert item.photos == []


def test_a_place_whose_name_does_not_match_gets_no_link_or_photo(google):
    # BR-009, AC-014: an uncertain link is left out, and the item still shows.
    google["found"]["Rijksmuseum, Amsterdam"] = place("Hotel Okura")

    [item] = places.open_places([a_place("Rijksmuseum")], AMSTERDAM, 10)

    assert item.title == "Rijksmuseum"
    assert item.maps_url == ""
    assert item.photos == []
    assert google["photos"] == []


def test_a_place_not_on_google_maps_still_shows(google):
    # AC-014
    [item] = places.open_places([a_place("Tiny Café")], AMSTERDAM, 10)

    assert item.title == "Tiny Café"
    assert item.maps_url == ""


def test_a_closed_place_is_skipped_and_the_next_takes_its_slot(google, capsys):
    # BR-008, AC-015
    google["found"]["Old Bakery, Amsterdam"] = place("Old Bakery", "CLOSED_PERMANENTLY")
    google["found"]["Winkel 43, Amsterdam"] = place("Winkel 43")
    items = [a_place("Old Bakery"), a_place("Winkel 43"), a_place("Moeders")]

    kept = places.open_places(items, AMSTERDAM, 2)

    assert [i.title for i in kept] == ["Winkel 43", "Moeders"]
    assert "Old Bakery is permanently closed" in capsys.readouterr().out


def test_a_closed_status_from_another_place_is_ignored(google):
    # The top result is someone else's: its status says nothing about the item.
    google["found"]["Rijksmuseum, Amsterdam"] = place("Okura", "CLOSED_PERMANENTLY")

    kept = places.open_places([a_place("Rijksmuseum")], AMSTERDAM, 10)

    assert [i.title for i in kept] == ["Rijksmuseum"]


def test_items_that_are_not_places_are_not_looked_up(google):
    items = [Item("Bitterballen", "", english_name="Bitterballen")]

    kept = places.open_places(items, AMSTERDAM, 10)

    assert kept == items
    assert google["searches"] == []


def test_lookups_stop_at_the_limit(google):
    items = [a_place("A"), a_place("B"), a_place("C")]

    kept = places.open_places(items, AMSTERDAM, 1)

    assert [i.title for i in kept] == ["A"]
    assert [body["textQuery"] for body, _ in google["searches"]][1:] == ["A, Amsterdam"]


def test_without_photos_the_place_gets_its_link_only(google):
    # Restaurants under dishes show their names only.
    google["found"]["Winkel 43, Amsterdam"] = place("Winkel 43")

    [item] = places.open_places([a_place("Winkel 43")], AMSTERDAM, 3, with_photos=False)

    assert item.maps_url
    assert item.photos == []
    assert google["photos"] == []


def test_a_photo_that_fails_to_download_leaves_the_item_without_one(google):
    # FR-022
    google["found"]["Rijksmuseum, Amsterdam"] = place("Rijksmuseum", photos=("bad",))
    google["broken"].add("bad")

    [item] = places.open_places([a_place("Rijksmuseum")], AMSTERDAM, 10)

    assert item.maps_url
    assert item.photos == []


def test_a_place_with_no_photos_has_none(google):
    google["found"]["Rijksmuseum, Amsterdam"] = place("Rijksmuseum", photos=())

    [item] = places.open_places([a_place("Rijksmuseum")], AMSTERDAM, 10)

    assert item.maps_url
    assert item.photos == []


def test_a_failed_lookup_keeps_the_item_without_a_link(google, capsys):
    google["found"]["Rijksmuseum, Amsterdam"] = "error"

    [item] = places.open_places([a_place("Rijksmuseum")], AMSTERDAM, 10)

    assert item.maps_url == ""
    assert "lookup failed for Rijksmuseum" in capsys.readouterr().out


def test_photos_are_downloaded_at_a_set_width(google):
    google["found"]["Rijksmuseum, Amsterdam"] = place("Rijksmuseum")

    places.open_places([a_place("Rijksmuseum")], AMSTERDAM, 10)

    [(name, params)] = google["photos"]
    assert name == "places/abc/photos/p1"
    assert params["maxWidthPx"] == str(places.PHOTO_WIDTH)
    assert params["key"] == "test-key"


def test_the_city_gets_its_first_3_photos(google):
    # FR-005, AC-001
    photos = places.city_photos(AMSTERDAM)

    assert len(photos) == 3
    assert [name for name, _ in google["photos"]] == [
        f"places/abc/photos/city{n}" for n in (1, 2, 3)
    ]
    assert all(p.credit == "Jan de Vries" for p in photos)


WEBSITE = "https://winkel43.nl/"


def site_linking(*hrefs):
    links = "".join(f'<a href="{href}">Follow us</a>' for href in hrefs)
    return f"<html><body><h1>Winkel 43</h1>{links}</body></html>"


def open_winkel(google, page):
    google["found"]["Winkel 43, Amsterdam"] = place("Winkel 43", website=WEBSITE)
    if page is not None:
        google["sites"][WEBSITE] = page
    [item] = places.open_places([a_place("Winkel 43")], AMSTERDAM, 3)
    return item


def test_a_site_linking_to_one_instagram_profile_gets_the_link(google):
    # FR-009, BR-009
    page = site_linking(
        "https://www.instagram.com/winkel43/",
        "https://instagram.com/Winkel43?hl=en",  # the same profile again
        "https://www.facebook.com/winkel43",
    )

    item = open_winkel(google, page)

    assert item.instagram_url == "https://www.instagram.com/winkel43/"
    assert google["fetched"] == [WEBSITE]


def test_a_site_linking_to_two_profiles_gets_no_link(google):
    # BR-009, AC-014: the profile may not be the place's own
    page = site_linking(
        "https://www.instagram.com/amsterdamfoodtours/",
        "https://www.instagram.com/amsterdamgroup/",
    )

    assert open_winkel(google, page).instagram_url == ""


def test_a_site_linking_to_a_group_and_the_place_gets_the_place(google):
    # BR-022, AC-058: the group's profile is not the place's own
    page = site_linking(
        "https://www.instagram.com/azoteagrupo/",
        "https://www.instagram.com/winkel43/",
    )

    assert open_winkel(google, page).instagram_url == (
        "https://www.instagram.com/winkel43/"
    )


def test_two_matching_profiles_give_no_link(google):
    # BR-022, AC-058: two matches are uncertain
    page = site_linking(
        "https://www.instagram.com/winkel43/",
        "https://www.instagram.com/winkel43amsterdam/",
    )

    assert open_winkel(google, page).instagram_url == ""


@pytest.mark.parametrize(
    "handle, names, matches",
    [
        ("picalagartosmad", ["Picalagartos"], True),  # the handle holds the name
        ("winkel43", ["Winkel 43 Amsterdam"], True),  # the name holds the handle
        ("azoteagrupo", ["Picalagartos Sky Bar"], False),
        ("bar", ["Bar"], False),  # shorter than 4 characters
        ("bar_amsterdam", ["Bar"], False),
        ("Café.Central_", ["cafe central"], True),  # case, accents, dots, underscores
        ("winkel43", [], False),
    ],
)
def test_handle_matches(handle, names, matches):
    # BR-022
    assert places.handle_matches(handle, names) is matches


def open_site(google, name, website, page):
    google["found"][f"{name}, Madrid"] = place(name, website=website)
    google["sites"][website] = page
    [item] = places.open_places([a_place(name)], MADRID, 3)
    return item


def test_a_club_site_does_not_lend_its_profile_to_the_stadium(google, monkeypatch):
    # BR-022, AC-060: the stadium has no profile of its own
    instagram_says(monkeypatch, {})
    site = "http://www.rayovallecano.es/club/estadio"
    page = site_linking("https://www.instagram.com/rayovallecano/")

    item = open_site(google, "Vallecas Stadium", site, page)

    assert item.instagram_url == ""


def test_a_site_named_like_the_place_gives_its_only_profile(google):
    # BR-022, AC-060: "museodelprado" holds "Museo del Prado"
    site = "https://www.museodelprado.es/"
    page = site_linking("https://www.instagram.com/museoprado/")

    item = open_site(google, "Museo del Prado", site, page)

    assert item.instagram_url == "https://www.instagram.com/museoprado/"


def test_a_website_that_is_a_profile_gives_it(google):
    # BR-022, AC-060: no name match is needed
    site = "https://www.instagram.com/ble_sucre/"

    item = open_site(google, "Sweet Place", site, None)

    assert item.instagram_url == site
    assert google["fetched"] == []


@pytest.mark.parametrize(
    "website, name",
    [
        ("http://www.rayovallecano.es/club/estadio", "rayovallecano"),
        ("https://www.museodelprado.es/", "museodelprado"),
        ("https://winkel43.nl", "winkel43"),
        ("https://shop.example.co.uk/a", "shop.example.co"),
        ("https://localhost/", "localhost"),
        ("not a url", ""),
        ("", ""),
    ],
)
def test_website_name(website, name):
    assert places.website_name(website) == name


def test_a_site_with_no_instagram_profile_gets_no_link(google):
    # AC-014
    page = site_linking("https://www.facebook.com/winkel43")

    assert open_winkel(google, page).instagram_url == ""


def test_posts_reels_and_explore_are_not_profiles(google):
    page = site_linking(
        "https://www.instagram.com/p/C1a2b3c4/",
        "https://www.instagram.com/reel/C9x8y7/",
        "https://www.instagram.com/explore/tags/applepie/",
        "https://www.instagram.com/winkel43/",
    )

    assert open_winkel(google, page).instagram_url == (
        "https://www.instagram.com/winkel43/"
    )


def test_only_posts_give_no_link(google):
    page = site_linking(
        "https://www.instagram.com/p/C1a2b3c4/", "https://www.instagram.com/reels/"
    )

    assert open_winkel(google, page).instagram_url == ""


def test_a_site_that_fails_to_load_gives_no_link(google):
    # The 404 keeps the place, with its Maps link and no Instagram link.
    item = open_winkel(google, None)

    assert item.maps_url
    assert item.instagram_url == ""


def test_a_website_that_is_an_instagram_profile_is_used_as_it_is(google):
    # Google lists the profile as the place's own website.
    profile = "https://www.instagram.com/winkel43/"
    google["found"]["Winkel 43, Amsterdam"] = place("Winkel 43", website=profile)

    [item] = places.open_places([a_place("Winkel 43")], AMSTERDAM, 3)

    assert item.instagram_url == profile
    assert google["fetched"] == []


def test_a_place_without_a_website_fetches_nothing(google):
    google["found"]["Winkel 43, Amsterdam"] = place("Winkel 43")

    [item] = places.open_places([a_place("Winkel 43")], AMSTERDAM, 3)

    assert item.instagram_url == ""
    assert google["fetched"] == []


def test_a_place_whose_name_does_not_match_fetches_no_website(google):
    # BR-009: the website is someone else's
    google["found"]["Winkel 43, Amsterdam"] = place("Okura", website=WEBSITE)
    google["sites"][WEBSITE] = site_linking("https://www.instagram.com/okura/")

    [item] = places.open_places([a_place("Winkel 43")], AMSTERDAM, 3)

    assert item.instagram_url == ""
    assert google["fetched"] == []


def test_a_missing_key_is_explained(monkeypatch):
    monkeypatch.delenv("GOOGLE_MAPS_API_KEY", raising=False)
    places.forget_answers()

    with pytest.raises(RuntimeError, match="GOOGLE_MAPS_API_KEY"):
        places.open_places([a_place("Rijksmuseum")], AMSTERDAM, 10)


def test_a_place_shown_twice_is_looked_up_once(google):
    # Q-002: a restaurant under two dishes costs one search, fetch and download.
    google["found"]["Winkel 43, Amsterdam"] = place("Winkel 43", website=WEBSITE)
    google["sites"][WEBSITE] = site_linking("https://www.instagram.com/winkel43/")

    places.open_places([a_place("Winkel 43")], AMSTERDAM, 3)
    [item] = places.open_places([a_place("Winkel 43")], AMSTERDAM, 3)

    queries = [body["textQuery"] for body, _ in google["searches"]]
    assert queries.count("Winkel 43, Amsterdam") == 1
    assert google["fetched"] == [WEBSITE]
    assert len(google["photos"]) == 1
    assert item.maps_url
    assert item.instagram_url == "https://www.instagram.com/winkel43/"
    assert item.photos[0].data_uri == "data:image/jpeg;base64,anBlZw=="


def test_a_place_not_found_is_not_searched_again(google):
    places.open_places([a_place("Tiny Café")], AMSTERDAM, 3)
    places.open_places([a_place("Tiny Café")], AMSTERDAM, 3)

    queries = [body["textQuery"] for body, _ in google["searches"]]
    assert queries.count("Tiny Café, Amsterdam") == 1


def test_a_failed_search_is_asked_again(google):
    # An error isn't an answer: the next lookup may succeed.
    google["found"]["Rijksmuseum, Amsterdam"] = "error"
    places.open_places([a_place("Rijksmuseum")], AMSTERDAM, 3)
    google["found"]["Rijksmuseum, Amsterdam"] = place("Rijksmuseum")

    [item] = places.open_places([a_place("Rijksmuseum")], AMSTERDAM, 3)

    assert item.maps_url


def age_saved_answers(folder, days):
    """Make every answer saved in `folder` `days` old."""
    for path in folder.rglob("*.json"):
        saved = json.loads(path.read_text("utf-8"))
        saved["saved"] = (datetime.now(UTC) - timedelta(days=days)).isoformat()
        path.write_text(json.dumps(saved), "utf-8")


def test_a_cached_place_makes_no_google_call_in_the_next_run(google, disk_cache):
    # ADR-0006: the next run reads the place and its photo from the disk.
    google["found"]["Rijksmuseum, Amsterdam"] = place("Rijksmuseum")
    places.open_places([a_place("Rijksmuseum")], AMSTERDAM, 3)
    places.forget_answers()  # a new run
    google["searches"].clear()
    google["photos"].clear()

    [item] = places.open_places([a_place("Rijksmuseum")], AMSTERDAM, 3)

    assert google["searches"] == []
    assert google["photos"] == []
    assert item.maps_url == "https://maps.google.com/?cid=11"
    assert item.photos[0].data_uri == "data:image/jpeg;base64,anBlZw=="
    assert item.photos[0].credit == "Jan de Vries"


def test_a_place_not_found_is_cached_too(google, disk_cache):
    places.open_places([a_place("Tiny Café")], AMSTERDAM, 3)
    places.forget_answers()
    google["searches"].clear()

    places.open_places([a_place("Tiny Café")], AMSTERDAM, 3)

    assert google["searches"] == []


def test_a_cached_answer_older_than_7_days_is_fetched_again(google, disk_cache):
    # A-029, BR-008: a place that has since closed is left out.
    google["found"]["Rijksmuseum, Amsterdam"] = place("Rijksmuseum")
    places.open_places([a_place("Rijksmuseum")], AMSTERDAM, 3)
    places.forget_answers()
    age_saved_answers(disk_cache, days=8)
    google["found"]["Rijksmuseum, Amsterdam"] = place(
        "Rijksmuseum", "CLOSED_PERMANENTLY"
    )

    kept = places.open_places([a_place("Rijksmuseum")], AMSTERDAM, 3)

    assert kept == []


def test_a_cached_answer_up_to_7_days_old_is_used(google, disk_cache):
    google["found"]["Rijksmuseum, Amsterdam"] = place("Rijksmuseum")
    places.open_places([a_place("Rijksmuseum")], AMSTERDAM, 3)
    places.forget_answers()
    age_saved_answers(disk_cache, days=6)
    google["searches"].clear()

    places.open_places([a_place("Rijksmuseum")], AMSTERDAM, 3)

    assert google["searches"] == []


def test_a_failed_photo_download_is_not_saved(google, disk_cache):
    google["found"]["Rijksmuseum, Amsterdam"] = place("Rijksmuseum")
    google["broken"].add("p1")
    places.open_places([a_place("Rijksmuseum")], AMSTERDAM, 3)
    places.forget_answers()
    google["broken"].clear()

    [item] = places.open_places([a_place("Rijksmuseum")], AMSTERDAM, 3)

    assert item.photos != []


# Google photos for items that aren't places (FR-029, BR-014, ADR-0019)


def a_dish(english, local=None, shown=0):
    """A dish with `shown` web photos already, each with its own bytes."""
    web = [
        Photo(f"data:image/jpeg;base64,d2Vi{n}", "a.com", source="")
        for n in range(shown)
    ]
    return Item(
        english, "", english_name=english, local_name=local or english, photos=web
    )


def three_photos(google, names=("g1", "g2", "g3")):
    for n, name in enumerate(names):
        google["content"][name] = f"google{n}".encode()
    return names


def test_a_dish_gets_google_photos_from_an_exactly_matching_maps_entry(google):
    # FR-029: the web gave 1 image, Google's exact match fills the other 2
    names = three_photos(google)
    google["found"]["Bitterballen, Amsterdam"] = place("Bitterballen", photos=names)
    item = a_dish("Bitterballen", shown=1)

    places.add_google_photos([item], AMSTERDAM)

    assert len(item.photos) == 3
    assert item.photos[0].source == ""  # the web photo stays first
    assert [p.credit_url for p in item.photos[1:]] == [
        "https://maps.google.com/contrib/g1",
        "https://maps.google.com/contrib/g2",
    ]
    assert len(google["photos"]) == 2  # stops once the item has 3
    assert item.maps_url == ""  # a dish gets photos only, no link (BR-009)


def test_the_dish_search_asks_for_names_and_photos_only(google):
    places.add_google_photos([a_dish("Bitterballen")], AMSTERDAM)

    [(body, headers)] = [s for s in google["searches"] if "Bitter" in s[0]["textQuery"]]
    assert body["textQuery"] == "Bitterballen, Amsterdam"
    assert body["locationBias"] == {"rectangle": VIEWPORT}
    assert headers["X-Goog-FieldMask"] == "places.displayName,places.photos"


def test_a_maps_entry_that_only_contains_the_dish_gives_no_photo(google):
    # AC-024, BR-014: a shop named after the dish isn't the dish
    names = three_photos(google)
    google["found"]["Stroopwafel, Amsterdam"] = place(
        "Van Wonderen Stroopwafels", photos=names
    )
    item = a_dish("Stroopwafel")

    places.add_google_photos([item], AMSTERDAM)

    assert item.photos == []
    assert google["photos"] == []


def test_the_exact_match_ignores_case_accents_and_takes_the_local_name(google):
    names = three_photos(google)
    google["found"]["Pea soup, Amsterdam"] = place("ERWTENSOEP", photos=names)
    item = a_dish("Pea soup", "Erwtensoep")

    places.add_google_photos([item], AMSTERDAM)

    assert len(item.photos) == 3


def test_a_google_photo_the_dish_already_shows_is_skipped(google):
    # BR-014: an item never shows the same image twice
    names = three_photos(google)
    google["content"]["g1"] = b"web0"  # the same bytes as the web photo
    google["found"]["Bitterballen, Amsterdam"] = place("Bitterballen", photos=names)
    web = Photo("data:image/png;base64," + base64.b64encode(b"web0").decode(), "a.com")
    item = Item("Bitterballen", english_name="Bitterballen", photos=[web])

    places.add_google_photos([item], AMSTERDAM)

    assert [p.credit_url for p in item.photos[1:]] == [
        "https://maps.google.com/contrib/g2",
        "https://maps.google.com/contrib/g3",
    ]


def test_places_and_items_with_3_photos_get_no_google_search(google):
    place_item = a_place("Rijksmuseum")
    full = a_dish("Bitterballen", shown=3)

    places.add_google_photos([place_item, full], AMSTERDAM)

    assert google["searches"] == []
    assert place_item.photos == [] and len(full.photos) == 3


def test_a_failed_google_search_leaves_the_dish_as_it_was(google, capsys):
    google["found"]["Bitterballen, Amsterdam"] = "error"
    item = a_dish("Bitterballen", shown=1)

    places.add_google_photos([item], AMSTERDAM)

    assert len(item.photos) == 1
    assert "photo lookup failed for Bitterballen" in capsys.readouterr().out


def test_a_google_entry_in_another_script_matches_the_local_name(google):
    # AC-036, BR-017: "浅草寺" used to normalize to "" and never match
    tokyo = City(
        name="Tokyo",
        region="",
        search_name="Tokyo",
        country="Japan",
        language="Japanese",
    )
    google["found"]["Senso-ji, Tokyo"] = place("浅草寺")

    [item] = places.open_places([a_place("Senso-ji", "浅草寺")], tokyo, 10)

    assert item.maps_url


def test_a_dish_takes_photos_only_from_an_entry_with_exactly_its_name_in_any_script(
    google,
):
    # BR-014, BR-017
    tokyo = City(
        name="Tokyo",
        region="",
        search_name="Tokyo",
        country="Japan",
        language="Japanese",
    )
    names = three_photos(google)
    google["found"]["Ramen, Tokyo"] = place("ラーメン", photos=names)
    exact = a_dish("Ramen", "ラーメン")
    google["found"]["Tonkotsu, Tokyo"] = place("一蘭 ラーメン", photos=names)
    contains = a_dish("Tonkotsu", "ラーメン")

    places.add_google_photos([exact, contains], tokyo)

    assert len(exact.photos) == 3
    assert contains.photos == []


def test_google_lookups_use_the_search_name(google):
    # BR-016: both the link lookup and the photo lookup
    venezuela = City(
        name="Valencia",
        region="",
        search_name="Valencia, Venezuela",
        country="Venezuela",
        language="Spanish",
    )

    places.open_places([a_place("Teatro Municipal")], venezuela, 10)
    places.add_google_photos([a_dish("Hallaca")], venezuela)

    queries = [body["textQuery"] for body, _ in google["searches"]]
    assert "Teatro Municipal, Valencia, Venezuela" in queries
    assert "Hallaca, Valencia, Venezuela" in queries
    assert "Valencia, Venezuela" in queries  # the city's own area


# Instagram search (FR-032, AC-059)


def profile(handle, title):
    return {"url": f"https://www.instagram.com/{handle}/", "title": title}


def instagram_says(monkeypatch, answers):
    """Stub the Instagram search: each query answers from `answers`, or finds
    nothing. Returns the queries asked, in order."""
    asked = []

    def fake(query):
        asked.append(query)
        answer = answers.get(query, [])
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(places, "instagram_results", fake)
    return asked


MADRID = City(
    name="Madrid",
    region="",
    search_name="Madrid",
    country="Spain",
    language="Spanish",
)


def open_picalagartos(google, website=None):
    google["found"]["Picalagartos Sky Bar, Madrid"] = place(
        "Picalagartos · Restaurant & Azotea Bar", website=website
    )
    item = a_place("Picalagartos Sky Bar")
    item.other_names = ["Picalagartos"]
    [item] = places.open_places([item], MADRID, 3)
    return item


PICALAGARTOS = "https://www.instagram.com/picalagartosmad/"


def test_a_profile_found_by_its_profile_name_is_linked(google, monkeypatch):
    # AC-059: the handle doesn't hold "Picalagartos Sky Bar"; the profile name matches
    title = "Picalagartos (@picalagartosmad) • Instagram photos and videos"
    instagram_says(
        monkeypatch,
        {"Picalagartos Sky Bar Madrid instagram": [profile("x", "Other (@x)")]}
        | {"Picalagartos Madrid instagram": [profile("picalagartosmad", title)]},
    )

    assert open_picalagartos(google).instagram_url == PICALAGARTOS


def test_a_profile_found_by_its_handle_is_linked(google, monkeypatch):
    # FR-032: the title has no profile name, the handle holds the name
    instagram_says(
        monkeypatch,
        {
            "Picalagartos Sky Bar Madrid instagram": [
                profile("picalagartosmad", "Instagram photos and videos")
            ]
        },
    )

    assert open_picalagartos(google).instagram_url == PICALAGARTOS


def test_a_second_search_with_the_shortest_name_finds_the_profile(google, monkeypatch):
    # AC-059: the English name's search comes first and finds no counting profile
    asked = instagram_says(
        monkeypatch,
        {
            "Picalagartos Madrid instagram": [
                profile("picalagartosmad", "Picalagartos (@picalagartosmad)")
            ]
        },
    )

    assert open_picalagartos(google).instagram_url == PICALAGARTOS
    assert asked == [
        "Picalagartos Sky Bar Madrid instagram",
        "Picalagartos Madrid instagram",
    ]


def test_two_counting_profiles_give_no_link_and_no_second_search(google, monkeypatch):
    # AC-059, BR-009
    asked = instagram_says(
        monkeypatch,
        {
            "Picalagartos Sky Bar Madrid instagram": [
                profile("picalagartosmad", "Picalagartos (@picalagartosmad)"),
                profile("picalagartossevilla", "Picalagartos (@picalagartossevilla)"),
            ]
        },
    )

    assert open_picalagartos(google).instagram_url == ""
    assert asked == ["Picalagartos Sky Bar Madrid instagram"]


def test_the_same_profile_twice_counts_once(google, monkeypatch):
    # AC-059
    google["found"]["Mercado San Miguel, Madrid"] = place("Mercado San Miguel")
    instagram_says(
        monkeypatch,
        {
            "Mercado San Miguel Madrid instagram": [
                profile("MERCADOSANMIGUEL", "Mercado San Miguel (@MERCADOSANMIGUEL)"),
                profile("mercadosanmiguel", "Mercado San Miguel (@mercadosanmiguel)"),
            ]
        },
    )

    [item] = places.open_places([a_place("Mercado San Miguel")], MADRID, 3)

    assert item.instagram_url == "https://www.instagram.com/mercadosanmiguel/"


def test_no_counting_result_gives_no_link(google, monkeypatch):
    # AC-059: posts, other places and no results, after both searches
    asked = instagram_says(
        monkeypatch,
        {
            "Picalagartos Sky Bar Madrid instagram": [
                {"url": "https://www.instagram.com/p/abc/", "title": "Picalagartos"},
                profile("azoteagrupo", "Azotea Grupo (@azoteagrupo)"),
            ]
        },
    )

    assert open_picalagartos(google).instagram_url == ""
    assert len(asked) == 2


@pytest.mark.parametrize(
    "english, others, short",
    [
        ("Picalagartos Sky Bar", ["Picalagartos", "Pica"], "Pica"),
        ("Picalagartos Sky Bar", ["Bar"], ""),  # under 4 characters
        ("Winkel 43", ["Winkel 43"], ""),  # not shorter
        ("Winkel 43", [], ""),
    ],
)
def test_short_name(english, others, short):
    item = a_place(english)
    item.other_names = others

    assert places.short_name(item) == short


@pytest.mark.parametrize(
    "title, name",
    [
        ("Picalagartos (@picalagartosmad)", "Picalagartos"),
        ("Picalagartos (@picalagartosmad) • Instagram photos", "Picalagartos"),
        ("Instagram photos and videos", ""),
        ("", ""),
    ],
)
def test_profile_name(title, name):
    assert places.profile_name(title) == name


def test_a_website_profile_skips_the_search(google, monkeypatch):
    # FR-032: only a place whose website gives no profile is searched
    asked = instagram_says(monkeypatch, {})
    page = site_linking("https://www.instagram.com/winkel43/")

    assert open_winkel(google, page).instagram_url.endswith("/winkel43/")
    assert asked == []


def test_an_area_gets_no_instagram_and_no_search(google, monkeypatch):
    # FR-032, AC-061: a district has no business status, so neither its website
    # nor the Instagram search is read
    def fail(query):
        raise AssertionError(f"searched Instagram for {query}")

    monkeypatch.setattr(places, "instagram_results", fail)
    google["found"]["De Wallen, Amsterdam"] = place(
        "De Wallen", status=None, website=WEBSITE
    )
    google["sites"][WEBSITE] = site_linking("https://www.instagram.com/dewallen/")

    [item] = places.open_places([a_place("De Wallen")], AMSTERDAM, 3)

    assert item.maps_url
    assert item.instagram_url == ""


def test_a_business_is_still_searched(google, monkeypatch):
    # FR-032: a place with a business status keeps the search
    asked = instagram_says(
        monkeypatch,
        {
            "Winkel 43 Amsterdam instagram": [
                profile("winkel43", "Winkel 43 (@winkel43)")
            ]
        },
    )

    item = open_winkel(google, None)

    assert item.instagram_url.endswith("/winkel43/")
    assert asked == ["Winkel 43 Amsterdam instagram"]


def test_a_place_not_on_google_is_not_searched(google, monkeypatch):
    asked = instagram_says(monkeypatch, {})

    places.open_places([a_place("Winkel 43")], AMSTERDAM, 3)

    assert asked == []


def test_a_failed_instagram_search_keeps_the_item(google, monkeypatch, capsys):
    instagram_says(
        monkeypatch,
        {"Winkel 43 Amsterdam instagram": ValueError("bad key")},
    )

    item = open_winkel(google, None)

    assert item.instagram_url == ""
    assert item.maps_url
    assert "bad key" in capsys.readouterr().out


# The Maps entry with the most information (BR-023, AC-062)


def rich(name, status="OPERATIONAL", reviews=100, **extra):
    """An entry with reviews, photos, a website, opening hours and a status."""
    return (
        place(name, status, website="https://example.com")
        | {
            "userRatingCount": reviews,
            "nationalPhoneNumber": "+34 91 000 00 00",
            "regularOpeningHours": {"weekdayDescriptions": ["Mon: 9-17"]},
        }
        | extra
    )


def searched(google):
    return [body["textQuery"] for body, _ in google["searches"]]


def maps_of(google, item_name="Moncloa Lighthouse", city=AMSTERDAM):
    [item] = places.open_places([a_place(item_name, "Faro de Moncloa")], city, 3)
    return item.maps_url


def test_the_matching_entry_with_more_information_is_chosen(google):
    # AC-062: both entries are open; the bare one comes first.
    bare = place("Winkel 43 Bar", photos=())
    full = rich("Winkel 43")
    google["found"]["Winkel 43, Amsterdam"] = [bare, full]

    [item] = places.open_places([a_place("Winkel 43")], AMSTERDAM, 3)

    assert item.maps_url == full["googleMapsUri"]


def test_a_richer_entry_that_does_not_match_is_never_chosen(google):
    # AC-062, BR-021
    google["found"]["Winkel 43, Amsterdam"] = [
        place("Winkel 43", photos=()),
        rich("Hotel Okura"),
    ]

    [item] = places.open_places([a_place("Winkel 43")], AMSTERDAM, 3)

    assert item.maps_url == place("Winkel 43")["googleMapsUri"]


def test_equal_scores_keep_googles_order():
    first, second = place("Winkel 43"), place("Winkel 43 Bar")

    assert places.info_score(first) == places.info_score(second)
    assert places.richest([first, second]) is first


def test_more_reviews_break_a_tie():
    few, many = rich("Winkel 43", reviews=10), rich("Winkel 43 Bar", reviews=900)

    assert places.richest([few, many]) is many


def test_a_closed_entry_is_never_chosen_even_when_richer(google):
    # AC-062: a place that moved isn't removed by its old address's entry.
    google["found"]["Winkel 43, Amsterdam"] = [
        rich("Winkel 43", "CLOSED_PERMANENTLY", reviews=5000),
        place("Winkel 43 Bar"),
    ]

    [item] = places.open_places([a_place("Winkel 43")], AMSTERDAM, 3)

    assert item.maps_url == place("Winkel 43 Bar")["googleMapsUri"]


MADRID = City(
    name="Madrid",
    region="",
    search_name="Madrid",
    country="Spain",
    language="Spanish",
)


def moncloa(google):
    """The Moncloa Lighthouse as Google answers it (A-054): the bare entry for
    the guide's query, and the rich one when the query names the country."""
    bare = place("Faro de Moncloa", status=None)
    bare["businessStatus"] = ""
    google["found"]["Moncloa Lighthouse, Madrid"] = [bare]
    google["found"]["Moncloa Lighthouse, Madrid, Spain"] = [
        rich("Moncloa's Lighthouse", reviews=4450)
    ]
    return bare


def test_a_thin_entry_searches_again_with_the_country(google):
    # AC-062
    moncloa(google)
    google["found"]["Madrid, Spain"] = CITY

    [item] = places.open_places(
        [a_place("Moncloa Lighthouse", "Faro de Moncloa")], MADRID, 3
    )

    assert "Moncloa Lighthouse, Madrid, Spain" in searched(google)
    assert item.maps_url == rich("Moncloa's Lighthouse")["googleMapsUri"]


def test_an_entry_with_a_business_status_searches_once(google):
    google["found"]["Winkel 43, Amsterdam"] = [place("Winkel 43")]

    places.open_places([a_place("Winkel 43")], AMSTERDAM, 3)

    assert searched(google).count("Winkel 43, Amsterdam, Netherlands") == 0


def test_no_matching_entry_searches_once(google):
    google["found"]["Winkel 43, Amsterdam"] = [place("Hotel Okura")]

    [item] = places.open_places([a_place("Winkel 43")], AMSTERDAM, 3)

    assert item.maps_url == ""
    assert len([q for q in searched(google) if q.startswith("Winkel")]) == 1


def test_the_country_is_not_added_twice(google):
    venezuela = City(
        name="Valencia",
        region="",
        search_name="Valencia, Venezuela",
        country="Venezuela",
        language="Spanish",
    )
    thin = place("Teatro Municipal")
    thin["businessStatus"] = ""
    google["found"]["Teatro Municipal, Valencia, Venezuela"] = [thin]

    places.open_places([a_place("Teatro Municipal")], venezuela, 3)

    assert searched(google).count("Teatro Municipal, Valencia, Venezuela") == 1
    assert places.second_query(a_place("Teatro Municipal"), venezuela) == (
        "Teatro Municipal, Valencia, Venezuela"
    )


def test_a_tie_across_searches_keeps_the_first_searchs_entry(google):
    # Both are thin and equal, so the first search's entry stays.
    first = place("Winkel 43")
    first["businessStatus"] = ""
    second = place("Winkel 43 Bar")
    second["businessStatus"] = ""
    google["found"]["Winkel 43, Amsterdam"] = [first]
    google["found"]["Winkel 43, Amsterdam, Netherlands"] = [second]

    [item] = places.open_places([a_place("Winkel 43")], AMSTERDAM, 3)

    assert item.maps_url == first["googleMapsUri"]


def test_only_closed_entries_search_again_with_the_country(google):
    # AC-062: the second search's open entry keeps the place.
    google["found"]["Winkel 43, Amsterdam"] = [place("Winkel 43", "CLOSED_PERMANENTLY")]
    google["found"]["Winkel 43, Amsterdam, Netherlands"] = [place("Winkel 43 Bar")]

    kept = places.open_places([a_place("Winkel 43")], AMSTERDAM, 3)

    assert [i.title for i in kept] == ["Winkel 43"]
    assert kept[0].maps_url == place("Winkel 43 Bar")["googleMapsUri"]


def test_a_place_closed_in_both_searches_is_left_out(google):
    # AC-062, BR-008
    google["found"]["Winkel 43, Amsterdam"] = [place("Winkel 43", "CLOSED_PERMANENTLY")]
    google["found"]["Winkel 43, Amsterdam, Netherlands"] = [
        place("Winkel 43 Bar", "CLOSED_PERMANENTLY")
    ]

    assert places.open_places([a_place("Winkel 43")], AMSTERDAM, 3) == []


def test_a_failed_second_search_keeps_the_first_entry(google, capsys):
    thin = place("Winkel 43")
    thin["businessStatus"] = ""
    google["found"]["Winkel 43, Amsterdam"] = [thin]
    google["found"]["Winkel 43, Amsterdam, Netherlands"] = "error"

    [item] = places.open_places([a_place("Winkel 43")], AMSTERDAM, 3)

    assert item.maps_url == thin["googleMapsUri"]
    assert "second search failed" in capsys.readouterr().out


def test_the_second_search_is_cached_under_its_own_key(google, disk_cache):
    # ADR-0006: the first search's key doesn't change, the second has its own.
    moncloa(google)
    google["found"]["Madrid, Spain"] = CITY
    item = a_place("Moncloa Lighthouse", "Faro de Moncloa")
    places.open_places([item], MADRID, 3)
    places.forget_answers()  # a new run
    google["searches"].clear()

    places.open_places([a_place("Moncloa Lighthouse", "Faro de Moncloa")], MADRID, 3)

    assert google["searches"] == []
    kinds = {f.name for f in (disk_cache / "places").glob("*.json")}
    assert len(kinds) == 3  # the city, the first search and the second


@pytest.mark.parametrize(
    "entry, score",
    [
        ({}, (0, 0)),
        ({"businessStatus": "OPERATIONAL"}, (1, 0)),
        ({"photos": [{}], "websiteUri": "https://a.nl"}, (2, 0)),
        ({"userRatingCount": 40, "nationalPhoneNumber": "020"}, (2, 40)),
        (rich("Winkel 43", reviews=7), (6, 7)),
    ],
)
def test_info_score(entry, score):
    assert places.info_score(entry) == score


@pytest.mark.parametrize(
    "found, names, matches",
    [
        ("Moncloa's Lighthouse", ["Moncloa Lighthouse", "Faro de Moncloa"], True),
        ("Moncloa\u2019s Lighthouse", ["Moncloa Lighthouse"], True),
        ("Moncloa Lighthouse", ["Moncloa's Lighthouse"], True),
        ("Winkel 43's Bar", ["Winkel 43"], True),
        ("Moncloas Lighthouse", ["Moncloa Lighthouse"], False),  # no apostrophe
        ("Hotel Okura", ["Moncloa Lighthouse"], False),
    ],
)
def test_a_possessive_does_not_stop_names_matching(found, names, matches):
    # BR-021, A-055
    assert places.any_name_matches(found, names) is matches


# Opus matches the names that code can't (BR-021, AC-071, ADR-0020)


def opus_picks(monkeypatch, pick):
    """Stub Opus's match: it picks the entry named `pick`, or none. Returns the
    calls made, each as (the place's names, the entries' names)."""
    calls = []

    def fake(names, entries, city):
        calls.append((names, entries))
        if isinstance(pick, Exception):
            raise pick
        return entries.index(pick) if pick else None

    monkeypatch.setattr(places, "match_entry", fake)
    return calls


CUYP = "Albert Cuyp Market, Amsterdam"


def cuyp_market():
    return a_place("Albert Cuyp Market", "Albert Cuypmarkt")


def test_an_entry_spelled_differently_gets_the_link(google, monkeypatch):
    # AC-071
    google["found"][CUYP] = [place("Albert Cuyp Markt")]
    calls = opus_picks(monkeypatch, "Albert Cuyp Markt")

    [item] = places.open_places([cuyp_market()], AMSTERDAM, 10)

    assert item.maps_url == "https://maps.google.com/?cid=17"
    assert len(item.photos) == 1
    [(names, entries)] = calls
    assert names == ["Albert Cuyp Market", "Albert Cuypmarkt"]  # each name once
    assert entries == ["Albert Cuyp Markt"]


def test_no_entry_picked_gives_no_link(google, monkeypatch):
    # AC-071, BR-009
    google["found"]["Stamppot Amsterdam, Amsterdam"] = [
        place("Moeders"),
        place("The Pantry"),
    ]
    calls = opus_picks(monkeypatch, None)

    [item] = places.open_places([a_place("Stamppot Amsterdam")], AMSTERDAM, 10)

    assert len(calls) == 1
    assert item.maps_url == ""
    assert item.photos == []


def test_opus_is_not_asked_when_a_name_matches(google, monkeypatch):
    google["found"][CUYP] = [place("Albert Cuyp Markt"), place("Albert Cuyp Market")]
    calls = opus_picks(monkeypatch, "Albert Cuyp Markt")

    [item] = places.open_places([cuyp_market()], AMSTERDAM, 10)

    assert calls == []
    assert item.maps_url == "https://maps.google.com/?cid=18"


def test_opus_is_not_asked_when_google_returns_nothing(google, monkeypatch):
    calls = opus_picks(monkeypatch, None)

    places.open_places([cuyp_market()], AMSTERDAM, 10)

    assert calls == []


def test_a_picked_entry_that_is_closed_leaves_the_place_out(google, monkeypatch):
    # BR-008: the picked entry counts as the matching one
    google["found"][CUYP] = [place("Albert Cuyp Markt", "CLOSED_PERMANENTLY")]
    opus_picks(monkeypatch, "Albert Cuyp Markt")

    assert places.open_places([cuyp_market()], AMSTERDAM, 10) == []


def test_a_thin_picked_entry_searches_again_with_the_country(google, monkeypatch):
    # BR-023 applies to the picked entry; Opus is asked about the first search only
    thin = place("Albert Cuyp Markt", status=None, photos=())
    google["found"][CUYP] = [thin]
    second = f"{CUYP}, Netherlands"
    google["found"][second] = [place("Albert Cuyp Market")]
    calls = opus_picks(monkeypatch, "Albert Cuyp Markt")

    [item] = places.open_places([cuyp_market()], AMSTERDAM, 10)

    assert len(calls) == 1
    assert item.maps_url == "https://maps.google.com/?cid=18"


def test_a_failed_match_keeps_the_item_without_a_link(google, monkeypatch, capsys):
    google["found"][CUYP] = [place("Albert Cuyp Markt")]
    opus_picks(monkeypatch, RuntimeError("overloaded"))

    [item] = places.open_places([cuyp_market()], AMSTERDAM, 10)

    assert item.maps_url == ""
    assert "Albert Cuyp Market: overloaded" in capsys.readouterr().out
