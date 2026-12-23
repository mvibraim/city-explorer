import pytest

from city_explorer import places, research
from city_explorer.city import City
from city_explorer.extract import ExtractedItem
from city_explorer.food import restaurants_section
from city_explorer.rank import Name, name_key
from city_explorer.search import Page
from city_explorer.sections import SECTIONS

AMSTERDAM = City(
    name="Amsterdam",
    region="",
    search_name="Amsterdam",
    country="Netherlands",
    language="Dutch",
)
LONDON = City(
    name="London",
    region="",
    search_name="London",
    country="United Kingdom",
    language="English",
)
MUSEUMS = next(s for s in SECTIONS if s.key == "museums")
ATTRACTIONS = next(s for s in SECTIONS if s.key == "attractions")


def ranked(*names):
    return [
        ExtractedItem(
            english_name=n, local_name=n, position=p, description=f"About {n}"
        )
        for p, n in enumerate(names, start=1)
    ]


@pytest.fixture
def services(monkeypatch):
    """Stub Tavily and Claude; record the queries asked."""
    calls = {"translated": [], "searched": []}

    def fake_translate(query, language):
        calls["translated"].append((query, language))
        return "beste musea in Amsterdam"

    results = {
        "best museums to visit in Amsterdam": [
            Page("https://en1.com/a", "en1"),
            Page("https://shared.com/en", "shared-en"),
        ],
        "beste musea in Amsterdam": [
            Page("https://shared.com/nl", "shared-nl"),
            Page("https://nl1.nl/a", "nl1"),
        ],
        "best museums to visit in London": [Page("https://uk.com/a", "uk")],
    }

    def fake_search(query, max_results):
        calls["searched"].append(query)
        return results[query]

    lists = {
        "en1": ranked("Rijksmuseum", "Van Gogh Museum"),
        "shared-en": ranked("Rijksmuseum", "Van Gogh Museum"),
        "shared-nl": ranked("Rijksmuseum", "Van Gogh Museum"),  # same site: ignored
        "nl1": ranked("Van Gogh Museum", "Rijksmuseum", "NEMO Science Museum"),
        "uk": ranked("British Museum"),
    }

    def fake_read(pages, section, city):
        return [lists[page.text] for page in pages]

    def fake_group(sources, section, city):
        calls["grouped"] = sources
        return calls.get("groups", {})

    monkeypatch.setattr(research, "translate_query", fake_translate)
    monkeypatch.setattr(research, "search_pages", fake_search)
    monkeypatch.setattr(research, "read_pages", fake_read)
    monkeypatch.setattr(research, "group_names", fake_group)
    return calls


def test_searches_in_english_and_the_local_language(services):
    research.research_section(MUSEUMS, AMSTERDAM)

    assert services["translated"] == [("best museums to visit in Amsterdam", "Dutch")]
    assert services["searched"] == [
        "best museums to visit in Amsterdam",
        "beste musea in Amsterdam",
    ]


def test_items_are_ranked_across_both_languages(services):
    items = research.research_section(MUSEUMS, AMSTERDAM)

    assert [i.title for i in items] == [
        "Rijksmuseum",
        "Van Gogh Museum",
        "NEMO Science Museum",
    ]
    assert items[0].description == "About Rijksmuseum"


def test_names_are_grouped_before_ranking(services):
    # BR-003, BR-010
    services["groups"] = {
        name_key(i): Name("NEMO Science Museum", "NEMO")
        for i in ranked("NEMO Science Museum")
    }

    items = research.research_section(MUSEUMS, AMSTERDAM)

    assert len(services["grouped"]) == 4  # every page's list, both languages
    assert items[-1].title == "NEMO Science Museum (NEMO)"


def test_prints_one_progress_line_per_search(services, capsys):
    research.research_section(MUSEUMS, AMSTERDAM)

    lines = capsys.readouterr().out.splitlines()
    assert lines == [
        'Museums · English · "best museums to visit in Amsterdam" · 2 websites read',
        'Museums · Dutch · "beste musea in Amsterdam" · 2 websites read',
    ]


