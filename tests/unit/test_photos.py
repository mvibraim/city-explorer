import base64

import httpx
import pytest

from city_explorer import cache, photos
from city_explorer.city import City
from city_explorer.guide import Item, Photo

AMSTERDAM = City(
    name="Amsterdam",
    region="",
    search_name="Amsterdam",
    country="Netherlands",
    language="Dutch",
)


def dish(name):
    return Item(name, f"About {name}", english_name=name)


@pytest.fixture
def web(monkeypatch):
    """Stub Tavily's image search and the image downloads. `images` maps a query
    to its image URLs; `served` maps a URL to (status, content type, bytes)."""
    calls = {"images": {}, "served": {}, "queries": [], "options": [], "fetched": []}

    class FakeTavily:
        def __init__(self, **options):
            calls["options"].append(options)

        def invoke(self, args):
            calls["queries"].append(args["query"])
            found = calls["images"].get(args["query"], [])
            if found == "error":
                return {"error": RuntimeError("Tavily is down")}
            return {"images": found, "results": []}

    def handler(request):
        url = str(request.url)
        calls["fetched"].append(url)
        status, kind, content = calls["served"].get(url, (404, "text/html", b""))
        return httpx.Response(status, content=content, headers={"content-type": kind})

    monkeypatch.setattr(photos, "TavilySearch", FakeTavily)
    monkeypatch.setattr(
        photos, "http", httpx.Client(transport=httpx.MockTransport(handler))
    )
    return calls


JPEG = (200, "image/jpeg", b"jpeg")


def test_an_item_that_is_not_a_place_gets_up_to_3_web_images(web):
    # FR-008, FR-012: a dish gets up to 3 photos, in Tavily's order
    urls = [f"https://www.example{n}.com/stroopwafel.jpg" for n in range(1, 6)]
    web["images"]["Stroopwafel Amsterdam"] = urls
    for n, url in enumerate(urls):
        web["served"][url] = (200, "image/jpeg", f"jpeg{n}".encode())
    item = dish("Stroopwafel")

    photos.add_web_photos([item], AMSTERDAM)

    assert [p.credit_url for p in item.photos] == urls[:3]
    assert item.photos[0] == Photo(
        "data:image/jpeg;base64,anBlZzA=",
        "example1.com",
        "https://www.example1.com/stroopwafel.jpg",
        source="",
    )
    assert web["fetched"] == urls[:3]  # stops once it has 3


def test_a_failed_2nd_link_still_gives_3_from_the_links_after_it(web):
    urls = [f"https://a.com/{n}.jpg" for n in range(1, 6)]
    web["images"]["Stroopwafel Amsterdam"] = urls
    for n, url in enumerate(urls):
        web["served"][url] = (200, "image/jpeg", f"jpeg{n}".encode())
    del web["served"][urls[1]]  # 404
    item = dish("Stroopwafel")

    photos.add_web_photos([item], AMSTERDAM)

    assert [p.credit_url for p in item.photos] == [urls[0], urls[2], urls[3]]


def test_two_links_with_the_same_bytes_count_once(web):
    # BR-014: sites reuse an image under several links
    urls = ["https://a.com/1.jpg", "https://b.com/copy.jpg", "https://c.com/2.jpg"]
    web["images"]["Stroopwafel Amsterdam"] = urls
    web["served"][urls[0]] = JPEG
    web["served"][urls[1]] = JPEG  # the same bytes as the first
    web["served"][urls[2]] = (200, "image/jpeg", b"other")
    item = dish("Stroopwafel")

    photos.add_web_photos([item], AMSTERDAM)

    assert [p.credit_url for p in item.photos] == [urls[0], urls[2]]


def test_an_item_with_2_photos_takes_1_more(web):
    urls = [f"https://a.com/{n}.jpg" for n in range(1, 4)]
    web["images"]["Stroopwafel Amsterdam"] = urls
    for n, url in enumerate(urls):
        web["served"][url] = (200, "image/jpeg", f"jpeg{n}".encode())
    item = dish("Stroopwafel")
    item.photos = [Photo(f"data:image/jpeg;base64,x{n}", "Jan") for n in range(2)]

    photos.add_web_photos([item], AMSTERDAM)

    assert [p.credit_url for p in item.photos[2:]] == urls[:1]
    assert web["fetched"] == urls[:1]


def a_place(google_photos):
    """A place with `google_photos` photos from Google, each with its own bytes."""
    shown = [
        Photo(
            f"data:image/jpeg;base64,{base64.b64encode(f'g{n}'.encode()).decode()}",
            "Jan",
        )
        for n in range(google_photos)
    ]
    return Item("Rijksmuseum", english_name="Rijksmuseum", is_place=True, photos=shown)


