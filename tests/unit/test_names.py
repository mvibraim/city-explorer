from city_explorer import config
from city_explorer.city import City
from city_explorer.extract import ExtractedItem
from city_explorer.names import (
    NameGroup,
    NameGroups,
    Repeats,
    group_names,
    same_as_shown,
)
from city_explorer.rank import Name, Source, name_key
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
