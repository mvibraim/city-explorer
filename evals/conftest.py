"""Evals call the real services with the keys in .env, and spend credits.

Every case runs EVAL_RUNS times (default 3), as test ids ending in [run1],
[run2], ...; the case passes only when every run passes.
"""

import contextlib
import io
import os

import pytest

from city_explorer import config  # noqa: F401  (loads .env)
from city_explorer.city import City
from city_explorer.cli import build_guide

EVAL_RUNS = int(os.environ.get("EVAL_RUNS", "3"))
AMSTERDAM = City(
    name="Amsterdam",
    region="",
    search_name="Amsterdam",
    country="Netherlands",
    language="Dutch",
)

_amsterdam_guides = {}  # eval run -> (guide, terminal output)


def pytest_generate_tests(metafunc):
    metafunc.fixturenames.append("eval_run")
    metafunc.parametrize("eval_run", range(1, EVAL_RUNS + 1), ids=lambda n: f"run{n}")


@pytest.fixture(autouse=True)
def needs_anthropic_key():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        pytest.fail("ANTHROPIC_API_KEY is not set: copy .env.example to .env")


@pytest.fixture
def amsterdam(eval_run):
    """The Amsterdam guide and its terminal output, built once per eval run and
    shared by every Amsterdam case of that run."""
    if not os.environ.get("TAVILY_API_KEY"):
        pytest.fail("TAVILY_API_KEY is not set: add it to .env")
    if eval_run not in _amsterdam_guides:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            guide = build_guide(AMSTERDAM)
        _amsterdam_guides[eval_run] = (guide, output.getvalue())
    return _amsterdam_guides[eval_run]
