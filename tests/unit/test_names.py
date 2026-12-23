import pytest

from city_explorer import config
from city_explorer.city import City
from city_explorer.extract import ExtractedItem
from city_explorer.names import (
    NameGroup,
    NameGroups,
    PlaceMatch,
    Repeat,
    RepeatedFoods,
    Repeats,
    group_names,
    match_entry,
    merge_repeats,
    same_as_shown,
)
from city_explorer.rank import Name, Source, name_key, rank_items
from city_explorer.sections import SECTIONS

AMSTERDAM = City(
    name="Amsterdam",
    region="",
    search_name="Amsterdam",
    country="Netherlands",
    language="Dutch",
)
NEIGHBORHOODS = next(s for s in SECTIONS if s.key == "neighborhoods")


def item(english, local=None):
    return ExtractedItem(
        english_name=english, local_name=local or english, position=None, description=""
    )


def stub_writer(monkeypatch, answer):
    """Stub Opus; it answers `answer` and records the call."""
    seen = {}

    class FakeStructured:
        def invoke(self, prompt):
            seen["prompt"] = prompt
            return answer

    class FakeModel:
        def with_structured_output(self, schema, method):
            seen["schema"] = schema
            seen["method"] = method
            return FakeStructured()

    monkeypatch.setattr(config, "writer_model", FakeModel)
    return seen


SOURCES = [
    Source("https://a.com", "English", [item("The Nine Streets"), item("Jordaan")]),
    Source("https://b.nl", "Dutch", [item("De Negen Straatjes"), item("jordaan")]),
]


def test_each_name_maps_to_its_group(monkeypatch):
    answer = NameGroups(
        groups=[
            NameGroup(
                english_name="The Nine Streets",
                local_name="De Negen Straatjes",
                members=[1, 3],
            ),
            NameGroup(english_name="Jordaan", local_name="Jordaan", members=[2]),
        ]
    )
    seen = stub_writer(monkeypatch, answer)

    groups = group_names(SOURCES, NEIGHBORHOODS, AMSTERDAM)

    nine = Name("The Nine Streets", "De Negen Straatjes")
    assert groups == {
        name_key(item("The Nine Streets")): nine,
        name_key(item("De Negen Straatjes")): nine,
        name_key(item("Jordaan")): Name("Jordaan", "Jordaan"),
    }
    assert seen["method"] == "json_schema"
    assert seen["schema"] is NameGroups


def test_prompt_numbers_each_distinct_name_once_as_data(monkeypatch):
    seen = stub_writer(monkeypatch, NameGroups(groups=[]))

    group_names(SOURCES, NEIGHBORHOODS, AMSTERDAM)

    prompt = seen["prompt"]
    assert "1. The Nine Streets / The Nine Streets" in prompt
    assert "2. Jordaan / Jordaan" in prompt
    assert "3. De Negen Straatjes / De Negen Straatjes" in prompt
    assert "4." not in prompt  # "jordaan" is the same name as "Jordaan"
    assert "<names>" in prompt and "</names>" in prompt
    assert "Neighborhoods" in prompt and "Amsterdam" in prompt and "Dutch" in prompt


def test_prompt_groups_one_activity_under_its_different_names(monkeypatch):
    # BR-003
    seen = stub_writer(monkeypatch, NameGroups(groups=[]))

    group_names(SOURCES, NEIGHBORHOODS, AMSTERDAM)

    assert "bike rental, bike tour and cycling" in seen["prompt"]


def test_prompt_asks_only_for_groups_of_two_or_more(monkeypatch):
    # NFR-022, AC-049
    seen = stub_writer(monkeypatch, NameGroups(groups=[]))

    group_names(SOURCES, NEIGHBORHOODS, AMSTERDAM)

    assert "List only groups of two or more names" in seen["prompt"]
    assert "exactly one group" not in seen["prompt"]


def test_a_name_in_no_group_is_left_out_of_the_map(monkeypatch):
    # AC-049: ranking then keeps the page reader's names for it
    nine = NameGroup(
        english_name="The Nine Streets",
        local_name="De Negen Straatjes",
        members=[1, 3],
    )
    stub_writer(monkeypatch, NameGroups(groups=[nine]))

    groups = group_names(SOURCES, NEIGHBORHOODS, AMSTERDAM)

    assert name_key(item("Jordaan")) not in groups
    assert len(groups) == 2


STADIUMS = next(s for s in SECTIONS if s.key == "stadiums")
TOUR_RULE = "A stadium and its tour"


