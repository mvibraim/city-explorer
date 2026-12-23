"""Disk cache for the services' answers (ADR-0006).

Each answer is a JSON file in `.cache/<kind>/<hash of the key>.json`, with the
date it was saved. An answer older than its kind's expiry counts as missing.
An error is never saved, because it raises before anything is written.
`NO_CACHE=1` turns the cache off. Delete `.cache/` to clear it.

Every service call is looked up here first, so this is also where the answers are
counted for the run's summary (NFR-008).
"""

import hashlib
import json
import os
import threading
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path

from langsmith import get_current_run_tree

CACHE_DIR = Path(".cache")

# The service that answers each kind of lookup.
SERVICES = {
    "Claude": (
        "page_reads",
        "cities",
        "name_groups",
        "same_as_shown",
        "food_repeats",
        "place_match",
        "tips_review",
        "overview",
        "translation",
    ),
    "Tavily": ("search", "images", "instagram"),
    "Google": ("places", "place-photos"),
}

# The lookups since `reset_counts`, by (kind, whether the cache answered). The
# sections run in parallel threads, so adding to it needs the lock.
lookups: Counter[tuple[str, bool]] = Counter()
lookups_lock = threading.Lock()


def enabled() -> bool:
    return os.environ.get("NO_CACHE") != "1"


def cached(kind, key, compute, max_age_days=None):
    """The saved answer for `key`, or `compute()`'s answer, saved for next time.
    `key` and the answer must be JSON; `max_age_days=None` means no expiry."""
    answer = load(kind, key, max_age_days)
    if answer is None:
        answer = compute()
        save(kind, key, answer)
    return answer


def file_for(kind, key) -> Path:
    name = hashlib.sha256(json.dumps(key).encode()).hexdigest()
    return CACHE_DIR / kind / f"{name}.json"


def load(kind, key, max_age_days=None):
    """The saved answer for `key`; None when it is missing, older than
    `max_age_days`, or the cache is off. So an answer of None is never kept."""
    answer = read(kind, key, max_age_days)
    hit = answer is not None
    with lookups_lock:
        lookups[kind, hit] += 1
    if hit:
        mark_cached()
    return answer


def read(kind, key, max_age_days):
    """`load`, without counting the lookup or marking the trace."""
    if not enabled():
        return None
    try:
        saved = json.loads(file_for(kind, key).read_text("utf-8"))
        age = datetime.now(UTC) - datetime.fromisoformat(saved["saved"])
        if max_age_days is None or age <= timedelta(days=max_age_days):
            return saved["answer"]
    except OSError, ValueError, KeyError:
        pass  # missing or unreadable: ask the service
    return None


def mark_cached() -> None:
    """Adds 1 to `cached` on the current trace step. An answer from the cache
    makes no call, so without the mark its step would look empty (NFR-004)."""
    run = get_current_run_tree()  # None when tracing is off
    if run:
        run.metadata["cached"] = run.metadata.get("cached", 0) + 1


def counts() -> dict[str, dict[str, int]]:
    """For each service, the answers asked of it and the answers taken from the
    cache. An answer is asked when the cache has none, or is off."""
    return {
        service: {
            "asked": sum(lookups[kind, False] for kind in kinds),
            "cached": sum(lookups[kind, True] for kind in kinds),
        }
        for service, kinds in SERVICES.items()
    }


def reset_counts() -> None:
    lookups.clear()


def save(kind, key, answer) -> None:
    """Saves `answer` for `key`, unless the cache is off."""
    if not enabled():
        return
    path = file_for(kind, key)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Write to a temporary file, then rename, so a half-written file is never
    # read, even when several threads write at once (S15).
    temp = path.with_name(f"{path.stem}.{os.getpid()}.{threading.get_ident()}.tmp")
    saved = {"saved": datetime.now(UTC).isoformat(), "answer": answer}
    temp.write_text(json.dumps(saved), "utf-8")
    os.replace(temp, path)
