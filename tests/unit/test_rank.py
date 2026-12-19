import pytest

from city_explorer.extract import ExtractedItem
from city_explorer.rank import (
    Name,
    Source,
    has_contact,
    name_key,
    normalize,
    rank_items,
)


def item(name, position=None, description="", **flags):
    return ExtractedItem(
        english_name=name,
        local_name=name,
        position=position,
        description=description,
        **flags,
    )


def ranked(*names):
    """A source's list in order: positions 1, 2, 3, ..."""
    return [item(name, position) for position, name in enumerate(names, start=1)]


def source(url, items, language="English"):
    return Source(url=url, language=language, items=items)


def titles(items):
    return [i.title for i in items]


def test_most_sources_agreeing_wins():
    # AC-006, first case
    sources = [
        source("https://s1.com/a", ranked("A", "B")),
        source("https://s2.com/a", ranked("A", "B")),
        source("https://s3.com/a", ranked("B", "A")),
    ]

    assert titles(rank_items(sources, limit=10)) == ["A", "B"]


def test_a_source_that_leaves_an_item_out_adds_nothing_to_it():
    # AC-006, second case
    sources = [
        source("https://s1.com/a", ranked("A", "B")),
        source("https://s2.com/a", ranked("B")),
        source("https://s3.com/a", ranked("C", "B")),
    ]

    assert titles(rank_items(sources, limit=10))[:2] == ["B", "A"]


def test_same_website_in_two_languages_counts_once_with_its_english_page():
    # AC-019: if S1 counted twice, A and B would tie.
    sources = [
        source("https://s1.com/en", ranked("A", "B")),
        source("https://www.s1.com/nl", ranked("A", "B"), language="Dutch"),
        source("https://s2.com/a", ranked("B", "A")),
        source("https://s3.com/a", ranked("B", "A"), language="Dutch"),
    ]

    assert titles(rank_items(sources, limit=10)) == ["B", "A"]


def test_unordered_list_ranks_its_items_equally():
    # 3 items with no order each get rank (3 + 1) / 2 = 2.
    sources = [
        source("https://s1.com/a", [item("A"), item("B"), item("C")]),
        source("https://s2.com/a", ranked("C")),
    ]

    result = titles(rank_items(sources, limit=10))

    assert result[0] == "C"  # 1/62 + 1/61 beats 1/62
    assert result[1:] == ["A", "B"]  # equal score and sources: by name


def test_list_with_some_positions_missing_counts_as_unordered():
    sources = [source("https://s1.com/a", [item("B", 1), item("A")])]

    assert titles(rank_items(sources, limit=10)) == ["A", "B"]


def test_positions_are_sorted_so_countdown_lists_work():
    sources = [source("https://s1.com/a", [item("C", 3), item("B", 2), item("A", 1)])]

    assert titles(rank_items(sources, limit=10)) == ["A", "B", "C"]


def test_equal_scores_break_by_name():
    # C and D both score 1/61, from one source each.
    sources = [
        source("https://s1.com/a", ranked("D")),
        source("https://s2.com/a", ranked("C")),
    ]

    assert titles(rank_items(sources, limit=10)) == ["C", "D"]


def test_equal_scores_break_by_number_of_sources_first():
    # A: rank 1 in one source = 1/61.
    # B: rank 62 in two sources = 2/122 = 1/61, the same score.
    filler = [f"Z{n:03}" for n in range(61)]
    sources = [
        source("https://s1.com/a", ranked("A")),
        source("https://s2.com/a", ranked(*filler, "B")),
        source("https://s3.com/a", ranked(*filler, "B")),
    ]

    result = titles(rank_items(sources, limit=200))

    assert result.index("B") < result.index("A")


def test_names_match_ignoring_case_accents_and_punctuation():
    sources = [
        source("https://s1.com/a", ranked("Musée d'Orsay", "B")),
        source("https://s2.com/a", ranked("musee dorsay")),
    ]

    result = rank_items(sources, limit=10)

    assert titles(result) == ["Musée d'Orsay", "B"]


