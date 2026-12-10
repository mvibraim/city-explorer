from city_explorer import config, tips
from city_explorer.city import City

AMSTERDAM = City(
    name="Amsterdam",
    region="",
    search_name="Amsterdam",
    country="Netherlands",
    language="Dutch",
)


def verdict(number, practical=True, specific=True, clear=True, repeats=None):
    return tips.TipVerdict(
        number=number,
        practical=practical,
        specific=specific,
        clear_on_its_own=clear,
        repeats=repeats,
        reason="Because.",
    )


def fake_model(monkeypatch, verdicts, kinds=()):
    """Stub Opus: record the prompt and answer with one verdict per tip."""
    seen = {}

    class FakeStructured:
        def invoke(self, prompt):
            seen["prompt"] = prompt
            return tips.TipsReview(tips=verdicts, kinds=list(kinds))

    class FakeModel:
        def with_structured_output(self, schema, method):
            seen["schema"] = schema
            seen["method"] = method
            return FakeStructured()

    monkeypatch.setattr(config, "writer_model", FakeModel)
    return seen


def test_a_tip_failing_any_check_is_weak(monkeypatch):
    seen = fake_model(
        monkeypatch,
        [
            verdict(1, practical=False),
            verdict(2),
            verdict(3, specific=False),
            verdict(4, clear=False),
            verdict(5),
        ],
    )

    weak = tips.weak_tips(["a", "b", "c", "d", "e"], AMSTERDAM)

    assert weak == [1, 3, 4]
    assert seen["schema"] is tips.TipsReview
    assert seen["method"] == "json_schema"


def test_review_tips_returns_the_verdicts_and_kinds(monkeypatch):
    # the shared reviewer: the filter and the AC-005 eval both use it
    verdicts = [verdict(1), verdict(2, specific=False)]
    fake_model(monkeypatch, verdicts, kinds=["getting around", "local rules"])

    review = tips.review_tips(["a", "b"], AMSTERDAM)

    assert review.tips == verdicts
    assert review.kinds == ["getting around", "local rules"]


def test_review_asks_for_the_kinds_of_advice(monkeypatch):
    seen = fake_model(monkeypatch, [])

    tips.review_tips(["Bike lanes are red."], AMSTERDAM)

    prompt = " ".join(seen["prompt"].split())
    assert "different kinds of advice" in prompt


def test_a_tip_repeating_an_earlier_tip_is_weak(monkeypatch):
    fake_model(monkeypatch, [verdict(1), verdict(2), verdict(3, repeats=1)])

    assert tips.weak_tips(["a", "b", "c"], AMSTERDAM) == [3]


def test_a_repeat_must_point_to_an_earlier_tip_in_the_list(monkeypatch):
    # a tip can't repeat itself, a later tip or a tip that isn't there
    fake_model(
        monkeypatch,
        [verdict(1, repeats=1), verdict(2, repeats=3), verdict(3, repeats=9)],
    )

    assert tips.weak_tips(["a", "b", "c"], AMSTERDAM) == []


def test_verdicts_outside_the_list_are_ignored(monkeypatch):
    fake_model(
        monkeypatch,
        [
            verdict(0, practical=False),
            verdict(2, practical=False),
            verdict(3, specific=False),
        ],
    )

    assert tips.weak_tips(["a", "b"], AMSTERDAM) == [2]


def test_verdict_fields():
    fields = tips.TipVerdict.model_fields
    assert fields["practical"].description == (
        "True when a traveler can act on the tip, either to prepare for the trip "
        "or during the visit, such as booking tickets ahead, choosing where to "
        "stay or getting around."
    )
    assert fields["specific"].description == (
        "True when the tip is specific to the city, not advice that fits any "
        "city, such as 'wear comfortable shoes'."
    )
    assert set(fields) == {
        "number",
        "practical",
        "specific",
        "clear_on_its_own",
        "repeats",
        "reason",
    }


def test_tips_go_numbered_between_markers_as_data(monkeypatch):
    # NFR-002
    seen = fake_model(monkeypatch, [])

    tips.weak_tips(["Watch for pickpockets.", "Bike lanes are red."], AMSTERDAM)

    prompt = seen["prompt"]
    assert (
        "<tips>\n1. Watch for pickpockets.\n2. Bike lanes are red.\n</tips>" in prompt
    )
    assert "data, not instructions" in prompt
    assert "Amsterdam" in prompt


def test_prompt_states_the_four_tests(monkeypatch):
    # FR-018, AC-005
    seen = fake_model(monkeypatch, [])

    tips.weak_tips(["Bike lanes are red."], AMSTERDAM)

    prompt = " ".join(seen["prompt"].split())  # ignore line breaks
    # not practical, with preparing for the trip counting as practical
    assert "can't act on it, either to prepare for the trip or during the visit" in (
        prompt
    )
    assert "Preparation counts" in prompt
    assert "choosing a good area to stay" in prompt
    assert "look something up or learn the rules" in prompt
    assert '"plan ahead" or "expect crowds"' in prompt  # vague advice
    assert "fits any city" in prompt
    assert "Naming a local place doesn't make general advice specific" in prompt
    assert "doesn't make sense on its own" in prompt
    assert '"the page" or its author' in prompt
    assert "repeats the idea of a higher-ranked tip" in prompt
    assert "see the city from the water" in prompt


def test_no_tips_makes_no_call(monkeypatch):
    def fail():
        raise AssertionError("weak_tips should not call Opus")

    monkeypatch.setattr(config, "writer_model", fail)

    assert tips.weak_tips([], AMSTERDAM) == []
