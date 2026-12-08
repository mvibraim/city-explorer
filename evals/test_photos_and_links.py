"""Photos and links in the Amsterdam guide, built with the real services (S09)."""

from city_explorer.food import RESTAURANTS_PER_DISH
from city_explorer.sections import SECTIONS

LIMITS = {s.key: s.limit for s in SECTIONS}


def test_amsterdam_limits_and_item_content(amsterdam):
    # AC-002: no section over its limit, and every item except tips has a
    # title, a description and a photo, or is listed as missing a photo.
    guide, _ = amsterdam
    listed = set(guide.items_without_photo())  # what the terminal lists
    problems = []
    for part in guide.sections:
        heading, key = part.section.heading, part.section.key
        if len(part.items) > LIMITS[key]:
            problems.append(f"{heading}: {len(part.items)} items")
        for item in part.items:
            if len(item.restaurants) > RESTAURANTS_PER_DISH:
                problems.append(f"{item.title}: {len(item.restaurants)} restaurants")
            if key == "tips":
                continue
            if not item.title or not item.description:
                problems.append(f"{heading} · {item.title!r}: no title or description")
            if item.photo is None and f"{heading} · {item.title}" not in listed:
                problems.append(f"{heading} · {item.title}: no photo, not listed")

    assert problems == []
