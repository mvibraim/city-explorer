import pytest

from city_explorer import photos


class NoImages:
    """Tavily stand-in that finds no images, so no test searches the web."""

    def __init__(self, **options):
        pass

    def invoke(self, args):
        return {"images": [], "results": []}


@pytest.fixture(autouse=True)
def no_web_photos(monkeypatch):
    monkeypatch.setattr(photos, "TavilySearch", NoImages)
