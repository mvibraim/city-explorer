"""Settings: API keys from .env, and the two Claude models (ADR-0002).

Model names and effort levels live only here. Claude calls never send a
`temperature`, and structured output always uses `method="json_schema"`.
"""

import os

import langsmith
from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic
from langsmith.anonymizer import create_anonymizer

load_dotenv()  # puts the API keys from .env into the environment

# Photos travel as base64 data URIs, about 52 MB per guide, so they are cut out
# of everything sent to LangSmith (NFR-006).
hide_images = create_anonymizer(
    [{"pattern": r"data:image/[^\s\"']+", "replace": "<image>"}]
)
# One client for every trace, LangChain's included (ADR-0009). It sends nothing
# unless .env turns tracing on, and needs no LangSmith key until then.
langsmith.configure(client=langsmith.Client(anonymizer=hide_images))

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