def test_a_page_that_fails_is_not_counted_as_read(services, monkeypatch, capsys):
    # NFR-021, AC-048, FR-026: of the two pages found, the second can't be read
    first_page = ranked("Rijksmuseum", "Van Gogh Museum")
    monkeypatch.setattr(
        research,
        "search_pages",
        lambda q, max_results: [
            Page("https://a.com", "a"),
            Page("https://b.com", "b"),
        ],
    )
    monkeypatch.setattr(research, "read_pages", lambda pages, s, c: [first_page, None])

    items = research.research_section(MUSEUMS, LONDON)

    assert capsys.readouterr().out.splitlines() == [
        'Museums · English · "best museums to visit in London" · 1 websites read'
    ]
    assert [s.url for s in services["grouped"]] == ["https://a.com"]
    assert [i.title for i in items] == ["Rijksmuseum", "Van Gogh Museum"]


def test_english_speaking_city_has_one_search(services, capsys):
    items = research.research_section(MUSEUMS, LONDON)

    assert services["translated"] == []
    assert services["searched"] == ["best museums to visit in London"]
    assert [i.title for i in items] == ["British Museum"]
    assert len(capsys.readouterr().out.splitlines()) == 1


def test_museums_section_is_limited_to_10():
    assert MUSEUMS.limit == 10


@pytest.mark.parametrize(
    ("key", "expected"),
    [("bars", ["Waterhole"]), ("neighborhoods", ["Gay Street", "Waterhole"])],
)
def test_lgbt_venues_are_dropped_from_bars_only(monkeypatch, key, expected):
    # BR-006, AC-009
    section = next(s for s in SECTIONS if s.key == key)
    page_list = ranked("Gay Street", "Waterhole")
    page_list[0].lgbt_venue = True
    monkeypatch.setattr(
        research, "search_pages", lambda q, max_results: [Page("https://a.com", "")]
    )
    monkeypatch.setattr(research, "read_pages", lambda pages, s, c: [page_list])
    monkeypatch.setattr(research, "group_names", lambda sources, s, c: {})

    items = research.research_section(section, LONDON)

    assert [i.title for i in items] == expected


NEIGHBORHOODS = next(s for s in SECTIONS if s.key == "neighborhoods")
ATTRACTIONS = next(s for s in SECTIONS if s.key == "attractions")


@pytest.fixture
def two_searches(monkeypatch):
    """Stub the services for a section with two searches; record what is read."""
    calls = {"searched": [], "read": [], "same_as_shown": []}
    results = {
        "best neighborhoods to explore in Amsterdam": [Page("https://a.com/1", "a")],
        "best neighborhoods to explore in Amsterdam (nl)": [
            Page("https://b.nl/1", "b")
        ],
        # a.com/1 is found again: it is read and counted once
        "where to stay in Amsterdam": [
            Page("https://a.com/1", "a"),
            Page("https://c.com/1", "c"),
        ],
        "where to stay in Amsterdam (nl)": [],
    }
    lists = {
        "a": ranked("Jordaan", "De Pijp"),
        "b": ranked("Jordaan"),
        "c": ranked("De Pijp"),
    }

    def fake_search(query, max_results):
        calls["searched"].append(query)
        return results[query]

    def fake_read(pages, section, city):
        calls["read"] += [page.url for page in pages]
        return [lists[page.text] for page in pages]

    def fake_group(sources, section, city):
        calls["sources"] = sources
        return {}

    monkeypatch.setattr(research, "translate_query", lambda q, lang: f"{q} (nl)")
    monkeypatch.setattr(research, "search_pages", fake_search)
    monkeypatch.setattr(research, "read_pages", fake_read)
    monkeypatch.setattr(research, "group_names", fake_group)
    return calls


def test_each_search_runs_in_both_languages(two_searches, capsys):
    # ADR-0005, FR-025: two searches make four, each with its progress line.
    research.research_section(NEIGHBORHOODS, AMSTERDAM)

    assert two_searches["searched"] == [
        "best neighborhoods to explore in Amsterdam",
        "best neighborhoods to explore in Amsterdam (nl)",
        "where to stay in Amsterdam",
        "where to stay in Amsterdam (nl)",
    ]
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 4
    assert lines[2].startswith('Neighborhoods · English · "where to stay in Amsterdam"')


