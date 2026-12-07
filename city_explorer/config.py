"""Settings: API keys from .env, and the two Claude models (ADR-0002).

Model names and effort levels live only here. Claude calls never send a
`temperature`, and structured output always uses `method="json_schema"`.
"""

from dotenv import load_dotenv
from langchain_anthropic import ChatAnthropic

load_dotenv()  # puts ANTHROPIC_API_KEY from .env into the environment

# Reads web pages: fast and inexpensive for a simple, high-volume task.
READER_MODEL = "claude-haiku-5-5"
READER_EFFORT = "low"

# Makes the judgment and writing calls.
WRITER_MODEL = "claude-opus-5-5"
WRITER_EFFORT = "medium"


def reader_model() -> ChatAnthropic:
    return ChatAnthropic(model=READER_MODEL, effort=READER_EFFORT)


def writer_model() -> ChatAnthropic:
    return ChatAnthropic(model=WRITER_MODEL, effort=WRITER_EFFORT)