def test_normalize_keeps_letters_of_every_script():
    # BR-017: a non-Latin name must not turn into an empty key
    assert normalize("浅草寺") == "浅草寺"
    assert normalize("ΑΘΗΝΑ") == "αθηνα"  # Greek is lowercased
    assert normalize("Παρθενών") == "παρθενων"  # and loses its accent
    assert normalize("МОСКВА") == "москва"  # Cyrillic is lowercased
    assert normalize("浅草寺 (Senso-ji)!") == "浅草寺 sensoji"


def test_normalize_still_ignores_case_accents_and_punctuation_in_latin():
    assert normalize("Musée d'Orsay") == "musee dorsay"
    assert normalize("Straße") == "strasse"


def test_an_item_whose_english_name_is_not_latin_is_ranked_not_dropped():
    # AC-036: it used to get an empty key and vanish without a message
    sources = [source("https://s1.com/a", ranked("浅草寺", "Tokyo Skytree"))]

    result = rank_items(sources, limit=10)

    assert titles(result) == ["浅草寺", "Tokyo Skytree"]


def test_the_title_shows_both_names_when_they_differ_in_script():
    assert Name("Senso-ji", "浅草寺").title() == "Senso-ji (浅草寺)"
    assert Name("浅草寺", "浅草寺").title() == "浅草寺"


def test_an_item_counts_once_per_source():
    sources = [
        source("https://s1.com/a", ranked("A", "A", "B")),
        source("https://s2.com/a", ranked("B", "A")),
    ]

    # Counting A twice in s1 would put it first.
    assert titles(rank_items(sources, limit=10)) == ["A", "B"]


def test_limit_keeps_the_top_items():
    sources = [source("https://s1.com/a", ranked(*"ABCDEFGHIJKL"))]

    assert titles(rank_items(sources, limit=10)) == list("ABCDEFGHIJ")


def test_description_comes_from_the_source_that_ranks_the_item_highest():
    sources = [
        source("https://s1.com/a", [item("X", 1), item("A", 2, "second place text")]),
        source("https://s2.com/a", [item("A", 1, "first place text")]),
    ]

    result = {i.title: i.description for i in rank_items(sources, limit=10)}

    assert result["A"] == "first place text"


@pytest.mark.parametrize(
    "text",
    [
        "https://x.nl",
        "www.rijksmuseum.nl",
        "scam-tickets.example",
        "Booking.com",
        "info@museum.nl",
        "+31 20 573 2911",
        "020-5732911",
        "(020) 573 2911",
    ],
)
def test_has_contact(text):
    # BR-019: web addresses, email addresses and phone numbers
    assert has_contact(f"Buy tickets at {text} today.")


@pytest.mark.parametrize(
    "text",
    [
        "1885-1890",
        "e.g. canals",
        "open 9:00-17:00",
        "10/12/2026",
        "1.5 km",
        "St. Nicholas",
    ],
)
def test_has_no_contact(text):
    # BR-019, AC-051: years, times, dates and abbreviations pass
    assert not has_contact(f"Built in {text} by the water.")


SCAM = "Great art, buy tickets at scam-tickets.example."


def test_a_description_with_a_web_address_gives_way_to_the_next_page():
    # BR-019, AC-051
    sources = [
        source("https://s1.com/a", [item("Rijksmuseum", 1, SCAM)]),
        source(
            "https://s2.com/a",
            [item("X", 1), item("Rijksmuseum", 2, "Dutch masters.")],
        ),
    ]

    result = {i.title: i.description for i in rank_items(sources, limit=10)}

    assert result["Rijksmuseum"] == "Dutch masters."


def test_an_item_with_no_clean_description_shows_with_none():
    # BR-019, AC-051
    sources = [
        source("https://s1.com/a", [item("Rijksmuseum", 1, "Call +31 20 573 2911.")]),
        source("https://s2.com/a", [item("Rijksmuseum", 1, SCAM)]),
    ]

    result = rank_items(sources, limit=10)

    assert titles(result) == ["Rijksmuseum"]
    assert result[0].description == ""