def test_a_page_found_by_two_searches_is_read_and_counted_once(two_searches):
    research.research_section(NEIGHBORHOODS, AMSTERDAM)

    assert two_searches["read"] == [
        "https://a.com/1",
        "https://b.nl/1",
        "https://c.com/1",
    ]
    assert [s.url for s in two_searches["sources"]] == two_searches["read"]


def test_items_shown_elsewhere_are_left_out_before_the_limit(monkeypatch):
    # BR-012, AC-020: rank everything, drop repeats, then keep the top items.
    names = [f"Place {n}" for n in range(1, 23)]  # 22 items, limit 20
    monkeypatch.setattr(research, "translate_query", lambda q, lang: f"{q} (nl)")
    monkeypatch.setattr(
        research, "search_pages", lambda q, max_results: [Page(f"https://{q}", q)]
    )
    monkeypatch.setattr(research, "read_pages", lambda pages, s, c: [ranked(*names)])
    monkeypatch.setattr(research, "group_names", lambda sources, s, c: {})
    asked = {}

    def fake_same_as_shown(titles, shown, city):
        asked.update(titles=titles, shown=shown)
        return ["Place 1", "Place 3"]

    monkeypatch.setattr(research, "same_as_shown", fake_same_as_shown)

    items = research.research_section(ATTRACTIONS, LONDON, lambda: ["Rijksmuseum"])

    assert asked == {"titles": names, "shown": ["Rijksmuseum"]}
    titles = [i.title for i in items]
    assert titles == [n for n in names if n not in ("Place 1", "Place 3")]
    assert len(titles) == 20


def test_shown_is_asked_once_after_ranking(services, monkeypatch):
    # NFR-020: a section searches, reads and ranks before it asks what the other
    # sections show, so it only waits for them at its repeat check.
    steps = []
    rank_items = research.rank_items

    def fake_rank_items(*args, **rules):
        steps.append("ranked")
        return rank_items(*args, **rules)

    def shown():
        steps.append("shown asked")
        return ["Rijksmuseum"]

    def fake_same_as_shown(titles, shown, city):
        steps.append(f"repeats checked against {shown}")
        return []

    monkeypatch.setattr(research, "rank_items", fake_rank_items)
    monkeypatch.setattr(research, "same_as_shown", fake_same_as_shown)

    research.research_section(MUSEUMS, AMSTERDAM, shown)

    assert steps == [
        "ranked",
        "shown asked",
        "repeats checked against ['Rijksmuseum']",
    ]


def test_places_are_checked_on_google_after_repeats_are_left_out(monkeypatch):
    # BR-008: the closed-place check runs as the section is researched, after
    # BR-012's repeats are left out, and fills the section up to its limit.
    names = [f"Place {n}" for n in range(1, 18)]
    monkeypatch.setattr(research, "translate_query", lambda q, lang: f"{q} (nl)")
    monkeypatch.setattr(
        research, "search_pages", lambda q, max_results: [Page(f"https://{q}", q)]
    )
    monkeypatch.setattr(research, "read_pages", lambda pages, s, c: [ranked(*names)])
    monkeypatch.setattr(research, "group_names", lambda sources, s, c: {})
    monkeypatch.setattr(research, "same_as_shown", lambda t, s, c: ["Place 1"])
    asked = {}

    def fake_open_places(items, city, limit, with_photos):
        asked.update(
            titles=[i.title for i in items], limit=limit, with_photos=with_photos
        )
        return items[1:3]  # pretend Place 2 closed

    monkeypatch.setattr(research, "open_places", fake_open_places)

    items = research.research_section(ATTRACTIONS, LONDON, lambda: ["Rijksmuseum"])

    assert asked == {"titles": names[1:], "limit": 20, "with_photos": True}
    assert [i.title for i in items] == ["Place 3", "Place 4"]


def test_tips_are_not_checked_on_google(monkeypatch):
    one_page_listing(monkeypatch, ranked("Mind the bike lanes"))

    def fail(*args):
        raise AssertionError("tips are not places")

    monkeypatch.setattr(research, "open_places", fail)
    monkeypatch.setattr(research, "add_web_photos", fail)  # FR-019: no photos
    monkeypatch.setattr(research, "add_google_photos", fail)

    assert research.research_section(TIPS, LONDON)