def test_a_place_with_1_google_photo_gets_2_web_photos_after_it(web):
    # AC-024, FR-029: the Google photo first, then the web
    urls = [f"https://a.com/{n}.jpg" for n in range(1, 4)]
    web["images"]["Rijksmuseum Amsterdam"] = urls
    for n, url in enumerate(urls):
        web["served"][url] = (200, "image/jpeg", f"jpeg{n}".encode())
    item = a_place(1)
    google = item.photos[0]

    photos.add_web_photos([item], AMSTERDAM)

    assert item.photos[0] == google
    assert [p.credit_url for p in item.photos[1:]] == urls[:2]


def test_a_web_image_the_item_already_shows_is_skipped(web):
    # BR-014: the web copy of the Google photo counts once
    urls = ["https://a.com/copy.jpg", "https://a.com/2.jpg", "https://a.com/3.jpg"]
    web["images"]["Rijksmuseum Amsterdam"] = urls
    web["served"][urls[0]] = (200, "image/png", b"g0")  # the Google photo's bytes
    web["served"][urls[1]] = (200, "image/jpeg", b"two")
    web["served"][urls[2]] = (200, "image/jpeg", b"three")
    item = a_place(1)

    photos.add_web_photos([item], AMSTERDAM)

    assert [p.credit_url for p in item.photos[1:]] == urls[1:]


def test_the_local_name_is_searched_when_the_english_name_falls_short(web):
    # ADR-0019: a dish with 1 English result tries its Dutch name next
    web["images"]["Pea soup Amsterdam"] = ["https://a.com/1.jpg"]
    web["images"]["Erwtensoep Amsterdam"] = [
        "https://b.com/1.jpg",
        "https://b.com/2.jpg",
    ]
    web["served"]["https://a.com/1.jpg"] = JPEG
    web["served"]["https://b.com/1.jpg"] = (200, "image/jpeg", b"b1")
    web["served"]["https://b.com/2.jpg"] = (200, "image/jpeg", b"b2")
    item = Item("Pea soup", english_name="Pea soup", local_name="Erwtensoep")

    photos.add_web_photos([item], AMSTERDAM)

    assert web["queries"] == ["Pea soup Amsterdam", "Erwtensoep Amsterdam"]
    assert [p.credit_url for p in item.photos] == [
        "https://a.com/1.jpg",
        "https://b.com/1.jpg",
        "https://b.com/2.jpg",
    ]


def test_the_local_name_is_not_searched_when_it_is_the_same(web):
    item = Item("Bitterballen", english_name="Bitterballen", local_name="bitterballen")

    photos.add_web_photos([item], AMSTERDAM)

    assert web["queries"] == ["Bitterballen Amsterdam"]


def test_a_place_is_not_searched_by_its_local_name(web):
    # ADR-0019: a place's second source is the web in English only
    item = a_place(0)
    item.local_name = "Rijksmuseum Amsterdam"

    photos.add_web_photos([item], AMSTERDAM)

    assert web["queries"] == ["Rijksmuseum Amsterdam"]


def test_the_search_asks_tavily_for_images(web):
    photos.add_web_photos([dish("Bitterballen")], AMSTERDAM)

    assert web["queries"] == ["Bitterballen Amsterdam"]
    assert web["options"][0]["include_images"] is True


def test_the_search_leaves_out_the_social_sites(web):
    # FR-029, ADR-0019: they refuse the download, so their links are wasted
    photos.add_web_photos([dish("Bitterballen")], AMSTERDAM)

    assert web["options"][0]["exclude_domains"] == [
        "instagram.com",
        "tiktok.com",
        "facebook.com",
    ]


def test_an_answer_saved_with_the_social_sites_is_not_used(web, disk_cache):
    # ADR-0006: the excluded sites are part of the key
    cache.cached("images", ["q", 1], lambda: ["https://instagram.com/old.jpg"])
    web["images"]["q"] = ["https://img.com/a.jpg"]

    assert photos.image_urls("q") == ["https://img.com/a.jpg"]


def test_an_image_that_fails_to_download_moves_on_to_the_next(web):
    # "the first image result that downloads as an image"
    web["images"]["Bitterballen Amsterdam"] = [
        "https://a.com/missing.jpg",  # 404
        "https://b.com/page.html",  # not an image
        "https://c.com/bitterballen.png",
    ]
    web["served"]["https://b.com/page.html"] = (200, "text/html", b"<html>")
    web["served"]["https://c.com/bitterballen.png"] = (200, "image/png", b"png")
    item = dish("Bitterballen")

    photos.add_web_photos([item], AMSTERDAM)

    [photo] = item.photos
    assert photo.credit_url == "https://c.com/bitterballen.png"
    assert photo.data_uri.startswith("data:image/png;base64,")


def test_an_image_too_large_to_embed_is_skipped(web, monkeypatch):
    monkeypatch.setattr(photos, "MAX_IMAGE_BYTES", 3)
    web["images"]["Bitterballen Amsterdam"] = ["https://a.com/huge.jpg"]
    web["served"]["https://a.com/huge.jpg"] = JPEG  # 4 bytes
    item = dish("Bitterballen")

    photos.add_web_photos([item], AMSTERDAM)

    assert item.photos == []


