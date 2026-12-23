from city_explorer.food import restaurants_section
from city_explorer.sections import SECTIONS

BY_KEY = {s.key: s for s in SECTIONS}


def test_section_limits():
    # FR-010, FR-011, FR-013 to FR-017, A-039
    limits = {key: BY_KEY[key].limit for key in BY_KEY}
    assert limits == {
        "attractions": 20,
        "food": 16,  # A-058
        "places_to_eat": 10,  # FR-034
        "museums": 10,
        "gifts": 8,  # FR-031
        "sunset_spots": 8,
        "bars": 10,
        "neighborhoods": 6,
        "stadiums": 4,
        "tips": 10,  # FR-018
    }


def test_section_pages():
    # ADR-0007, FR-024: the websites each search reads, at most 15
    pages = {key: BY_KEY[key].pages for key in BY_KEY}
    assert pages == {
        "attractions": 15,
        "food": 10,
        "places_to_eat": 10,
        "museums": 10,
        "gifts": 10,
        "sunset_spots": 10,
        "bars": 10,
        "neighborhoods": 7,
        "stadiums": 7,
        "tips": 10,
    }


def test_every_place_section_has_searches_and_guidance():
    places = ["attractions", "places_to_eat", "museums", "sunset_spots", "bars"]
    for key in [*places, "neighborhoods", "stadiums"]:
        assert BY_KEY[key].queries, key
        assert all("{city}" in query for query in BY_KEY[key].queries), key
        assert BY_KEY[key].guidance, key


def test_section_searches():
    # ADR-0005, ADR-0010: neighborhoods and sunset spots have two searches,
    # attractions three.
    assert BY_KEY["attractions"].queries == (
        "top things to do in {city}",
        "famous landmarks in {city}",
        "unique things {city} is famous for",
    )
    assert BY_KEY["neighborhoods"].queries == (
        "best neighborhoods to explore in {city}",
        "where to stay in {city}",
    )
    assert BY_KEY["sunset_spots"].queries == (
        "best places to watch the sunset in {city}",
        "best rooftop bars and sky bars to watch the sunset in {city}",
    )
    # A-057: food also searches the sweets the city is known for.
    assert BY_KEY["food"].queries == (
        "traditional food to try in {city}",
        "best desserts and sweets to try in {city}",
    )
    for key in ["museums", "bars", "stadiums"]:
        assert len(BY_KEY[key].queries) == 1, key
    assert BY_KEY["tips"].queries == ("practical tips for visiting {city}",)


def test_attractions_guidance_asks_for_what_the_city_is_famous_for():
    # FR-010, A-038: lists of landmarks rarely name what makes a city distinct.
    guidance = BY_KEY["attractions"].guidance
    for phrase in ["famous for", "few other places", "legal there"]:
        assert phrase in guidance, phrase


def test_attractions_guidance_asks_what_makes_an_item_special():
    # BR-015, AC-032: the reader's summary dropped the Red Light District's sex work.
    guidance = BY_KEY["attractions"].guidance
    for phrase in ["what makes the item special to the city", "when the page says so"]:
        assert phrase in guidance, phrase


def test_places_to_eat_come_right_after_food():
    # FR-006, FR-034
    keys = [s.key for s in SECTIONS]
    assert keys[keys.index("food") + 1] == "places_to_eat"
    section = BY_KEY["places_to_eat"]
    assert section.heading == "Places to eat"
    assert section.queries == (
        "best restaurants in {city}",
        "best cafés and breakfast places in {city}",
    )
    assert section.has_places and section.shows_photos and section.drops_traps


def test_places_to_eat_guidance_asks_for_places_not_dishes():
    # FR-034, AC-068
    guidance = BY_KEY["places_to_eat"].guidance.lower()
    for phrase in [
        "restaurants, cafés, bakeries and breakfast places",
        "famous ones included",
        "any kind of food",
        "not dishes, food tours or shops that serve no food",
        "known for",
    ]:
        assert phrase in guidance, phrase


def test_gifts_come_right_after_museums():
    # FR-006, FR-031, A-048
    keys = [s.key for s in SECTIONS]
    assert keys[keys.index("museums") + 1] == "gifts"
    assert BY_KEY["gifts"].heading == "Gifts to buy"
    assert BY_KEY["gifts"].queries == (
        "best souvenirs to buy in {city}",
        "local food and products to bring home from {city}",
    )


def test_gifts_guidance_asks_for_products_to_carry_home():
    # FR-031
    guidance = BY_KEY["gifts"].guidance.lower()
    for phrase in ["carry home", "not shops or markets", "magnets", "name the product"]:
        assert phrase in guidance, phrase


def test_only_gifts_are_never_places():
    # FR-031
    assert [s.key for s in SECTIONS if not s.has_places] == ["gifts"]


def test_only_bars_drops_lgbt_venues():
    # BR-006
    assert [s.key for s in SECTIONS if s.drops_lgbt_venues] == ["bars"]


def test_only_stadiums_merge_tours():
    # BR-013
    assert [s.key for s in SECTIONS if s.merges_tours] == ["stadiums"]


def test_stadiums_guidance_lists_the_tour_as_part_of_the_stadium():
    # BR-013, AC-021
    guidance = BY_KEY["stadiums"].guidance.lower()
    assert "once under its own name" in guidance
    assert "never its tour as a separate item" in guidance
    assert "mention a tour of the stadium in its description" in guidance


def test_stadiums_guidance_keeps_only_stadiums_in_use_in_the_city():
    # FR-017, A-033, AC-022
    guidance = BY_KEY["stadiums"].guidance.lower()
    assert "in the city itself" in guidance
    assert "leave out stadiums in other cities" in guidance
    assert "former or demolished stadiums" in guidance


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


def test_only_food_merges_repeats():
    # BR-024
    assert [s.key for s in SECTIONS if s.merges_repeats] == ["food"]
    assert not restaurants_section("Apple pie").merges_repeats


def test_only_food_searches_photos_with_a_word():
    # FR-029, AC-066: other sections' photo searches don't change
    words = {s.key: s.photo_word for s in SECTIONS if s.photo_word}
    assert words == {"food": "food"}
    assert not restaurants_section("Apple pie").photo_word


def test_every_section_says_what_it_shows():
    # FR-035
    for section in SECTIONS:
        assert section.intro, section.key
    # a dish's restaurants are not a section of the guide
    assert not restaurants_section("Apple pie").intro
