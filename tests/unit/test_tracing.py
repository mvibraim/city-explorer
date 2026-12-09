"""LangSmith tracing (ADR-0009). Where a test needs runs, it uses
`tracing_context(enabled="local")`, which builds them without sending them."""

from concurrent.futures import ThreadPoolExecutor

import pytest
from langsmith import get_current_run_tree, tracing_context
from langsmith.run_trees import get_cached_client
from langsmith.utils import get_env_var, tracing_is_enabled

from city_explorer import cli, config, food
from city_explorer.city import City
from city_explorer.guide import Item
from city_explorer.sections import SECTIONS

AMSTERDAM = City(
    name="Amsterdam",
    region="",
    search_name="Amsterdam",
    country="Netherlands",
    language="Dutch",
)


@pytest.fixture
def steps(monkeypatch):
    """Stub the research, and record the trace step each piece of work ran in."""
    seen = {}

    def research(section, city, shown=()):
        seen[section.heading] = get_current_run_tree()
        if section.key == "museums":
            raise RuntimeError("Tavily is down")
        return [Item("Stroopwafel", english_name="Stroopwafel")]

    def photos(city):
        # Not traced itself once stubbed, so this is `build_guide`'s own run.
        seen["build_guide"] = get_current_run_tree()
        return []

    monkeypatch.setattr(cli, "research_section", research)
    monkeypatch.setattr(food, "research_section", research)
    monkeypatch.setattr(cli, "write_overview", lambda city: "")
    monkeypatch.setattr(cli, "city_photos", photos)
    return seen


def test_sections_researched_in_parallel_are_steps_of_the_guides_trace(steps):
    with tracing_context(enabled="local"):
        cli.build_guide(AMSTERDAM)

    guide_run = steps["build_guide"]
    assert guide_run.name == "build_guide"
    for section in SECTIONS:
        if section.key == "food":
            continue  # its dishes' steps are checked below
        run = steps[section.heading]
        assert run.name == section.heading
        assert run.trace_id == guide_run.trace_id
        assert run.parent_run_id == guide_run.id


def test_each_dishs_restaurants_are_a_step_under_food(steps):
    with tracing_context(enabled="local"):
        cli.build_guide(AMSTERDAM)

    restaurants = steps["Food · Stroopwafel"]
    assert restaurants.name == "Food · Stroopwafel"
    assert restaurants.parent_run_id == steps["Food"].id
    assert restaurants.trace_id == steps["build_guide"].trace_id


def test_a_failed_sections_step_holds_its_error(steps):
    with tracing_context(enabled="local"):
        guide = cli.build_guide(AMSTERDAM)

    assert "Tavily is down" in steps["Museums"].error
    assert "Museums (research failed)" in guide.empty_sections()


def test_image_data_never_goes_into_a_trace():
    hidden = config.hide_images(
        {"photos": [{"data_uri": "data:image/jpeg;base64,AAAA", "credit": "Jan"}]}
    )

    assert hidden == {"photos": [{"data_uri": "<image>", "credit": "Jan"}]}


def test_every_run_is_sent_through_the_client_that_hides_images():
    assert get_cached_client()._anonymizer is config.hide_images


def test_tracing_stays_off_in_tests_whatever_env_says(monkeypatch):
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    get_env_var.cache_clear()  # LangSmith reads the environment once
    try:
        assert tracing_is_enabled() is False
        with ThreadPoolExecutor(max_workers=1) as pool:
            assert pool.submit(tracing_is_enabled).result() is False
    finally:
        monkeypatch.undo()
        get_env_var.cache_clear()