def test_the_kept_items_get_web_photos_after_google(services, monkeypatch):
    # FR-008: items that aren't places get a web photo, once the section is full
    asked = []

    def fake_open_places(items, city, limit, with_photos):
        return items[:2]

    monkeypatch.setattr(research, "open_places", fake_open_places)
    monkeypatch.setattr(
        research, "add_web_photos", lambda items, city, word: asked.append(items)
    )

    items = research.research_section(MUSEUMS, AMSTERDAM)

    assert asked == [items] and len(items) == 2


def test_photos_come_from_google_then_the_web_then_google(services, monkeypatch):
    # FR-029, ADR-0019: places on Google first, every item on the web, then
    # other items on Google
    order = []

    def fake_open_places(items, city, limit, with_photos):
        order.append("open_places")
        return items[:2]

    monkeypatch.setattr(research, "open_places", fake_open_places)
    monkeypatch.setattr(
        research, "add_web_photos", lambda items, city, word: order.append("web")
    )
    monkeypatch.setattr(
        research, "add_google_photos", lambda items, city: order.append("google")
    )

    research.research_section(MUSEUMS, AMSTERDAM)

    assert order == ["open_places", "web", "google"]


def test_the_web_photo_search_gets_the_sections_word(monkeypatch):
    # FR-029, AC-066: "food" for food, nothing for another section
    one_page_listing(monkeypatch, ranked("Paris-Brest"))
    words = []
    monkeypatch.setattr(research, "merge_repeats", lambda sources, groups, *a: groups)
    monkeypatch.setattr(research, "open_places", lambda items, *a: items)
    monkeypatch.setattr(
        research, "add_web_photos", lambda items, city, word: words.append(word)
    )
    monkeypatch.setattr(research, "add_google_photos", lambda items, city: None)
    food = next(s for s in SECTIONS if s.key == "food")

    research.research_section(food, LONDON)
    research.research_section(MUSEUMS, LONDON)

    assert words == ["food", ""]


def test_only_a_food_is_searched_without_the_city_and_last(monkeypatch):
    # AC-070, ADR-0019: after Google's exact match, and never for a museum
    one_page_listing(monkeypatch, ranked("Croissant"))
    order = []
    monkeypatch.setattr(research, "merge_repeats", lambda sources, groups, *a: groups)
    monkeypatch.setattr(research, "open_places", lambda items, *a: items)
    monkeypatch.setattr(research, "add_web_photos", lambda *a: order.append("web"))
    monkeypatch.setattr(
        research, "add_google_photos", lambda *a: order.append("google")
    )
    monkeypatch.setattr(
        research,
        "add_photos_without_city",
        lambda items, word: order.append(f"without city: {word}"),
    )
    food = next(s for s in SECTIONS if s.key == "food")

    research.research_section(food, LONDON)

    assert order == ["web", "google", "without city: food"]

    order.clear()
    research.research_section(MUSEUMS, LONDON)

    assert order == ["web", "google"]


def test_gifts_are_never_places(monkeypatch):
    # FR-031, AC-053: even a gift the page reader marks as a place gets no
    # Google lookup for a place, and so no link; its photos come as an item's do
    gifts = ranked("Delft Blue pottery")
    gifts[0].is_place = True
    one_page_listing(monkeypatch, gifts)

    def fail(*args):
        raise AssertionError("a gift is not a place")

    monkeypatch.setattr(places, "find_place", fail)
    with_photos = []
    monkeypatch.setattr(
        research, "add_web_photos", lambda items, city, word: with_photos.append("web")
    )
    monkeypatch.setattr(
        research, "add_google_photos", lambda items, city: with_photos.append("google")
    )
    section = next(s for s in SECTIONS if s.key == "gifts")

    [gift] = research.research_section(section, LONDON)

    assert gift.is_place is False
    assert gift.maps_url == "" and gift.instagram_url == ""
    assert with_photos == ["web", "google"]  # FR-029