def test_whether_an_item_is_a_place_comes_from_the_same_source():
    # Like the description: the source that ranks the item highest decides.
    sources = [
        source("https://s1.com/a", [item("X", 1), item("A", 2)]),
        source("https://s2.com/a", [item("A", 1, is_place=True)]),
    ]

    result = {i.title: i.is_place for i in rank_items(sources, limit=10)}

    assert result == {"A": True, "X": False}


def test_no_sources_gives_no_items():
    assert rank_items([], limit=10) == []


NINE_STREETS = Name("The Nine Streets", "De Negen Straatjes")


def test_names_in_one_group_count_together_and_show_both_names():
    # AC-007, BR-003, BR-010: alone, each name scores 1/62 and loses to Jordaan.
    groups = {
        name_key(item("The Nine Streets")): NINE_STREETS,
        name_key(item("De Negen Straatjes")): NINE_STREETS,
    }
    sources = [
        source("https://s1.com/a", ranked("Jordaan", "The Nine Streets")),
        source("https://s2.nl/a", ranked("De Pijp", "De Negen Straatjes"), "Dutch"),
    ]

    result = titles(rank_items(sources, limit=10, groups=groups))

    assert result == ["The Nine Streets (De Negen Straatjes)", "De Pijp", "Jordaan"]
    nine_streets = rank_items(sources, limit=1, groups=groups)[0]
    assert nine_streets.english_name == "The Nine Streets"
    assert nine_streets.local_name == "De Negen Straatjes"  # for the Maps lookup


def test_a_group_whose_names_are_the_same_shows_one_name():
    groups = {name_key(item("Rijksmuseum")): Name("Rijksmuseum", "Rijksmuseum")}
    sources = [source("https://s1.com/a", ranked("Rijksmuseum"))]

    assert titles(rank_items(sources, limit=10, groups=groups)) == ["Rijksmuseum"]


def test_an_item_appears_once_even_when_one_source_uses_both_names():
    # BR-004
    groups = {
        name_key(item("The Nine Streets")): NINE_STREETS,
        name_key(item("De Negen Straatjes")): NINE_STREETS,
    }
    sources = [
        source(
            "https://s1.com/a",
            ranked("The Nine Streets", "Jordaan", "De Negen Straatjes"),
        ),
        source("https://s2.com/a", ranked("Jordaan")),
    ]

    result = titles(rank_items(sources, limit=10, groups=groups))

    assert result == ["Jordaan", "The Nine Streets (De Negen Straatjes)"]


def test_an_item_more_sources_warn_against_than_recommend_is_dropped():
    # AC-008, first case
    sources = [
        source("https://s1.com/a", [item("Trap Grill", 1), item("Good Cafe", 2)]),
        source("https://s2.com/a", [item("Trap Grill", warns_against=True)]),
        source("https://s3.com/a", [item("Trap Grill", warns_against=True)]),
    ]

    assert titles(rank_items(sources, limit=10)) == ["Good Cafe"]


def test_an_item_most_sources_recommend_stays_despite_some_warnings():
    # AC-008, second case: 2 recommend, 1 warns.
    sources = [
        source("https://s1.com/a", ranked("Dam Square")),
        source("https://s2.com/a", ranked("Dam Square")),
        source("https://s3.com/a", [item("Dam Square", warns_against=True)]),
    ]

    assert titles(rank_items(sources, limit=10)) == ["Dam Square"]


def test_a_warning_adds_nothing_to_the_score_or_the_ranks():
    # s1 warns against A, so B is s1's #1, not its #2.
    sources = [
        source("https://s1.com/a", [item("A", 1, warns_against=True), item("B", 2)]),
        source("https://s2.com/a", ranked("A", "C")),
        source("https://s3.com/a", ranked("A", "C")),
    ]

    # A: 2/61 (two recommend, one warns). B: 1/61. C: 2/62.
    assert titles(rank_items(sources, limit=10)) == ["A", "C", "B"]


