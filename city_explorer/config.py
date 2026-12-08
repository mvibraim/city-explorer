"""Settings: API keys from .env, and the two Claude models (ADR-0002).

Model names and effort levels live only here. Claude calls never send a
`temperature`, and structured output always uses `method="json_schema"`.
"""

import os

from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic

load_dotenv()  # puts the API keys from .env into the environment

# Reads web pages: fast and inexpensive for a simple, high-volume task.
READER_MODEL = "claude-haiku-5-5"
READER_EFFORT = "low"

# Makes the judgment and writing calls.
WRITER_MODEL = "claude-opus-5-5"
WRITER_EFFORT = "medium"

# Sections, and a dish's restaurant searches, researched at once (S15). Kept low
# because each section already reads 8 pages at a time; LangChain retries a
# rate-limited call.
RESEARCH_WORKERS = 4


def reader_model() -> ChatAnthropic:
    return ChatAnthropic(model=READER_MODEL, effort=READER_EFFORT)


def writer_model() -> ChatAnthropic:
    return ChatAnthropic(model=WRITER_MODEL, effort=WRITER_EFFORT)


def google_maps_key() -> str:
    """The Google Places API key (ADR-0003)."""
    key = os.environ.get("GOOGLE_MAPS_API_KEY", "")
    if not key:
        raise RuntimeError("GOOGLE_MAPS_API_KEY is not set; add it to .env")
    return key
