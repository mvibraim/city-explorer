"""LangSmith tracing (ADR-0009). Where a test needs runs, it uses
`tracing_context(enabled="local")`, which builds them without sending them."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from dotenv import dotenv_values
from langsmith import get_current_run_tree, trace, traceable, tracing_context
from langsmith.address import agent_address, resolve_destination
from langsmith.run_helpers import is_traceable_function
from langsmith.run_trees import get_cached_client
from langsmith.utils import get_env_var, get_tracer_project, tracing_is_enabled

from city_explorer import (
    cache,
    cli,
    config,
    extract,
    food,
    names,
    photos,
    places,
    rank,
    research,
    search,
    tips,
)
from city_explorer.city import City
from city_explorer.extract import PageList
from city_explorer.guide import Item, Photo
from city_explorer.search import Page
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


@pytest.mark.parametrize(
    "step",
    [
        research.translate_query,
        search.search_pages,
        extract.read_pages,
        names.group_names,
        names.same_as_shown,
        names.merge_repeats,
        rank.rank_items,
        tips.review_tips,
        places.open_places,
        places.add_google_photos,
        places.text_search,
        places.place_results,
        places.download_photo,
        photos.add_web_photos,
        photos.image_urls,
    ],
    ids=lambda step: step.__name__,
)
def test_each_step_inside_a_section_is_traced(step):
    assert is_traceable_function(step)


def test_only_a_step_answered_from_the_cache_is_marked(monkeypatch, disk_cache):
    monkeypatch.setattr(search, "tavily_pages", lambda query, max_results: [])
    search.search_pages("museums")  # saves the answer

    with tracing_context(enabled="local"), trace("Museums") as section:
        search.search_pages("museums")
        search.search_pages("parks")

    hit, miss = section.child_runs
    assert hit.name == "search_pages"
    assert hit.metadata["cached"] == 1
    assert "cached" not in miss.metadata


def test_a_steps_cached_pages_are_counted_but_its_haiku_calls_are_not_marked(
    monkeypatch, disk_cache
):
    @traceable
    def haiku(prompt):
        return PageList(items=[])

    class FakeHaiku:
        def with_structured_output(self, schema, method):
            return self

        def batch(self, prompts, config, return_exceptions):
            return [haiku(prompt) for prompt in prompts]

    monkeypatch.setattr(extract, "reader_model", FakeHaiku)
    museums = next(s for s in SECTIONS if s.key == "museums")
    pages = [Page(f"https://{n}.com", f"text {n}") for n in "abc"]
    extract.read_pages(pages[:2], museums, AMSTERDAM)  # saves two reads

    with tracing_context(enabled="local"), trace("Museums") as section:
        extract.read_pages(pages, museums, AMSTERDAM)

    [read] = section.child_runs
    [call] = read.child_runs
    assert read.metadata["cached"] == 2
    assert "cached" not in call.metadata


def test_with_tracing_off_a_saved_answer_loads_as_before(disk_cache):
    cache.save("search", ["museums"], ["an answer"])

    assert cache.load("search", ["museums"]) == ["an answer"]
    assert cache.load("search", ["parks"]) is None


def test_a_photo_in_a_steps_output_is_hidden_before_it_is_sent():
    photo = Photo("data:image/jpeg;base64,AAAA", "Jan", "")

    sent = get_cached_client()._hide_run_outputs({"output": photo})

    assert sent["output"]["data_uri"] == "<image>"
    assert sent["output"]["credit"] == "Jan"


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


def test_env_example_files_traces_under_the_agents_local_environment(monkeypatch):
    # AC-043. `config.py` has loaded the engineer's own .env, so first clear every
    # variable that can name a destination.
    for name in (
        "LANGSMITH_PROJECT",
        "LANGCHAIN_PROJECT",
        "LANGSMITH_SESSION",
        "LANGCHAIN_SESSION",
        "LANGSMITH_AGENT_ID",
        "LANGSMITH_AGENT_ENVIRONMENT",
    ):
        monkeypatch.delenv(name, raising=False)
    example = dotenv_values(Path(__file__).parents[2] / ".env.example")
    for name, value in example.items():
        if name.startswith("LANGSMITH_"):
            monkeypatch.setenv(name, value)
    # LangSmith caches the project apart from the other variables.
    get_env_var.cache_clear()
    get_tracer_project.cache_clear()
    try:
        # A project beside the agent would trace nothing (ADR-0013).
        assert resolve_destination() == (None, agent_address("city-explorer", "local"))
    finally:
        monkeypatch.undo()
        get_env_var.cache_clear()
        get_tracer_project.cache_clear()