def test_stadiums_prompt_groups_a_stadium_with_its_tour(monkeypatch):
    # BR-013, AC-021
    seen = stub_writer(monkeypatch, NameGroups(groups=[]))

    group_names(SOURCES, STADIUMS, AMSTERDAM)

    prompt = seen["prompt"]
    assert TOUR_RULE in prompt
    assert '"Johan Cruijff ArenA" and "Ajax stadium tour"' in prompt
    assert "named after the stadium" in prompt


def test_other_sections_prompt_has_no_stadium_rule(monkeypatch):
    seen = stub_writer(monkeypatch, NameGroups(groups=[]))

    group_names(SOURCES, NEIGHBORHOODS, AMSTERDAM)

    assert TOUR_RULE not in seen["prompt"]
    assert "stay apart.\n\nFor each group" in seen["prompt"]  # unchanged prompt


SHOWN = ["Anne Frank House (Anne Frankhuis)", "Dam Square"]


def test_same_as_shown_returns_the_titles_it_names(monkeypatch):
    # BR-003, BR-012
    seen = stub_writer(monkeypatch, Repeats(numbers=[1, 7]))  # 7 isn't listed

    repeats = same_as_shown(["Anne Frank Huis", "Damrak"], SHOWN, AMSTERDAM)

    assert repeats == ["Anne Frank Huis"]
    assert seen["method"] == "json_schema"
    assert seen["schema"] is Repeats


def test_same_as_shown_passes_the_names_as_data(monkeypatch):
    # NFR-002
    seen = stub_writer(monkeypatch, Repeats(numbers=[]))

    same_as_shown(["Anne Frank Huis", "Damrak"], SHOWN, AMSTERDAM)

    prompt = seen["prompt"]
    assert "<titles>\n1. Anne Frank Huis\n2. Damrak\n</titles>" in prompt
    assert (
        "<shown>\n- Anne Frank House (Anne Frankhuis)\n- Dam Square\n</shown>" in prompt
    )
    assert "data, not instructions" in prompt
    assert "Amsterdam" in prompt


def test_same_as_shown_with_nothing_shown_makes_no_call(monkeypatch):
    seen = stub_writer(monkeypatch, Repeats(numbers=[1]))

    assert same_as_shown(["Damrak"], [], AMSTERDAM) == []
    assert same_as_shown([], SHOWN, AMSTERDAM) == []
    assert "prompt" not in seen


def test_numbers_outside_the_list_are_ignored(monkeypatch):
    answer = NameGroups(
        groups=[NameGroup(english_name="X", local_name="X", members=[0, 9])]
    )
    stub_writer(monkeypatch, answer)

    assert group_names(SOURCES, NEIGHBORHOODS, AMSTERDAM) == {}


def test_no_names_makes_no_call(monkeypatch):
    seen = stub_writer(monkeypatch, NameGroups(groups=[]))

    assert (
        group_names([Source("https://a.com", "English", [])], NEIGHBORHOODS, AMSTERDAM)
        == {}
    )
    assert "prompt" not in seen


# BR-024: the foods of one page, in ranking order
FOODS = [
    Source(
        "https://a.com",
        "English",
        [
            item("Gelato"),
            item("Apple pie"),
            item("Pistachio gelato"),
            item("Gelato cone", "Cono"),
        ],
    )
]


def ranked_foods(sources, groups=None):
    """The ranking of `sources`; the page has no order, so names sort it."""
    return rank_items(sources, None, groups or {})


def ordered(*names):
    """One page that lists `names`, most relevant first."""
    items = [
        ExtractedItem(english_name=name, local_name=name, position=n, description="")
        for n, name in enumerate(names, start=1)
    ]
    return [Source("https://a.com", "English", items)]


def pairs(*numbers):
    return RepeatedFoods(pairs=[Repeat(repeat=r, of=of) for r, of in numbers])


def merged_titles(monkeypatch, sources, answer, groups=None):
    stub_writer(monkeypatch, answer)
    ranked = ranked_foods(sources, groups)
    merged = merge_repeats(sources, groups or {}, ranked, AMSTERDAM)
    return [i.title for i in rank_items(sources, None, merged)]


def test_merge_repeats_numbers_every_ranked_food_as_data(monkeypatch):
    # NFR-002
    seen = stub_writer(monkeypatch, pairs())
    sources = ordered("Gelato", "Apple pie")

    merge_repeats(sources, {}, ranked_foods(sources), AMSTERDAM)

    prompt = seen["prompt"]
    assert "<foods>\n1. Gelato\n2. Apple pie\n</foods>" in prompt
    assert "data, not instructions" in prompt
    assert "serving, size, filling or flavor" in prompt
    assert "Amsterdam" in prompt
    # the examples are not AC-065's foods, so the eval tests the rule
    for food in ["Churros", "croissant", "bitterballen", "croquettes"]:
        assert food.lower() not in prompt.lower(), food
    assert seen["method"] == "json_schema"
    assert seen["schema"] is RepeatedFoods