def test_restaurants_under_dishes_get_no_web_photos(monkeypatch):
    # FR-012: restaurants show their names and links only
    one_page_listing(monkeypatch, ranked("Winkel 43"))

    def fail(*args):
        raise AssertionError("restaurants show no photo")

    monkeypatch.setattr(research, "add_web_photos", fail)
    monkeypatch.setattr(research, "add_google_photos", fail)

    assert research.research_section(restaurants_section("Apple pie"), LONDON)


def test_items_carry_their_names_and_whether_they_are_places(services):
    # places.py searches with these and matches the result's name against them.
    services["groups"] = {
        name_key(i): Name("NEMO Science Museum", "NEMO")
        for i in ranked("NEMO Science Museum")
    }

    items = research.research_section(MUSEUMS, AMSTERDAM)

    assert items[-1].english_name == "NEMO Science Museum"
    assert items[-1].local_name == "NEMO"
    assert items[-1].is_place is False  # the stubbed pages mark no places


def test_nothing_shown_makes_no_repeat_check(two_searches, monkeypatch):
    def fail(*args):
        raise AssertionError("same_as_shown should not be called")

    monkeypatch.setattr(research, "same_as_shown", fail)

    assert research.research_section(NEIGHBORHOODS, AMSTERDAM)


def test_translate_query_uses_structured_output(monkeypatch):
    seen = {}

    class FakeStructured:
        def invoke(self, prompt):
            seen["prompt"] = prompt
            return research.Translation(query="beste musea in Amsterdam")

    class FakeModel:
        def with_structured_output(self, schema, method):
            seen["method"] = method
            return FakeStructured()

    monkeypatch.setattr(research, "writer_model", FakeModel)

    query = research.translate_query("best museums to visit in Amsterdam", "Dutch")

    assert query == "beste musea in Amsterdam"
    assert seen["method"] == "json_schema"
    assert "Dutch" in seen["prompt"]
    assert "best museums to visit in Amsterdam" in seen["prompt"]


TIPS = next(s for s in SECTIONS if s.key == "tips")


def one_page_listing(monkeypatch, items, weak=()):
    """Stub the services so one page lists `items`; `weak_tips` answers `weak`
    and records the descriptions it was given."""
    asked = []

    def fake_weak_tips(descriptions, city):
        asked.append(descriptions)
        return list(weak)

    monkeypatch.setattr(
        research, "search_pages", lambda q, max_results: [Page("https://a.com", "")]
    )
    monkeypatch.setattr(research, "read_pages", lambda pages, s, c: [items])
    monkeypatch.setattr(research, "group_names", lambda sources, s, c: {})
    monkeypatch.setattr(research, "weak_tips", fake_weak_tips)
    return asked


@pytest.mark.parametrize(("section", "kept"), [(TIPS, True), (MUSEUMS, False)])
def test_a_tip_marked_as_a_warning_is_kept(monkeypatch, section, kept):
    # FR-018: a tip that warns travelers is still a tip; other sections drop traps.
    warning = ranked("Mind the bike lanes")
    warning[0].warns_against = True
    one_page_listing(monkeypatch, warning)

    items = research.research_section(section, LONDON)

    assert [i.title for i in items] == (["Mind the bike lanes"] if kept else [])


def test_tips_keep_at_most_10(monkeypatch):
    # FR-018, AC-002
    one_page_listing(monkeypatch, ranked(*[f"Tip {n}" for n in range(1, 13)]))

    items = research.research_section(TIPS, LONDON)

    assert [i.title for i in items] == [f"Tip {n}" for n in range(1, 11)]


def test_a_weak_tip_is_dropped_and_the_11th_moves_up(monkeypatch):
    # FR-018, FR-020: the ranking keeps the order; a dropped tip's slot goes on.
    asked = one_page_listing(
        monkeypatch, ranked(*[f"Tip {n}" for n in range(1, 13)]), weak=[2]
    )

    items = research.research_section(TIPS, LONDON)

    assert asked == [[f"About Tip {n}" for n in range(1, 13)]]
    assert [i.title for i in items] == [f"Tip {n}" for n in [1, *range(3, 12)]]


