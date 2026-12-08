from city_explorer.sections import SECTIONS

BY_KEY = {s.key: s for s in SECTIONS}


def test_section_limits():
    # FR-010, FR-011, FR-013 to FR-017
    limits = {key: BY_KEY[key].limit for key in BY_KEY}
    assert limits == {
        "attractions": 15,
        "food": 10,
        "museums": 10,
        "sunset_spots": 5,
        "bars": 10,
        "neighborhoods": 6,
        "stadiums": 4,
        "tips": 10,  # FR-018
    }


def test_every_place_section_has_searches_and_guidance():
    places = ["attractions", "museums", "sunset_spots", "bars", "neighborhoods"]
    for key in [*places, "stadiums"]:
        assert BY_KEY[key].queries, key
        assert all("{city}" in query for query in BY_KEY[key].queries), key
        assert BY_KEY[key].guidance, key


def test_section_searches():
    # ADR-0005: attractions and neighborhoods have two searches, the rest one.
    assert BY_KEY["attractions"].queries == (
        "top things to do in {city}",
        "famous landmarks in {city}",
    )
    assert BY_KEY["neighborhoods"].queries == (
        "best neighborhoods to explore in {city}",
        "where to stay in {city}",
    )
    for key in ["food", "museums", "sunset_spots", "bars", "stadiums"]:
        assert len(BY_KEY[key].queries) == 1, key
    assert BY_KEY["tips"].queries == ("practical tips for visiting {city}",)


def test_only_bars_drops_lgbt_venues():
    # BR-006
    assert [s.key for s in SECTIONS if s.drops_lgbt_venues] == ["bars"]


def test_bars_guidance_asks_for_yearly_events_without_dates():
    # FR-015
    guidance = BY_KEY["bars"].guidance.lower()
    assert "every year" in guidance
    assert "without" in guidance and "date" in guidance


def test_only_tips_keep_items_sources_warn_against():
    # BR-005 does not apply to tips: a tip that warns travelers is still a tip.
    assert [s.key for s in SECTIONS if not s.drops_traps] == ["tips"]


def test_tips_guidance_asks_for_city_specific_advice():
    # FR-018, AC-005
    guidance = BY_KEY["tips"].guidance.lower()
    assert "specific to the city" in guidance
    assert "any city" in guidance
    assert "the advice itself" in guidance
    assert "makes sense on its own" in guidance
    assert "the page" in guidance  # never refers to "the page"
    assert "preparing for the trip" in guidance
    assert "tickets to book ahead" in guidance
    assert "good areas to stay" in guidance