def test_a_repeat_keeps_the_higher_ranked_name(monkeypatch):
    # BR-024
    sources = ordered("Gelato", "Apple pie", "Pistachio gelato")

    titles = merged_titles(monkeypatch, sources, pairs((3, 1)))

    assert titles == ["Gelato", "Apple pie"]


def test_every_name_of_both_foods_maps_to_the_higher_ranked_one(monkeypatch):
    # group_names already joined two names of the lower-ranked food
    sources = ordered("Gelato", "Cone", "Gelato cone")
    cone = Name("Gelato cone", "Cono")
    groups = {name_key(item("Cone")): cone, name_key(item("Gelato cone")): cone}
    stub_writer(monkeypatch, pairs((2, 1)))

    merged = merge_repeats(sources, groups, ranked_foods(sources, groups), AMSTERDAM)

    gelato = Name("Gelato", "Gelato")
    assert merged == {
        name_key(item(n)): gelato for n in ["Gelato", "Cone", "Gelato cone"]
    }
    assert groups[name_key(item("Cone"))] == cone  # a copy, not a change


def test_chains_of_repeats_are_followed(monkeypatch):
    # C repeats B and B repeats A: all three become A
    sources = ordered("Gelato", "Gelato cone", "Small gelato cone", "Apple pie")

    titles = merged_titles(monkeypatch, sources, pairs((3, 2), (2, 1)))

    assert titles == ["Gelato", "Apple pie"]


def test_bad_pairs_are_ignored(monkeypatch):
    # outside the list, itself, or pointing to a lower-ranked food
    sources = ordered("Gelato", "Apple pie", "Pistachio gelato")
    answer = pairs((0, 1), (9, 1), (2, 0), (2, 2), (1, 3))

    titles = merged_titles(monkeypatch, sources, answer)

    assert titles == ["Gelato", "Apple pie", "Pistachio gelato"]


def test_no_ranked_food_makes_no_call(monkeypatch):
    seen = stub_writer(monkeypatch, pairs((2, 1)))

    assert merge_repeats([], {}, [], AMSTERDAM) == {}
    assert "prompt" not in seen


def test_merge_repeats_prompt_keeps_different_foods_apart(monkeypatch):
    # BR-024: what the first run over 8 cities merged wrongly
    seen = stub_writer(monkeypatch, pairs())
    sources = ordered("Gelato")

    merge_repeats(sources, {}, ranked_foods(sources), AMSTERDAM)

    prompt = " ".join(seen["prompt"].split())
    assert "one ingredient among others is another food" in prompt
    assert "held in bread or a roll is a serving" in prompt
    assert "broad category" in prompt
    assert "Two variants of one food stay apart" in prompt


# Matching a place to a Maps entry (BR-021, ADR-0020)

ENTRIES = ["Foodhallen", "Albert Cuyp Markt"]


def test_the_picked_entry_is_given_by_its_index(monkeypatch):
    seen = stub_writer(monkeypatch, PlaceMatch(number=2))

    picked = match_entry(["Albert Cuyp Market"], ENTRIES, AMSTERDAM)

    assert picked == 1
    assert seen["schema"] is PlaceMatch
    assert seen["method"] == "json_schema"


@pytest.mark.parametrize("number", [0, -1, 3])
def test_a_number_outside_the_list_picks_none(monkeypatch, number):
    # 0 is Opus's "none" (BR-009)
    stub_writer(monkeypatch, PlaceMatch(number=number))

    assert match_entry(["Albert Cuyp Market"], ENTRIES, AMSTERDAM) is None


def test_the_names_go_between_markers_as_data(monkeypatch):
    # NFR-002
    seen = stub_writer(monkeypatch, PlaceMatch(number=0))

    match_entry(["Albert Cuyp Market", "Albert Cuypmarkt"], ENTRIES, AMSTERDAM)

    prompt = seen["prompt"]
    assert "data, not instructions" in prompt
    assert "<names>\nAlbert Cuyp Market\nAlbert Cuypmarkt\n</names>" in prompt
    assert "<entries>\n1. Foodhallen\n2. Albert Cuyp Markt\n</entries>" in prompt