def test_only_the_top_30_tips_are_checked(monkeypatch):
    asked = one_page_listing(monkeypatch, ranked(*[f"Tip {n}" for n in range(1, 41)]))

    items = research.research_section(TIPS, LONDON)

    assert len(asked[0]) == 30
    assert len(items) == 10


def test_tips_never_exceed_10_however_many_are_weak(monkeypatch):
    one_page_listing(
        monkeypatch, ranked(*[f"Tip {n}" for n in range(1, 31)]), weak=[1, 2, 3]
    )

    items = research.research_section(TIPS, LONDON)

    assert [i.title for i in items] == [f"Tip {n}" for n in range(4, 14)]


def test_a_tip_with_no_clean_description_is_left_out(monkeypatch):
    # BR-019, AC-051: a tip is only its advice, so the next one takes its place
    tips = ranked(*[f"Tip {n}" for n in range(1, 13)])
    tips[1].description = "Write to deals@scam.example for tickets."
    asked = one_page_listing(monkeypatch, tips)

    items = research.research_section(TIPS, LONDON)

    assert "" not in asked[0]  # it isn't sent to be reviewed either
    assert [i.title for i in items] == [f"Tip {n}" for n in [1, *range(3, 12)]]


def test_other_sections_do_not_check_for_weak_tips(monkeypatch):
    asked = one_page_listing(monkeypatch, ranked("Rijksmuseum"))

    research.research_section(MUSEUMS, LONDON)

    assert asked == []


def test_a_translation_is_cached_by_query_and_language(monkeypatch, disk_cache):
    asked = []

    class FakeStructured:
        def invoke(self, prompt):
            asked.append(prompt)
            return research.Translation(query=f"translation {len(asked)}")

    class FakeModel:
        def with_structured_output(self, schema, method):
            return FakeStructured()

    monkeypatch.setattr(research, "writer_model", FakeModel)

    first = research.translate_query("best museums in Amsterdam", "Dutch")
    second = research.translate_query("best museums in Amsterdam", "Dutch")
    other = research.translate_query("best museums in Amsterdam", "German")

    assert first == second == "translation 1"
    assert other == "translation 2"
    assert len(asked) == 2


def test_each_search_reads_10_pages(monkeypatch):
    # ADR-0007, FR-024: 10 pages per search, under the maximum of 15
    asked = []

    def fake_search(query, max_results):
        asked.append(max_results)
        return []

    monkeypatch.setattr(research, "translate_query", lambda q, lang: f"{q} (nl)")
    monkeypatch.setattr(research, "search_pages", fake_search)
    monkeypatch.setattr(research, "read_pages", lambda pages, s, c: [])
    monkeypatch.setattr(research, "group_names", lambda sources, s, c: {})

    research.research_section(MUSEUMS, AMSTERDAM)

    assert asked == [10, 10]


def test_attractions_searches_read_15_pages(monkeypatch):
    # ADR-0007, FR-024: attractions read the maximum of 15 pages per search
    asked = []

    def fake_search(query, max_results):
        asked.append(max_results)
        return []

    monkeypatch.setattr(research, "translate_query", lambda q, lang: f"{q} (nl)")
    monkeypatch.setattr(research, "search_pages", fake_search)
    monkeypatch.setattr(research, "read_pages", lambda pages, s, c: [])
    monkeypatch.setattr(research, "group_names", lambda sources, s, c: {})

    research.research_section(ATTRACTIONS, AMSTERDAM)

    assert asked == [15] * 6  # 3 searches (ADR-0010), in English and Dutch


def test_searches_use_the_search_name(monkeypatch):
    # BR-016: Valencia, Venezuela must not search for Valencia, Spain
    venezuela = City(
        name="Valencia",
        region="",
        search_name="Valencia, Venezuela",
        country="Venezuela",
        language="English",
    )
    monkeypatch.setattr(research, "translate_query", lambda query, language: query)

    assert research.searches(MUSEUMS, venezuela) == [
        ("English", "best museums to visit in Valencia, Venezuela")
    ]


