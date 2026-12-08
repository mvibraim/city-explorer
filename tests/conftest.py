import pytest

from city_explorer import cache, photos


class NoImages:
    """Tavily stand-in that finds no images, so no test searches the web."""

    def __init__(self, **options):
        pass

    def invoke(self, args):
        return {"images": [], "results": []}


@pytest.fixture(autouse=True)
def no_web_photos(monkeypatch):
    monkeypatch.setattr(photos, "TavilySearch", NoImages)


@pytest.fixture(autouse=True)
def no_cache(monkeypatch):
    """Every test runs with the disk cache off (ADR-0006); `disk_cache` turns
    it back on in a fresh folder."""
    monkeypatch.setenv("NO_CACHE", "1")


@pytest.fixture
def disk_cache(monkeypatch, tmp_path):
    """The disk cache turned on, in a fresh folder."""
    monkeypatch.delenv("NO_CACHE")
    monkeypatch.setattr(cache, "CACHE_DIR", tmp_path)
    return tmp_path
