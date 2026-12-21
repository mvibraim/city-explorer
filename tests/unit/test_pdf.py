import re
from datetime import date

from city_explorer.guide import Item, Photo, empty_guide
from city_explorer.pdf import pdf_path, render_html, slugify
from city_explorer.sections import SECTIONS

HEADINGS = [
    "Touristic attractions",
    "Food",
    "Museums",
    "Gifts to buy",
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
    # FR-005: the title is the city's label
    guide = empty_guide("Amsterdam", date(2026, 12, 7), "Amsterdam, Netherlands")

    html = render_html(guide)

    assert "<title>Amsterdam, Netherlands</title>" in html
    assert "<h1>Amsterdam, Netherlands</h1>" in html
    assert "7 December 2026" in html


def test_html_shows_every_heading_in_order():
    html = render_html(make_guide())

    positions = [html.index(f"<h2>{heading} (0)</h2>") for heading in HEADINGS]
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


def test_pdf_path_keeps_the_city_name(tmp_path):
    # FR-005: the label is the title only, not the file name
    guide = empty_guide("Amsterdam", date(2026, 12, 7), "Amsterdam, Netherlands")

    assert pdf_path(guide, tmp_path) == tmp_path / "amsterdam-2026-12-07.pdf"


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


def test_an_item_without_a_description_has_no_empty_paragraph():
    # BR-019: an item whose pages had no clean description still shows
    guide = make_guide()
    museums = next(p for p in guide.sections if p.section.key == "museums")
    museums.items = [Item("Rijksmuseum")]

    html = render_html(guide)

    assert "Rijksmuseum</h3>" in html
    assert "<p></p>" not in html


def test_overview_shows_under_the_title_and_date():
    # FR-005
    guide = make_guide()
    guide.overview = "Amsterdam grew from a dam on the Amstel."

    html = render_html(guide)

    overview = html.index("Amsterdam grew from a dam on the Amstel.")
    assert html.index("7 December 2026") < overview < html.index("<h2>")


def test_no_overview_shows_no_empty_paragraph():
    assert 'class="overview"' not in render_html(make_guide())


PHOTO = Photo(
    "data:image/jpeg;base64,anBlZw==", "Jan de Vries", "https://maps.google.com/jan"
)


def test_the_opening_shows_the_city_photos_with_their_credits():
    # FR-005, AC-001
    guide = make_guide()
    guide.overview = "Amsterdam grew from a dam on the Amstel."
    guide.photos = [PHOTO, PHOTO, PHOTO]

    html = render_html(guide)

    city_photos = html.index('class="photos"')
    assert html.index("Amstel.") < city_photos < html.index("<h2>")
    assert html.count('src="data:image/jpeg;base64,anBlZw=="') == 3
    assert html.count('<a href="https://maps.google.com/jan">Jan de Vries</a>') == 3


def test_no_city_photos_shows_no_empty_block():
    assert 'class="photos"' not in render_html(make_guide())


def test_a_place_shows_its_photo_credit_and_maps_link():
    # FR-008, FR-009
    guide = make_guide()
    museums = next(p for p in guide.sections if p.section.key == "museums")
    museums.items = [
        Item(
            "Rijksmuseum",
            "Dutch art.",
            maps_url="https://maps.google.com/?cid=1&x=2",
            photos=[PHOTO],
        )
    ]

    html = render_html(guide)

    item = html[html.index('<div class="item">') :]
    assert 'src="data:image/jpeg;base64,anBlZw=="' in item
    assert "Jan de Vries" in item and "Map</span>" in item
    assert 'class="chip" href="https://maps.google.com/?cid=1&amp;x=2"' in item


def test_an_item_shows_its_3_photos_in_one_row_like_the_city():
    # FR-005, FR-008, A-034: small photos side by side, no big item photo
    guide = make_guide()
    guide.photos = [PHOTO, PHOTO, PHOTO]
    museums = next(p for p in guide.sections if p.section.key == "museums")
    museums.items = [Item("Rijksmuseum", "Dutch art.", photos=[PHOTO, PHOTO, PHOTO])]

    html = render_html(guide)

    item = html[html.index('<div class="item">') :]
    row = item[item.index('<div class="photos">') : item.index("Dutch art.")]
    assert row.count("<img") == 3 and row.count('class="credits"') == 1
    assert "<figure" not in html
    opening = html[: html.index("<h2>")]
    assert opening.count('<div class="photos">') == 1 and opening.count("<img") == 3
    assert "85mm" not in html


def test_a_photo_without_a_credit_link_shows_the_name():
    guide = make_guide()
    museums = next(p for p in guide.sections if p.section.key == "museums")
    museums.items = [
        Item("Rijksmuseum", "", photos=[Photo("data:image/png;base64,", "Jan")])
    ]

    assert "Photos: Jan (Google Maps)" in render_html(guide)


def test_an_item_without_a_photo_or_link_still_shows():
    # FR-022, AC-013, AC-014
    guide = make_guide()
    museums = next(p for p in guide.sections if p.section.key == "museums")
    museums.items = [Item("Tiny Museum", "Small and odd.")]

    html = render_html(guide)

    item = html[html.index('<div class="item">') :]
    # no photo, Maps or profile link; only the Explore search (FR-033)
    assert "<img" not in item and "Map</span>" not in item
    assert item.count("<a ") == 1 and "Explore on Instagram</span>" in item


WINKEL = "https://maps.google.com/?cid=43"
WINKEL_IG = "https://www.instagram.com/winkel43/"


def restaurant_items(*restaurants):
    guide = make_guide()
    food = next(p for p in guide.sections if p.section.key == "food")
    food.items = [
        Item("Apple pie", "", english_name="Apple pie", restaurants=list(restaurants))
    ]
    return render_html(guide)


def test_restaurant_links_follow_the_name_instagram_first():
    # FR-012, AC-025
    html = restaurant_items(
        Item("Winkel 43", maps_url=WINKEL, instagram_url=WINKEL_IG),
    )

    item = html[html.index("<li>Winkel 43") :].split("</li>")[0]
    assert " - " not in item and " · " not in item
    assert item.index(f'href="{WINKEL_IG}"') < item.index(f'href="{WINKEL}"')
    assert item.count('class="chip"') == 2
    assert "@winkel43</span>" in item and "Map</span>" in item


def test_a_restaurant_with_one_link_leaves_the_other_out():
    # AC-025
    html = restaurant_items(
        Item("Moeders", instagram_url="https://www.instagram.com/moeders/"),
        Item("Rudi's", maps_url="https://maps.google.com/?cid=7"),
    )

    moeders = html[html.index("<li>Moeders") :].split("</li>")[0]
    assert moeders.count('class="chip"') == 1 and "@moeders</span>" in moeders
    assert "Map</span>" not in moeders
    rudis = html[html.index("<li>Rudi") :].split("</li>")[0]
    assert rudis.count('class="chip"') == 1 and "Map</span>" in rudis
    assert "@" not in rudis


def test_a_restaurant_without_links_shows_only_its_name():
    # AC-025: no dash when neither link was found
    html = restaurant_items(Item("Café Papeneiland"))

    assert "<li>Café Papeneiland</li>" in html


def test_no_link_wraps_a_restaurants_name():
    html = restaurant_items(Item("Winkel 43", maps_url=WINKEL, instagram_url=WINKEL_IG))

    assert ">Winkel 43</a>" not in html


def test_places_link_to_instagram_after_maps():
    # FR-009
    guide = make_guide()
    museums = next(p for p in guide.sections if p.section.key == "museums")
    museums.items = [
        Item(
            "Rijksmuseum",
            "",
            maps_url="https://maps.google.com/?cid=1",
            instagram_url="https://www.instagram.com/rijksmuseum/",
        )
    ]
    html = render_html(guide)

    maps = html.index('href="https://maps.google.com/?cid=1"')
    profile = html.index('href="https://www.instagram.com/rijksmuseum/"')
    assert maps < profile


def test_an_instagram_link_alone_shows_without_maps():
    guide = make_guide()
    bars = next(p for p in guide.sections if p.section.key == "bars")
    bars.items = [Item("Tiny Bar", "", instagram_url="https://www.instagram.com/t/")]

    html = render_html(guide)

    assert (
        '<p class="links"><a class="chip" href="https://www.instagram.com/t/">' in html
    )
    assert "@t</span>" in html
    assert "Map</span>" not in html


def test_a_web_photo_credits_its_website():
    # A dish's photo comes from the web, not from Google Maps.
    guide = make_guide()
    food = next(p for p in guide.sections if p.section.key == "food")
    web_photo = Photo(
        "data:image/jpeg;base64,", "example.com", "https://example.com/a.jpg", ""
    )
    food.items = [Item("Bitterballen", "", photos=[web_photo])]

    html = render_html(guide)

    assert 'Photos: <a href="https://example.com/a.jpg">example.com</a></p>' in html
    assert "Map</span>" not in html


def test_tips_show_their_advice_without_a_title():
    # FR-019, AC-002
    guide = make_guide()
    tips = next(p for p in guide.sections if p.section.key == "tips")
    tips.items = [
        Item("Bike lanes", "Keep out of the red bike lanes."),
        Item("Trams", "Trams have right of way."),
    ]

    html = render_html(guide)

    assert "<li>Keep out of the red bike lanes.</li>" in html
    assert "<li>Trams have right of way.</li>" in html
    assert "Bike lanes" not in html and "<h3>Trams" not in html


def test_tips_are_a_numbered_list():
    # FR-019, FR-020: tips are ranked, so they read 1 to 10
    guide = make_guide()
    tips = next(p for p in guide.sections if p.section.key == "tips")
    tips.items = [Item("Bike lanes", "Keep out of the red bike lanes.")]

    html = render_html(guide)

    assert '<ol class="tips">' in html
    assert '<ul class="tips">' not in html


def test_a_heading_shows_its_item_count():
    # FR-027, AC-023
    guide = make_guide()
    museums = next(p for p in guide.sections if p.section.key == "museums")
    museums.items = [Item(f"Museum {n}", "") for n in range(1, 11)]

    html = render_html(guide)

    assert "<h2>Museums (10)</h2>" in html
    assert "<h2>Soccer stadiums (0)</h2>" in html


def test_item_titles_start_with_their_rank():
    # FR-020, AC-023
    guide = make_guide()
    museums = next(p for p in guide.sections if p.section.key == "museums")
    museums.items = [Item("Rijksmuseum"), Item("Van Gogh Museum"), Item("NEMO")]

    html = render_html(guide)

    positions = [
        html.index('<h3><span class="rank">1.</span> Rijksmuseum</h3>'),
        html.index('<h3><span class="rank">2.</span> Van Gogh Museum</h3>'),
        html.index('<h3><span class="rank">3.</span> NEMO</h3>'),
    ]
    assert positions == sorted(positions)


def test_the_index_follows_the_city_photos_and_links_each_section():
    # FR-028, AC-001, AC-023
    guide = make_guide()
    guide.photos = [PHOTO]
    food = next(p for p in guide.sections if p.section.key == "food")
    food.items = [Item("Bitterballen"), Item("Apple pie")]

    html = render_html(guide)

    index = html.index('class="index"')
    first_section = html.index("<section")
    assert html.index('class="photos"') < index < first_section
    links = re.findall(r'<a href="#(\w+)">([^<]+)</a>', html[index:first_section])
    assert [text for _, text in links] == [
        f"{heading} ({2 if heading == 'Food' else 0})" for heading in HEADINGS
    ]
    for key, _ in links:
        assert f'<section id="{key}">' in html
    opening = html[: html.index("<section")]
    assert "Index" not in opening
    assert " · ".join(f'<a href="#{key}">{text}</a>' for key, text in links) in html


def test_a_sections_items_sit_in_one_cards_div_in_rank_order():
    # FR-020: the grid reads left to right, so the HTML order is the rank
    guide = make_guide()
    museums = next(p for p in guide.sections if p.section.key == "museums")
    museums.items = [Item("Rijksmuseum"), Item("NEMO")]

    html = render_html(guide)

    section = html[html.index('id="museums"') : html.index('id="stadiums"')]
    assert section.count('<div class="cards">') == 1
    assert section.index("Rijksmuseum") < section.index("NEMO")


def test_an_empty_section_has_a_note_and_no_cards_div():
    # FR-021
    guide = make_guide()

    html = render_html(guide)

    assert "Nothing found for this section." in html
    assert 'class="cards"' not in html


EXPLORE = "https://www.instagram.com/explore/search/keyword/?q="


def section_html(key, *items, search_name=""):
    guide = empty_guide("Amsterdam", date(2026, 12, 7), search_name=search_name)
    next(p for p in guide.sections if p.section.key == key).items = list(items)
    return render_html(guide)


def test_a_card_shows_each_link_as_its_own_chip():
    # FR-009, FR-033, AC-063: Map, then the profile, then the search, no " · "
    html = section_html(
        "museums",
        Item(
            "Rijksmuseum",
            "",
            english_name="Rijksmuseum",
            maps_url="https://maps.google.com/?cid=1",
            instagram_url="https://www.instagram.com/rijksmuseum/",
        ),
        search_name="Amsterdam",
    )

    links = html[html.index('<p class="links">') :].split("</p>")[0]
    assert links.count('<a class="chip"') == 3
    assert links.index("Map</span>") < links.index("@rijksmuseum</span>")
    assert links.index("@rijksmuseum</span>") < links.index(
        "Explore on Instagram</span>"
    )
    assert f'href="{EXPLORE}Rijksmuseum%20Amsterdam"' in links
    assert " · " not in links and "Locate on map" not in links
    assert "on Instagram</span>" in links and "@rijksmuseum on" not in links
    assert "<svg" in links


def test_a_dish_shows_only_the_search_chip():
    # FR-033, AC-063
    html = section_html(
        "food", Item("Apple pie", "", english_name="Apple pie"), search_name="Amsterdam"
    )

    links = html[html.index('<p class="links">') :].split("</p>")[0]
    assert links.count('class="chip"') == 1
    assert f'href="{EXPLORE}Apple%20pie%20Amsterdam"' in links
    assert "Explore on Instagram</span>" in links
    assert "Map</span>" not in html


def test_a_restaurant_has_no_search_link():
    # FR-012, AC-063
    html = restaurant_items(Item("Winkel 43", maps_url=WINKEL, instagram_url=WINKEL_IG))

    restaurants = html[html.index('<ol class="restaurants">') :]
    assert "Explore" not in restaurants.split("</ol>")[0]
    assert "Explore on Instagram" in html  # the dish itself has one


def test_a_gift_has_no_search_link():
    # FR-031, FR-033, AC-063
    html = section_html("gifts", Item("Delft Blue", "", english_name="Delft Blue"))

    assert "Explore" not in html


def test_the_search_names_the_city_as_searches_do():
    # BR-016, AC-063: "Portland, Maine", not just "Portland"
    html = section_html(
        "bars",
        Item("Holy Donut", "", english_name="Holy Donut"),
        search_name="Portland, Maine",
    )

    assert f'href="{EXPLORE}Holy%20Donut%20Portland%2C%20Maine"' in html
