"""The overview and practical tips with the real Claude models and Tavily (S07).
The tips go to `review_tips`, the same reviewer that filters them, and Opus
judges the overview. The engineer still judges AC-018 and reads the tips at
audit."""

from judge import judge_overview

from city_explorer.city import City
from city_explorer.tips import is_weak, review_tips, weak_tips

AMSTERDAM = City(
    name="Amsterdam",
    region="",
    search_name="Amsterdam",
    country="Netherlands",
    language="Dutch",
)

# Fixed tips, most relevant first: 1 fits any city, 2 makes no sense without
# its name, 4 repeats 3 in other words. 3 and 5 are good Amsterdam tips.
FIXED_TIPS = [
    "Watch for pickpockets in busy places.",
    "Consider this card for 1 to 5 days; it pays off if you visit museums.",
    "Don't walk in the red cycle lanes: cyclists have right of way.",
    "Stay off the red-paved bike paths, because bikes expect you to keep clear.",
    "Book Anne Frank House tickets online weeks ahead; none are sold at the door.",
]


CYCLE_LANES = FIXED_TIPS[2]
ANNE_FRANK = FIXED_TIPS[4]


def test_weak_tips_finds_the_generic_unclear_and_repeated_tips():
    # FR-018, AC-005
    assert weak_tips(FIXED_TIPS, AMSTERDAM) == [1, 2, 4]


def test_weak_tips_finds_a_blurb_with_nothing_to_act_on():
    # FR-018, AC-005: a recommendation alone isn't practical
    blurb = (
        "A boat tour through Amsterdam's canals is recommended as a way to see "
        "the city from the water."
    )
    assert weak_tips([CYCLE_LANES, ANNE_FRANK, blurb], AMSTERDAM) == [3]


def test_weak_tips_finds_a_tip_that_says_to_learn_the_rules():
    # FR-018, AC-005: telling the reader to learn the rules isn't practical
    learn = (
        "Amsterdam enforces strict rules on alcohol, drugs and public behavior, "
        "and cannabis is tolerated only in certain places, so learn what is "
        "allowed before you use anything."
    )
    assert weak_tips([CYCLE_LANES, ANNE_FRANK, learn], AMSTERDAM) == [3]


def test_weak_tips_finds_general_advice_and_vague_advice():
    # FR-018, AC-005: the third diagnostic run's tips, word for word. Naming
    # local restaurants doesn't make general advice specific, and "plan ahead"
    # is no concrete step.
    restaurants = (
        "Amsterdam is busy, and many people dine out on weekdays, so reserve a "
        "table in advance at popular restaurants such as Bello Gio's aan de "
        "rivier or Venster 33."
    )
    kings_day = (
        "King's Day is the busiest day of the year in Amsterdam, with large "
        "crowds from home and abroad, so expect heavy crowds and plan ahead."
    )
    tips = [CYCLE_LANES, ANNE_FRANK, restaurants, kings_day]
    assert weak_tips(tips, AMSTERDAM) == [3, 4]


def test_weak_tips_keeps_tips_for_preparing_the_trip():
    # FR-018, AC-005: booking ahead and choosing where to stay are practical
    hotel = (
        "Book a hotel in the Jordaan or De Pijp: both are a short tram ride from "
        "the center and quieter at night than the streets around Centraal Station."
    )
    tips = [CYCLE_LANES, ANNE_FRANK, hotel]
    assert weak_tips(tips, AMSTERDAM) == []


def section_items(guide, key):
    return next(p for p in guide.sections if p.section.key == key).items


def test_amsterdam_tips_are_practical_specific_and_varied(amsterdam):
    # AC-005, FR-018, AC-002 (tips limit)
    guide, _ = amsterdam
    tips = [item.description for item in section_items(guide, "tips")]
    assert 0 < len(tips) <= 10

    review = review_tips(tips, AMSTERDAM)

    # practical, specific, clear on its own, and no repeat of another tip;
    # one miss per run is allowed (A-028)
    failed = [v for v in review.tips if is_weak(v)]
    assert len(failed) <= 1, (tips, failed)
    assert len(review.kinds) >= 3, (tips, review.kinds)


def test_amsterdam_overview_is_short_and_compelling(amsterdam):
    # NFR-001, FR-005
    guide, output = amsterdam
    assert 'Overview · English · "' in output
    assert guide.overview
    assert len(guide.overview.split()) <= 150, guide.overview

    verdict = judge_overview(guide.overview, "Amsterdam")

    assert verdict.concise and verdict.compelling, (guide.overview, verdict.reason)
