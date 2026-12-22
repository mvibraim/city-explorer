import threading

import pytest

from city_explorer import food, research
from city_explorer.city import City
from city_explorer.extract import ExtractedItem
from city_explorer.search import Page
from city_explorer.sections import SECTIONS

AMSTERDAM = City(
    name="Amsterdam",
    region="",
    search_name="Amsterdam",
    country="Netherlands",
    language="Dutch",
)
FOOD = next(s for s in SECTIONS if s.key == "food")

DISHES = [f"Dish {n}" for n in range(1, 18)]  # 17 dishes, more than the limit

# What each stubbed page lists, most relevant first. Restaurant pages are named
# after the dish they were found for.
PAGES = {
    "dishes": ["Apple pie", "Stroopwafel", *DISHES],
    "sweets": ["Apple pie", "Stroopwafel", "Poffertjes"],
    "Apple pie": ["Winkel 43", "Café Papeneiland", "Moeders", "Rudi's"],
    "Stroopwafel": ["Rudi's", "Van Wonderen", "Winkel 43", "Lanskroon"],
}


def ranked(names):
    return [
        ExtractedItem(
            english_name=n, local_name=n, position=p, description=f"About {n}"
        )
        for p, n in enumerate(names, start=1)
    ]


@pytest.fixture
def services(monkeypatch):
    """Stub Tavily and Claude; ranking runs for real. Records the searches."""
    searched = []

    def fake_search(query, max_results):
        searched.append(query)
        if query.startswith("traditional food"):
            return [Page("https://food.com/list", "dishes")]
        if query.startswith("best desserts and sweets"):
            return [Page("https://sweets.com/list", "sweets")]
        dish = query.removeprefix("best ").removesuffix(" in Amsterdam")
        if dish in PAGES:
            return [Page(f"https://{dish}.com/list", dish)]
        return []

    monkeypatch.setattr(research, "translate_query", lambda query, language: "nl")
    monkeypatch.setattr(research, "search_pages", fake_search)
    monkeypatch.setattr(
        research,
        "read_pages",
        lambda pages, section, city: [ranked(PAGES[p.text]) for p in pages],
    )
    monkeypatch.setattr(research, "group_names", lambda sources, section, city: {})
    monkeypatch.setattr(research, "merge_repeats", lambda *args: {})
    return searched


def test_food_searches_for_traditional_dishes_and_sweets():
    # ADR-0005
    assert FOOD.queries == (
        "traditional food to try in {city}",
        "best desserts and sweets to try in {city}",  # A-057
    )
    assert FOOD.limit == 16  # FR-011, A-058
    assert "not restaurants" in FOOD.guidance


def test_at_most_16_dishes_each_with_at_most_3_restaurants(services):
    # FR-011, AC-002
    dishes = food.research_food(FOOD, AMSTERDAM)

    assert len(dishes) == 16
    assert all(len(dish.restaurants) <= 3 for dish in dishes)
    assert dishes[0].title == "Apple pie"
    assert dishes[0].description == "About Apple pie"


def test_each_dish_searches_for_its_best_restaurants(services):
    # FR-024, FR-025: in English and in the local language
    food.research_food(FOOD, AMSTERDAM)

    # the dishes come first; their restaurant searches run together (S15)
    assert services[:4] == [
        "traditional food to try in Amsterdam",
        "nl",
        "best desserts and sweets to try in Amsterdam",
        "nl",
    ]
    assert "best Apple pie in Amsterdam" in services
    assert services.count("nl") == 18  # both food searches, then each of 16 dishes


def test_a_sweet_only_the_sweets_search_finds_is_ranked_with_the_dishes(services):
    # AC-064: one ranking of both searches
    titles = [d.title for d in food.research_food(FOOD, AMSTERDAM)]

    assert "Poffertjes" in titles
    assert titles[:2] == ["Apple pie", "Stroopwafel"]  # both searches list them


