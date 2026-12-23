import httpx
import langsmith
import pytest

from city_explorer import cache, photos, places


class NoImages:
    """Tavily stand-in that finds no images, so no test searches the web."""

    def __init__(self, **options):
        pass

    def invoke(self, args):
        return {"images": [], "results": []}


@pytest.fixture(autouse=True, scope="session")
def no_tracing():
    """No test sends a trace, whatever .env says (NFR-005). Unlike an environment
    variable, this holds in every thread."""
    langsmith.configure(enabled=False)


@pytest.fixture(autouse=True)
def no_web_photos(monkeypatch):
    monkeypatch.setattr(photos, "TavilySearch", NoImages)


@pytest.fixture(autouse=True)
def no_google(monkeypatch):
    """Google Places finds nothing, so no test calls Google; test_places.py
    stubs its own answers. Each test starts with no remembered answers."""
    nothing = httpx.MockTransport(lambda request: httpx.Response(200, json={}))
    monkeypatch.setattr(places, "http", httpx.Client(transport=nothing))
    monkeypatch.setenv("GOOGLE_MAPS_API_KEY", "test-key")
    places.forget_answers()


@pytest.fixture(autouse=True)
def no_place_match(monkeypatch):
    """Opus picks no Maps entry, so no test calls Claude (BR-021); test_places.py
    stubs its own picks."""
    monkeypatch.setattr(places, "match_entry", lambda names, entries, city: None)


@pytest.fixture(autouse=True)
def no_instagram_search(monkeypatch):
    """The Instagram search finds nothing, so no test calls Tavily; test_places.py
    stubs its own results."""
    monkeypatch.setattr(places, "instagram_results", lambda query: [])


@pytest.fixture(autouse=True)
def no_cache(monkeypatch):
    """Every test runs with the disk cache off (ADR-0006); `disk_cache` turns
    it back on in a fresh folder."""
    monkeypatch.setenv("NO_CACHE", "1")


@pytest.fixture(autouse=True)
def no_counts():
    """Each test starts with no lookups counted (NFR-008), and ends by checking
    that every kind it looked up belongs to a service."""
    cache.reset_counts()
    yield
    # `counts()` skips an unlisted kind without a word, so the summary would
    # leave its answers out.
    listed = {kind for kinds in cache.SERVICES.values() for kind in kinds}
    missing = {kind for kind, _ in cache.lookups} - listed
    assert not missing, f"add {missing} to cache.SERVICES in city_explorer/cache.py"


@pytest.fixture
def disk_cache(monkeypatch, tmp_path):
    """The disk cache turned on, in a fresh folder."""
    monkeypatch.delenv("NO_CACHE")
    monkeypatch.setattr(cache, "CACHE_DIR", tmp_path)
    return tmp_path
