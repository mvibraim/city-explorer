"""Researching food and its restaurants with the real Claude models and Tavily
(S06)."""

from matching import includes, missing, section_titles

# AC-003 (after A-026), each dish with the other names sources use for it.
MUST_INCLUDE = {
    "Bitterballen": ("Bitterbal",),
    "Apple pie": ("Dutch apple pie", "Appeltaart"),
    "Stroopwafel": ("Stroopwafels",),
    "Pancakes": ("Dutch pancakes", "Pannenkoeken", "Pannenkoek"),
}

# AC-004: the first restaurant under each dish.
FIRST_RESTAURANT = {
    "Apple pie": ("Winkel 43", ("Winkel",)),
    "Stroopwafel": ("Rudi's", ("Rudis", "Rudi's Original Stroopwafels")),
}


def food_items(guide):
    part = next(p for p in guide.sections if p.section.key == "food")
    return part.items


def test_amsterdam_food_includes_the_must_haves(amsterdam):
    # AC-003, FR-011, AC-002 (food limits)
    guide, _ = amsterdam
    titles = section_titles(guide, "food")

    assert missing(titles, MUST_INCLUDE) == [], titles
    assert len(titles) <= 10
    assert all(len(dish.restaurants) <= 3 for dish in food_items(guide))


def test_amsterdam_first_restaurants(amsterdam):
    # AC-004, FR-020
    guide, _ = amsterdam
    for dish_name, (restaurant, aliases) in FIRST_RESTAURANT.items():
        dish = next(
            d
            for d in food_items(guide)
            if includes([d.title], dish_name, MUST_INCLUDE[dish_name])
        )
        restaurants = [r.title for r in dish.restaurants]
        assert restaurants, dish.title
        assert includes(restaurants[:1], restaurant, aliases), (dish.title, restaurants)