def test_restaurants_are_most_relevant_first(services):
    # FR-020, AC-004
    apple_pie, stroopwafel = food.research_food(FOOD, AMSTERDAM)[:2]

    assert [r.title for r in apple_pie.restaurants] == [
        "Winkel 43",
        "Café Papeneiland",
        "Moeders",
    ]
    assert [r.title for r in stroopwafel.restaurants] == [
        "Rudi's",
        "Van Wonderen",
        "Winkel 43",
    ]


def test_a_restaurant_may_appear_under_two_dishes(services):
    # FR-011, AC-002
    apple_pie, stroopwafel = food.research_food(FOOD, AMSTERDAM)[:2]

    assert "Winkel 43" in [r.title for r in apple_pie.restaurants]
    assert "Winkel 43" in [r.title for r in stroopwafel.restaurants]


def test_restaurants_have_no_description(services):
    # FR-012
    apple_pie = food.research_food(FOOD, AMSTERDAM)[0]

    assert all(r.description == "" for r in apple_pie.restaurants)


def test_restaurants_get_maps_links_but_no_photos(monkeypatch):
    # FR-009, FR-012: restaurants show their names, linked to Google Maps.
    assert food.restaurants_section("Apple pie").shows_photos is False

    def fake_research_section(section, city, shown=None):
        if section.key == "food":
            return [food.Item("Apple pie", "", english_name="Apple pie")]
        return [
            food.Item(
                "Winkel 43",
                "",
                maps_url="https://maps.google.com/?cid=43",
                instagram_url="https://www.instagram.com/winkel43/",
            )
        ]

    monkeypatch.setattr(food, "research_section", fake_research_section)

    [apple_pie] = food.research_food(FOOD, AMSTERDAM)

    # FR-009, FR-012: and their Instagram links (S09)
    assert apple_pie.restaurants == [
        food.Item(
            "Winkel 43",
            maps_url="https://maps.google.com/?cid=43",
            instagram_url="https://www.instagram.com/winkel43/",
        )
    ]


def test_the_dish_search_uses_the_english_name(monkeypatch):
    # A dish shown as "Apple pie (Appeltaart)" is searched as "Apple pie".
    asked = []

    def fake_research_section(section, city, shown=None):
        asked.append(section.queries)
        if section.key == "food":
            return [food.Item("Apple pie (Appeltaart)", "", english_name="Apple pie")]
        return []

    monkeypatch.setattr(food, "research_section", fake_research_section)

    food.research_food(FOOD, AMSTERDAM)

    assert asked[1] == ("best Apple pie in {city}",)


def test_the_dishes_restaurants_are_researched_together(monkeypatch):
    # S15: two dishes whose searches each wait for the other only finish when
    # they run at the same time; one after the other, the wait times out.
    both_started = threading.Barrier(2, timeout=5)

    def fake_research_section(section, city, shown=None):
        if section.key == "food":
            return [
                food.Item("Apple pie", "", english_name="Apple pie"),
                food.Item("Stroopwafel", "", english_name="Stroopwafel"),
            ]
        both_started.wait()
        dish = section.heading.removeprefix("Food · ")
        return [food.Item(f"{dish} shop", "")]

    monkeypatch.setattr(food, "research_section", fake_research_section)

    apple_pie, stroopwafel = food.research_food(FOOD, AMSTERDAM)

    # each dish keeps its own restaurants
    assert [r.title for r in apple_pie.restaurants] == ["Apple pie shop"]
    assert [r.title for r in stroopwafel.restaurants] == ["Stroopwafel shop"]


def test_a_dishs_restaurant_searches_read_10_pages(services, monkeypatch):
    # ADR-0007 amendment: the dishes' search and each restaurant search read 10
    pages_asked = {}
    stubbed_search = research.search_pages

    def recording_search(query, max_results):
        pages_asked[query] = max_results
        return stubbed_search(query, max_results)

    monkeypatch.setattr(research, "search_pages", recording_search)

    food.research_food(FOOD, AMSTERDAM)

    assert pages_asked["traditional food to try in Amsterdam"] == 10
    assert pages_asked["best desserts and sweets to try in Amsterdam"] == 10
    assert pages_asked["best Apple pie in Amsterdam"] == 10
    assert food.restaurants_section("Apple pie").pages == 10
