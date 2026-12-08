import json
from datetime import UTC, datetime, timedelta

import pytest

from city_explorer import cache


@pytest.fixture
def disk(disk_cache):
    return disk_cache


def counting(answer):
    """A compute function that counts its calls."""
    calls = []

    def compute():
        calls.append(1)
        return answer

    return compute, calls


def test_a_miss_computes_and_saves_the_answer(disk):
    compute, calls = counting(["a", "b"])

    assert cache.cached("search", ["q", 15], compute) == ["a", "b"]
    assert len(calls) == 1
    [saved] = (disk / "search").glob("*.json")
    assert json.loads(saved.read_text("utf-8"))["answer"] == ["a", "b"]


def test_a_hit_returns_the_saved_answer_without_computing(disk):
    compute, calls = counting(["a"])
    cache.cached("search", ["q", 15], compute)

    assert cache.cached("search", ["q", 15], compute) == ["a"]
    assert len(calls) == 1


def test_an_empty_answer_is_a_hit(disk):
    compute, calls = counting([])
    cache.cached("search", ["q", 15], compute)
    cache.cached("search", ["q", 15], compute)

    assert len(calls) == 1


def test_another_key_or_kind_is_a_miss(disk):
    compute, calls = counting(["a"])
    cache.cached("search", ["q", 15], compute)
    cache.cached("search", ["q", 5], compute)
    cache.cached("images", ["q", 15], compute)

    assert len(calls) == 3


def test_an_answer_older_than_its_expiry_is_computed_again(disk):
    compute, calls = counting(["a"])
    cache.cached("search", ["q", 15], compute, max_age_days=30)
    [saved] = (disk / "search").glob("*.json")
    old = datetime.now(UTC) - timedelta(days=31)
    saved.write_text(json.dumps({"saved": old.isoformat(), "answer": ["old"]}))

    assert cache.cached("search", ["q", 15], compute, max_age_days=30) == ["a"]
    assert len(calls) == 2


def test_an_answer_with_no_expiry_never_expires(disk):
    compute, calls = counting("vertaling")
    cache.cached("translation", ["q", "Dutch"], compute)
    [saved] = (disk / "translation").glob("*.json")
    old = datetime.now(UTC) - timedelta(days=3650)
    saved.write_text(json.dumps({"saved": old.isoformat(), "answer": "oud"}))

    assert cache.cached("translation", ["q", "Dutch"], compute) == "oud"
    assert len(calls) == 1


def test_no_cache_turns_it_off(disk, monkeypatch):
    monkeypatch.setenv("NO_CACHE", "1")
    compute, calls = counting(["a"])
    cache.cached("search", ["q", 15], compute)
    cache.cached("search", ["q", 15], compute)

    assert len(calls) == 2
    assert not list(disk.rglob("*.json"))


def test_an_error_is_never_saved(disk):
    def failing():
        raise RuntimeError("Tavily is down")

    with pytest.raises(RuntimeError):
        cache.cached("search", ["q", 15], failing)

    assert not list(disk.rglob("*"))


def test_writes_leave_no_temporary_file(disk):
    cache.cached("search", ["q", 15], lambda: ["a"])

    assert [p.suffix for p in (disk / "search").iterdir()] == [".json"]


def test_unit_tests_run_with_the_cache_off():
    # tests/conftest.py sets NO_CACHE=1 for every test.
    assert not cache.enabled()
