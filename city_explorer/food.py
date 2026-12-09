"""Research the food section: the dishes the city is known for, then each dish's
top restaurants (FR-011, FR-012, FR-020).

Dishes are researched like any other section. Each dish then gets its own
ranked research, "best <dish> in <city>" in English and the local language,
with the same merging and exclusions, and keeps its top 3 restaurants. A
restaurant may appear under several dishes. The dishes' restaurant searches
run together (S15).
"""

from langsmith import trace
from langsmith.utils import ContextThreadPoolExecutor

from city_explorer.city import City
from city_explorer.config import RESEARCH_WORKERS
from city_explorer.guide import Item
from city_explorer.research import research_section
from city_explorer.sections import Section

RESTAURANTS_PER_DISH = 3  # FR-011


def restaurants_section(dish: str) -> Section:
    """A one-off section for the restaurants that serve `dish` best."""
    return Section(
        "restaurants",
        f"Food · {dish}",
        queries=(f"best {dish} in {{city}}",),
        limit=RESTAURANTS_PER_DISH,
        guidance=f"restaurants, cafés, bakeries or shops that serve the best {dish}",
        shows_photos=False,
        pages=10,  # ADR-0007 amendment: at 6, a #1 restaurant changed
    )


def research_food(section: Section, city: City) -> list[Item]:
    """The top dishes for `city`, each with its top restaurants, most relevant
    first."""
    dishes = research_section(section, city)

    def restaurants(dish: Item) -> list[Item]:
        section = restaurants_section(dish.english_name)
        with trace(section.heading, inputs={"city": city.name}):  # its own step
            return research_section(section, city)

    # The dishes' restaurant searches run together (S15); `map` keeps the
    # dishes' order, and an error in any of them fails the food section.
    with ContextThreadPoolExecutor(max_workers=RESEARCH_WORKERS) as pool:
        found_per_dish = list(pool.map(restaurants, dishes))
    for dish, found in zip(dishes, found_per_dish):
        # Restaurants show their names only (FR-012), with their links.
        dish.restaurants = [
            Item(r.title, maps_url=r.maps_url, instagram_url=r.instagram_url)
            for r in found
        ]
    return dishes
