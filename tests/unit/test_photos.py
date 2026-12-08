import httpx
import pytest

from city_explorer import photos
from city_explorer.city import City
from city_explorer.guide import Item, Photo

AMSTERDAM = City(name="Amsterdam", country="Netherlands", language="Dutch")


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


def test_an_item_that_is_not_a_place_gets_the_first_web_image(web):
    # FR-008, FR-012: a dish gets a photo
    web["images"]["Stroopwafel Amsterdam"] = [
        "https://www.example.com/stroopwafel.jpg",
        "https://other.com/second.jpg",
    ]
    web["served"]["https://www.example.com/stroopwafel.jpg"] = JPEG
    web["served"]["https://other.com/second.jpg"] = JPEG
    item = dish("Stroopwafel")

    photos.add_web_photos([item], AMSTERDAM)

    assert item.photo == Photo(
        "data:image/jpeg;base64,anBlZw==",
        "example.com",
        "https://www.example.com/stroopwafel.jpg",
        source="",
    )
    assert web["fetched"] == ["https://www.example.com/stroopwafel.jpg"]


def test_the_search_asks_tavily_for_images(web):
    photos.add_web_photos([dish("Bitterballen")], AMSTERDAM)

    assert web["queries"] == ["Bitterballen Amsterdam"]
    assert web["options"][0]["include_images"] is True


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

    assert item.photo.credit_url == "https://c.com/bitterballen.png"
    assert item.photo.data_uri.startswith("data:image/png;base64,")


def test_an_image_too_large_to_embed_is_skipped(web, monkeypatch):
    monkeypatch.setattr(photos, "MAX_IMAGE_BYTES", 3)
    web["images"]["Bitterballen Amsterdam"] = ["https://a.com/huge.jpg"]
    web["served"]["https://a.com/huge.jpg"] = JPEG  # 4 bytes
    item = dish("Bitterballen")

    photos.add_web_photos([item], AMSTERDAM)

    assert item.photo is None


def test_a_failed_image_download_leaves_the_item_without_a_photo(web):
    # FR-022: the item still shows, without a photo
    web["images"]["Bitterballen Amsterdam"] = ["https://a.com/missing.jpg"]
    item = dish("Bitterballen")

    photos.add_web_photos([item], AMSTERDAM)

    assert item.photo is None


def test_no_image_results_leave_the_item_without_a_photo(web):
    item = dish("Bitterballen")

    photos.add_web_photos([item], AMSTERDAM)

    assert item.photo is None


def test_only_web_links_are_downloaded(web):
    web["images"]["Bitterballen Amsterdam"] = ["file:///etc/passwd", "ftp://a.com/x"]
    item = dish("Bitterballen")

    photos.add_web_photos([item], AMSTERDAM)

    assert item.photo is None
    assert web["fetched"] == []


def test_places_and_items_with_a_photo_are_not_searched(web):
    # Places get their photo from Google Places (S08).
    place = Item("Rijksmuseum", english_name="Rijksmuseum", is_place=True)
    google = Photo("data:image/jpeg;base64,", "Jan")
    shown = Item("Vondelpark", english_name="Vondelpark", photo=google)

    photos.add_web_photos([place, shown], AMSTERDAM)

    assert web["queries"] == []
    assert place.photo is None and shown.photo is google


def test_a_failed_search_leaves_the_item_without_a_photo(web, capsys):
    web["images"]["Bitterballen Amsterdam"] = "error"
    item = dish("Bitterballen")

    photos.add_web_photos([item], AMSTERDAM)

    assert item.photo is None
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