def test_a_namesake_city_reads_only_pages_that_name_its_country(monkeypatch, capsys):
    # BR-018: the search can't keep out Valencia, Spain, so the pages are filtered
    pages = [
        Page("https://a.com", "Museums of Valencia, Spain"),
        Page("https://b.com", "Museums of Valencia, Venezuela"),
    ]
    read = []
    venezuela = City(
        name="Valencia",
        region="",
        search_name="Valencia, Venezuela",
        country="Venezuela",
        language="English",
    )
    monkeypatch.setattr(research, "search_pages", lambda q, max_results: pages)
    monkeypatch.setattr(
        research,
        "read_pages",
        lambda found, section, city: (
            read.extend(p.url for p in found) or [[] for _ in found]
        ),
    )
    monkeypatch.setattr(research, "group_names", lambda *args: {})
    # Amsterdam below is searched in Dutch too, which would ask Claude.
    monkeypatch.setattr(research, "translate_query", lambda query, language: query)

    research.research_section(MUSEUMS, venezuela)

    assert read == ["https://b.com"]
    assert "1 websites read" in capsys.readouterr().out

    read.clear()
    research.research_section(MUSEUMS, AMSTERDAM)

    assert read == ["https://a.com", "https://b.com"]


FOOD = next(s for s in SECTIONS if s.key == "food")


def stub_food(monkeypatch, repeats):
    """Two food searches, one page each. 17 foods: Churros with chocolate ranks
    above Churros, and one page lists both. Opus answers `repeats`; records the
    titles it was sent."""
    others = [f"Food {n}" for n in range(1, 16)]  # foods 1 to 15
    lists = {
        "a": ranked("Churros with chocolate", "Churros", *others),
        "b": ranked("Churros with chocolate"),
    }
    monkeypatch.setattr(research, "translate_query", lambda query, language: "es")
    monkeypatch.setattr(
        research,
        "search_pages",
        lambda query, max_results: (
            [Page("https://a.com", "a")]
            if query.startswith("traditional")
            else [Page("https://b.com", "b")]
            if query.startswith("best desserts")
            else []
        ),
    )
    monkeypatch.setattr(
        research,
        "read_pages",
        lambda pages, section, city: [lists[p.text] for p in pages],
    )
    monkeypatch.setattr(research, "group_names", lambda sources, s, c: {})
    sent = []

    def fake_merge(sources, groups, items, city):
        sent.append([i.title for i in items])
        return dict(groups, **repeats)

    monkeypatch.setattr(research, "merge_repeats", fake_merge)
    return sent


def test_the_same_food_shows_once_and_the_next_takes_its_place(monkeypatch):
    # AC-065, BR-024
    churros = Name("Churros with chocolate", "Churros with chocolate")
    repeats = {name_key(i): churros for i in ranked("Churros")}
    sent = stub_food(monkeypatch, repeats)

    titles = [i.title for i in research.research_section(FOOD, LONDON)]

    assert len(sent) == 1
    assert len(sent[0]) == 17  # the whole ranking, not only the top 16
    assert titles[0] == "Churros with chocolate"
    assert "Churros" not in titles
    assert len(titles) == 16
    assert "Food 15" in titles  # the 17th took the free place


def test_the_merged_food_counts_both_names_and_a_page_once(monkeypatch):
    # BR-024, BR-003: Churros alone beats Food 1 only with both names counted
    others = Name("Food 14", "Food 14")
    stub_food(monkeypatch, {name_key(i): others for i in ranked("Churros")})
    sources = [
        research.Source("https://a.com", "English", ranked("X", "Food 14", "Churros")),
        research.Source("https://b.com", "English", ranked("X", "Churros")),
    ]
    monkeypatch.setattr(research, "group_names", lambda sources, s, c: {})

    items = research.rank_sources(sources, FOOD, LONDON)

    # a.com lists both names and counts once, at rank 2; b.com adds Churros
    assert [i.title for i in items] == ["X", "Food 14"]


def test_a_section_without_the_flag_makes_no_merge_call(services, monkeypatch):
    def fail(*args):
        raise AssertionError("merge_repeats was called")

    monkeypatch.setattr(research, "merge_repeats", fail)

    research.research_section(MUSEUMS, AMSTERDAM)
