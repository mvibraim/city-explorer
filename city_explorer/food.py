"""Research the food section: the dishes the city is known for, then each dish's
top restaurants (FR-011, FR-012, FR-020).

Dishes are researched like any other section. Each dish then gets its own
ranked research, "best <dish> in <city>" in English and the local language,
with the same merging and exclusions, and keeps its top 3 restaurants. A
restaurant may appear under several dishes.
"""

from city_explorer.city import City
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
    )


def research_food(section: Section, city: City) -> list[Item]:
    """The top dishes for `city`, each with its top restaurants, most relevant
    first."""
    dishes = research_section(section, city)
    for dish in dishes:
        found = research_section(restaurants_section(dish.english_name), city)
        # Restaurants show their names only (FR-012), with their links.
        dish.restaurants = [
            Item(r.title, maps_url=r.maps_url, instagram_url=r.instagram_url)
            for r in found
        ]
    return dishes