def test_a_failed_image_download_leaves_the_item_without_a_photo(web):
    # FR-022: the item still shows, without a photo
    web["images"]["Bitterballen Amsterdam"] = ["https://a.com/missing.jpg"]
    item = dish("Bitterballen")

    photos.add_web_photos([item], AMSTERDAM)

    assert item.photos == []


def test_no_image_results_leave_the_item_without_a_photo(web):
    item = dish("Bitterballen")

    photos.add_web_photos([item], AMSTERDAM)

    assert item.photos == []


def test_only_web_links_are_downloaded(web):
    web["images"]["Bitterballen Amsterdam"] = ["file:///etc/passwd", "ftp://a.com/x"]
    item = dish("Bitterballen")

    photos.add_web_photos([item], AMSTERDAM)

    assert item.photos == []
    assert web["fetched"] == []


def test_items_with_3_photos_are_not_searched(web):
    place = a_place(3)
    google = list(place.photos)
    shown = Item("Vondelpark", english_name="Vondelpark", local_name="Vondelpark NL")
    shown.photos = list(google)

    photos.add_web_photos([place, shown], AMSTERDAM)

    assert web["queries"] == []
    assert place.photos == google and shown.photos == google


def test_a_failed_search_leaves_the_item_without_a_photo(web, capsys):
    web["images"]["Bitterballen Amsterdam"] = "error"
    item = dish("Bitterballen")

    photos.add_web_photos([item], AMSTERDAM)

    assert item.photos == []
    assert "photo search failed for Bitterballen" in capsys.readouterr().out


def test_an_image_search_is_cached(web, disk_cache):
    web["images"]["Stroopwafel Amsterdam"] = ["https://img.com/a.jpg"]

    assert photos.image_urls("Stroopwafel Amsterdam") == ["https://img.com/a.jpg"]
    assert photos.image_urls("Stroopwafel Amsterdam") == ["https://img.com/a.jpg"]
    assert web["queries"] == ["Stroopwafel Amsterdam"]


def test_an_image_search_error_is_not_cached(web, disk_cache):
    web["images"]["q"] = "error"
    with pytest.raises(RuntimeError):
        photos.image_urls("q")

    web["images"]["q"] = ["https://img.com/a.jpg"]

    assert photos.image_urls("q") == ["https://img.com/a.jpg"]


def test_the_image_search_uses_the_search_name(web):
    # BR-016
    venezuela = City(
        name="Valencia",
        region="",
        search_name="Valencia, Venezuela",
        country="Venezuela",
        language="Spanish",
    )

    photos.add_web_photos([dish("Hallaca")], venezuela)

    assert web["queries"] == ["Hallaca Valencia, Venezuela"]


def test_a_foods_search_adds_the_word_before_the_city(web):
    # AC-066, FR-029: "Paris-Brest Paris" finds only the bicycle race
    paris = City(
        name="Paris",
        region="",
        search_name="Paris",
        country="France",
        language="French",
    )

    photos.add_web_photos([dish("Paris-Brest")], paris, "food")

    assert web["queries"] == ["Paris-Brest food Paris"]


def test_a_foods_local_name_is_searched_with_the_word_too(web):
    # AC-066
    item = dish("Apple pie")
    item.local_name = "Appeltaart"

    photos.add_web_photos([item], AMSTERDAM, "food")

    assert web["queries"] == ["Apple pie food Amsterdam", "Appeltaart food Amsterdam"]


PARIS = City(
    name="Paris",
    region="",
    search_name="Paris",
    country="France",
    language="French",
)


def test_a_food_with_1_photo_is_searched_without_the_city(web):
    # AC-070, FR-029, BR-016: the one search that doesn't name the city
    urls = [f"https://a.com/{n}.jpg" for n in range(1, 4)]
    web["images"]["Croissant food"] = urls
    for n, url in enumerate(urls):
        web["served"][url] = (200, "image/jpeg", f"jpeg{n}".encode())
    item = dish("Croissant")
    item.photos = [Photo("data:image/jpeg;base64,eA==", "Jan")]

    photos.add_photos_without_city([item], "food")

    assert web["queries"] == ["Croissant food"]
    assert [p.credit_url for p in item.photos[1:]] == urls[:2]


def test_a_food_with_3_photos_is_not_searched_without_the_city(web):
    # AC-070
    item = dish("Croissant")
    item.photos = a_place(3).photos

    photos.add_photos_without_city([item], "food")

    assert web["queries"] == []


def test_a_failed_search_without_the_city_keeps_the_photos(web, capsys):
    web["images"]["Croissant food"] = "error"
    item = dish("Croissant")
    item.photos = a_place(1).photos

    photos.add_photos_without_city([item], "food")

    assert len(item.photos) == 1
    assert "photo search failed for Croissant" in capsys.readouterr().out
