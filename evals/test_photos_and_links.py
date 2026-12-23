"""Photos and links in the Amsterdam guide, built with the real services (S09)."""

from city_explorer.food import RESTAURANTS_PER_DISH
from city_explorer.guide import MAX_PHOTOS, image_of
from city_explorer.rank import has_contact
from city_explorer.sections import SECTIONS

LIMITS = {s.key: s.limit for s in SECTIONS}


def test_amsterdam_limits_and_item_content(amsterdam):
    # AC-002: no section over its limit, and every item except tips has a
    # title and 3 photos, none repeated, or is listed with its count.
    # A description may be empty, when no page's passes BR-019, and none shown,
    # tips included, has a web address, email address or phone number.
    guide, _ = amsterdam
    listed = set(guide.items_short_of_photos())  # what the terminal lists
    problems = []
    for part in guide.sections:
        heading, key = part.section.heading, part.section.key
        if len(part.items) > LIMITS[key]:
            problems.append(f"{heading}: {len(part.items)} items")
        for item in part.items:
            if len(item.restaurants) > RESTAURANTS_PER_DISH:
                problems.append(f"{item.title}: {len(item.restaurants)} restaurants")
            if has_contact(item.description):
                problems.append(f"{heading} · {item.title}: {item.description!r}")
            if key == "tips":
                continue
            if not item.title:
                problems.append(f"{heading}: an item with no title")
            count = len(item.photos)
            line = f"{heading} · {item.title} ({count} of {MAX_PHOTOS})"
            if count < MAX_PHOTOS and line not in listed:
                problems.append(f"{line}: not listed")
            if len(item.photos) > MAX_PHOTOS:
                problems.append(f"{heading} · {item.title}: {len(item.photos)} photos")
            images = [photo.data_uri for photo in item.photos]
            if len(set(images)) < len(images):
                problems.append(f"{heading} · {item.title}: a photo repeats")

    assert problems == []


def test_amsterdam_items_have_three_different_photos(amsterdam):
    # AC-069: every item outside tips, restaurants aside, which aren't items
    guide, _ = amsterdam
    short = [
        f"{part.section.heading} · {item.title}"
        for part in guide.sections
        if part.section.key != "tips"
        for item in part.items
        if len({image_of(photo) for photo in item.photos}) != MAX_PHOTOS
    ]

    assert short == []