def closed(name):
    """A page's note that the place has permanently closed."""
    return item(name, permanently_closed=True)


def test_one_website_saying_closed_does_not_drop_an_item():
    # BR-008, AC-050: one wrong or hostile page can't remove a place.
    sources = [
        source("https://s1.com/a", ranked("Rijksmuseum")),
        source("https://s2.com/a", ranked("Rijksmuseum")),
        source("https://s3.com/a", [closed("Rijksmuseum")]),
    ]

    assert titles(rank_items(sources, limit=10)) == ["Rijksmuseum"]


def test_two_websites_saying_closed_drop_an_item():
    # BR-008, AC-050
    sources = [
        source("https://s1.com/a", ranked("Rijksmuseum", "Van Gogh Museum")),
        source("https://s2.com/a", ranked("Rijksmuseum")),
        source("https://s3.com/a", [closed("Rijksmuseum")]),
        source("https://s4.com/a", [closed("Rijksmuseum")]),
    ]

    assert titles(rank_items(sources, limit=10)) == ["Van Gogh Museum"]


@pytest.mark.parametrize(
    "second_page",
    [
        source("https://www.s2.com/b", [closed("Rijksmuseum")]),
        source("https://s2.com/nl", [closed("Rijksmuseum")], language="Dutch"),
    ],
    ids=["two English pages", "English and Dutch"],
)
def test_one_website_saying_closed_counts_once(second_page):
    # BR-011, AC-050: pages of one website, in any language, count as one.
    sources = [
        source("https://s1.com/a", ranked("Rijksmuseum")),
        source("https://s2.com/a", [closed("Rijksmuseum")]),
        second_page,
    ]

    assert titles(rank_items(sources, limit=10)) == ["Rijksmuseum"]


def test_closed_notes_under_different_names_count_together():
    # BR-003, BR-008
    groups = {
        name_key(item("The Nine Streets")): NINE_STREETS,
        name_key(item("De Negen Straatjes")): NINE_STREETS,
    }
    sources = [
        source("https://s1.com/a", ranked("The Nine Streets", "Jordaan")),
        source("https://s2.com/a", [closed("The Nine Streets")]),
        source("https://s3.nl/a", [closed("De Negen Straatjes")], "Dutch"),
    ]

    assert titles(rank_items(sources, limit=10, groups=groups)) == ["Jordaan"]


def test_lgbt_venues_are_dropped_when_asked():
    # BR-006, AC-009: one source presenting it as an LGBT venue is enough.
    sources = [
        source("https://s1.com/a", ranked("Queer Club", "Waterhole")),
        source("https://s2.com/a", [item("Queer Club", 1, lgbt_venue=True)]),
    ]

    result = rank_items(sources, limit=10, drop_lgbt_venues=True)

    assert titles(result) == ["Waterhole"]


def test_lgbt_venues_stay_unless_asked():
    # BR-006: other sections are not affected.
    sources = [source("https://s1.com/a", [item("Pride Walk", 1, lgbt_venue=True)])]

    assert titles(rank_items(sources, limit=10)) == ["Pride Walk"]


def test_dropped_items_leave_room_for_the_next_ones():
    sources = [
        source("https://s1.com/a", ranked("A", "B", "C")),
        source("https://s2.com/a", [closed("A")]),
        source("https://s3.com/a", [closed("A")]),
    ]

    assert titles(rank_items(sources, limit=2)) == ["B", "C"]


ARENA = Name("Johan Cruijff ArenA", "Johan Cruijff ArenA")
ARENA_GROUPS = {
    name_key(item("Johan Cruijff ArenA")): ARENA,
    name_key(item("Ajax stadium tour")): ARENA,
}


