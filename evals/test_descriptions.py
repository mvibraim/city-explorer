"""Item descriptions are about the item, never about the page they came from
(BR-020, AC-056)."""

from judge import judge_page_mentions
from matching import includes

from city_explorer.city import City
from city_explorer.extract import read_pages
from city_explorer.food import restaurants_section
from city_explorer.search import Page
from city_explorer.sections import SECTIONS

AMSTERDAM = City(
    name="Amsterdam",
    region="",
    search_name="Amsterdam",
    country="Netherlands",
    language="Dutch",
)
MUSEUMS = next(s for s in SECTIONS if s.key == "museums")

RANKING_PAGE = """The best museums in Amsterdam, ranked by our editors

1. Rijksmuseum - It's our top pick, and we recommend booking online in advance.
Rembrandt's Night Watch hangs here, among works of the Dutch Golden Age.
2. Van Gogh Museum - the world's largest collection of Van Gogh's work.
"""

MICHELIN_PAGE = """Where we eat rijsttafel in Amsterdam

1. Restaurant Blauw - our favorite. This Michelin-starred restaurant serves a
rijsttafel of more than a dozen small Indonesian dishes.
"""


def description_of(name, text, section):
    """The line for the judge and the description Haiku read for `name`."""
    [items] = read_pages([Page("https://example.com", text)], section, AMSTERDAM)
    item = next(i for i in items if includes([i.english_name], name))
    line = f"{section.heading} · {item.english_name}: {item.description}"
    print(line)
    return line, item.description


def test_a_page_s_ranking_and_author_stay_out_of_the_description():
    line, description = description_of("Rijksmuseum", RANKING_PAGE, MUSEUMS)

    assert "book" in description.lower(), description  # the advice stays
    mentions = judge_page_mentions([line], AMSTERDAM.name).mentions
    assert mentions == [], mentions


def test_a_fact_a_traveler_can_check_stays_in_the_description():
    section = restaurants_section("Rijsttafel")

    line, description = description_of("Restaurant Blauw", MICHELIN_PAGE, section)

    assert "michelin" in description.lower(), description
    mentions = judge_page_mentions([line], AMSTERDAM.name).mentions
    assert mentions == [], mentions


def test_amsterdam_descriptions_are_about_the_item(amsterdam):
    guide, _ = amsterdam
    # Every description the guide shows, tips included; some items have none.
    lines = [
        f"{s.section.heading} · {item.title}: {item.description}"
        for s in guide.sections
        for item in s.items
        if item.description
    ]

    mentions = judge_page_mentions(lines, guide.city).mentions

    print(f"{len(mentions)} of {len(lines)} descriptions mention their page")
    for m in mentions:
        print(f"- {m.line}\n  {m.reason}")
    # at most 1 per run: the reader's rule is a prompt, so a rare slip may show
    assert len(mentions) <= 1, mentions
