"""Disk cache for the services' answers (ADR-0006).

Each answer is a JSON file in `.cache/<kind>/<hash of the key>.json`, with the
date it was saved. An answer older than its kind's expiry counts as missing.
An error is never saved, because it raises before anything is written.
`NO_CACHE=1` turns the cache off. Delete `.cache/` to clear it.
"""

import hashlib
import json
import os
import threading
from datetime import UTC, datetime, timedelta
from pathlib import Path

CACHE_DIR = Path(".cache")


def enabled() -> bool:
    return os.environ.get("NO_CACHE") != "1"


def cached(kind, key, compute, max_age_days=None):
    """The saved answer for `key`, or `compute()`'s answer, saved for next time.
    `key` and the answer must be JSON; `max_age_days=None` means no expiry."""
    if not enabled():
        return compute()
    name = hashlib.sha256(json.dumps(key).encode()).hexdigest()
    path = CACHE_DIR / kind / f"{name}.json"
    try:
        saved = json.loads(path.read_text("utf-8"))
        age = datetime.now(UTC) - datetime.fromisoformat(saved["saved"])
        if max_age_days is None or age <= timedelta(days=max_age_days):
            return saved["answer"]
    except OSError, ValueError, KeyError:
        pass  # missing or unreadable: ask the service
    answer = compute()
    path.parent.mkdir(parents=True, exist_ok=True)
    # Write to a temporary file, then rename, so a half-written file is never
    # read, even when several threads write at once (S15).
    temp = path.with_name(f"{name}.{os.getpid()}.{threading.get_ident()}.tmp")
    saved = {"saved": datetime.now(UTC).isoformat(), "answer": answer}
    temp.write_text(json.dumps(saved), "utf-8")
    os.replace(temp, path)
    return answer
