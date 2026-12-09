"""The run's log file: the terminal's lines, each with its time and thread, and
the full traceback of any failed step (ADR-0009)."""

import logging
from datetime import datetime
from pathlib import Path

from city_explorer.pdf import slugify

LOG_DIR = Path("logs")
LOG_FORMAT = "%(asctime)s %(threadName)s %(levelname)s %(name)s: %(message)s"

# The levels while a log is open; "" is the root logger, which every library's
# messages reach. httpx logs each request's URL at INFO, and a Google photo's URL
# carries the API key, so it and httpcore only log warnings (NFR-006).
LEVELS = {"": logging.INFO, "httpx": logging.WARNING, "httpcore": logging.WARNING}

logger = logging.getLogger("city_explorer")

# What start_log changed, so stop_log can undo it.
handlers: list[logging.Handler] = []
levels_before: dict[str, int] = {}


def say(message: str, error: Exception | None = None) -> None:
    """Show a line in the terminal and log it, with `error`'s traceback if given.

    The terminal keeps a plain `print`, not a logging handler, because the evals
    capture the progress lines by redirecting stdout (AC-017).
    """
    print(message)
    level = logging.ERROR if error else logging.INFO
    logger.log(level, message, exc_info=error)


def start_log(name: str) -> Path:
    """Open a new log file for a run on the city `name` and return its path."""
    LOG_DIR.mkdir(exist_ok=True)
    path = LOG_DIR / f"{datetime.now():%Y-%m-%d-%H%M%S}-{slugify(name)}.log"
    handler = logging.FileHandler(path, encoding="utf-8")
    handler.setLevel(logging.INFO)
    handler.setFormatter(logging.Formatter(LOG_FORMAT))
    logging.getLogger().addHandler(handler)
    handlers.append(handler)
    for logger_name, level in LEVELS.items():
        levels_before[logger_name] = logging.getLogger(logger_name).level
        logging.getLogger(logger_name).setLevel(level)
    return path


def stop_log() -> None:
    """Close the run's log file and put the logging levels back."""
    handler = handlers.pop()
    logging.getLogger().removeHandler(handler)
    handler.close()
    for logger_name, level in levels_before.items():
        logging.getLogger(logger_name).setLevel(level)
