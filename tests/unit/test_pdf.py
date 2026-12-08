from datetime import date

from city_explorer.guide import Item, empty_guide
from city_explorer.pdf import pdf_path, render_html, slugify
from city_explorer.sections import SECTIONS

HEADINGS = [
    "Touristic attractions",
    "Food",
    "Museums",
    "Sunset spots",
    "Bars, parties, concerts and festivals",
    "Neighborhoods",
    "Soccer stadiums",
    "Practical tips",
]


def make_guide():
    return empty_guide("Amsterdam", date(2026, 12, 7))


def test_sections_follow_the_spec_order():
    assert [section.heading for section in SECTIONS] == HEADINGS


def test_html_shows_title_and_creation_date():
    html = render_html(make_guide())

    assert "<h1>Amsterdam</h1>" in html
    assert "7 December 2026" in html


def test_html_shows_every_heading_in_order():
    html = render_html(make_guide())

    positions = [html.index(f"<h2>{heading}</h2>") for heading in HEADINGS]
    assert positions == sorted(positions)


def test_every_empty_section_shows_the_note():
    html = render_html(make_guide())

    assert html.count("Nothing found for this section.") == len(HEADINGS)


def test_city_name_is_escaped():
    guide = empty_guide("<b>Paris</b>", date(2026, 12, 7))

    assert "&lt;b&gt;Paris&lt;/b&gt;" in render_html(guide)


def test_slugify():
    assert slugify("Amsterdam") == "amsterdam"
    assert slugify("São Paulo") == "sao-paulo"
    assert slugify("東京") == "guide"


def test_pdf_path_uses_slug_and_date(tmp_path):
    assert pdf_path(make_guide(), tmp_path) == tmp_path / "amsterdam-2026-12-07.pdf"


def test_each_dish_lists_its_restaurants_in_order():
    # FR-012, FR-020: restaurants show their names only
    guide = make_guide()
    food = next(p for p in guide.sections if p.section.key == "food")
    food.items = [
        Item(
            "Apple pie",
            "A Dutch apple pie.",
            restaurants=[Item("Winkel 43"), Item("Café Papeneiland")],
        )
    ]

    html = render_html(guide)

    assert "A Dutch apple pie." in html
    assert html.index("Winkel 43") < html.index("Café Papeneiland")
