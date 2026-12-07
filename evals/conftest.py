"""Evals call the real services with the keys in .env, and spend credits.

Every case runs EVAL_RUNS times (default 3), as test ids ending in [run1],
[run2], ...; the case passes only when every run passes.
"""

import os

import pytest

from city_explorer import config  # noqa: F401  (loads .env)

EVAL_RUNS = int(os.environ.get("EVAL_RUNS", "3"))


def pytest_generate_tests(metafunc):
    metafunc.fixturenames.append("eval_run")
    metafunc.parametrize("eval_run", range(1, EVAL_RUNS + 1), ids=lambda n: f"run{n}")


@pytest.fixture(autouse=True)
def needs_anthropic_key():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        pytest.fail("ANTHROPIC_API_KEY is not set: copy .env.example to .env")
