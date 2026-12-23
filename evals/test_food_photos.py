"""Photos of two Paris foods, searched with the real Tavily and Google (S02 of
plan 0018). No Claude call."""

from city_explorer.city import City
from city_explorer.guide import MAX_PHOTOS, Item
from city_explorer.research import fill_photos

PARIS = City(
    name="Paris",
    region="",
    search_name="Paris",
    country="France",
    language="French",
)


def test_croissant_and_hot_chocolate_get_3_photos(eval_run):
    # AC-070, FR-029: the searches with the city leave both short
    items = [
        Item(english, "", english_name=english, local_name=local)
        for english, local in [
            ("Croissant", "Croissant"),
            ("Hot chocolate", "Chocolat chaud"),
        ]
    ]

    fill_photos(items, PARIS, "food")

    for item in items:
        print(item.title, [photo.credit_url for photo in item.photos])
        assert len(item.photos) == MAX_PHOTOS, item.title
        assert len({photo.data_uri for photo in item.photos}) == MAX_PHOTOS