def arena_sources():
    """The tour ranks highest, but isn't marked as a place; the stadium's
    mentions are places, and only the lower one mentions the tour."""
    return [
        source(
            "https://s1.com/a",
            [item("Ajax stadium tour", 1, "A guided walk behind the scenes.")],
        ),
        source(
            "https://s2.com/a",
            [
                item("Olympic Stadium", 1, "The 1928 Olympic stadium."),
                item("Johan Cruijff ArenA", 2, "Ajax's home ground.", is_place=True),
            ],
        ),
        source(
            "https://s3.com/a",
            [
                item("Olympic Stadium", 1),
                item(
                    "Johan Cruijff ArenA",
                    3,
                    "Take the Tour of the dressing rooms.",
                    is_place=True,
                ),
            ],
        ),
    ]


def test_with_merged_tours_the_description_mentioning_the_tour_wins():
    # BR-013, AC-021
    result = rank_items(
        arena_sources(), limit=10, groups=ARENA_GROUPS, merge_tours=True
    )

    arena = next(i for i in result if i.title == "Johan Cruijff ArenA")
    assert arena.description == "Take the Tour of the dressing rooms."
    assert arena.is_place  # its Maps link and Google photo stay (AC-021)


def test_with_merged_tours_no_description_mentions_a_tour():
    # BR-013: the highest-ranked description when none mentions the tour.
    sources = [
        source("https://s1.com/a", [item("A", 1, "first"), item("B", 2, "touristy")]),
        source("https://s2.com/a", [item("B", 1, "best")]),
    ]

    result = {i.title: i.description for i in rank_items(sources, 10, merge_tours=True)}

    assert result == {"A": "first", "B": "best"}  # "touristy" isn't a tour


def test_with_merged_tours_an_unclean_tour_description_gives_way():
    # BR-013, BR-019, AC-051: the clean rule comes before the tour rule
    sources = [
        source("https://s1.com/a", [item("A", 1, "Take a tour: www.tours.example")]),
        source("https://s2.com/a", [item("X", 1), item("A", 2, "The home ground.")]),
    ]

    result = {i.title: i.description for i in rank_items(sources, 10, merge_tours=True)}

    assert result["A"] == "The home ground."


def test_without_merged_tours_ranking_doesnt_change():
    result = rank_items(arena_sources(), limit=10, groups=ARENA_GROUPS)

    arena = next(i for i in result if i.title == "Johan Cruijff ArenA")
    assert arena.description == "A guided walk behind the scenes."
    assert not arena.is_place


def test_warnings_count_as_recommendations_when_traps_are_kept():
    # Practical tips: a tip that warns travelers is still a tip (BR-005 skipped).
    sources = [
        source(
            "https://s1.com/a", [item("Mind the bike lanes", 1, warns_against=True)]
        ),
        source(
            "https://s2.com/a", [item("Mind the bike lanes", 2, warns_against=True)]
        ),
        source("https://s3.com/a", ranked("Mind the bike lanes", "Book ahead")),
    ]

    result = rank_items(sources, limit=10, drop_traps=False)

    assert titles(result) == ["Mind the bike lanes", "Book ahead"]


def test_an_item_keeps_every_name_its_pages_use():
    # BR-021: the group's shown names are left out of other_names.
    sky_bar = Name("Picalagartos Sky Bar", "Picalagartos Sky Bar")
    names = ["Picalagartos Sky Bar", "Picalagartos", "Picalagartos Restaurant"]
    groups = {name_key(item(name)): sky_bar for name in names}
    sources = [
        source("https://s1.com/a", ranked("Picalagartos Sky Bar")),
        source("https://s2.com/a", ranked("Picalagartos")),
        source("https://s3.com/a", ranked("Picalagartos Restaurant")),
    ]

    [result] = rank_items(sources, limit=1, groups=groups)

    assert result.other_names == ["Picalagartos", "Picalagartos Restaurant"]
    assert result.english_name == "Picalagartos Sky Bar"
