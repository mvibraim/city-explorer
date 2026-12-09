"""Find which city the traveler means, with one Claude call (FR-002)."""

from pydantic import BaseModel, Field

from city_explorer import cache
from city_explorer.config import WRITER_EFFORT, WRITER_MODEL, writer_model


class City(BaseModel):
    name: str = Field(description="The city's usual English name, such as 'Amsterdam'.")
    country: str = Field(description="The country's English name.")
    language: str = Field(
        description="The city's main local language in English, such as 'Dutch'."
    )

    def label(self) -> str:
        return f"{self.name}, {self.country}"


class CityMatches(BaseModel):
    cities: list[City] = Field(description="The matching cities; empty if none.")


PROMPT = """A traveler typed the text between the markers as the city they want to visit.

<typed>
{name}
</typed>

List every city the text could mean that a traveler might visit:
- Include only cities with about 100,000 people or more. Leave out smaller towns
  and villages that share the name.
- If the text names a country too ("City, Country"), keep only cities in that country.
- Allow small spelling mistakes and other languages' names for the city.
- If the text matches no real city, return an empty list.
"""


def find_cities(name: str) -> list[City]:
    """The cities that `name` could mean: none, one, or several to choose from.
    Cached on disk with no expiry, keyed by the prompt, model, effort and
    schema (ADR-0006)."""
    prompt = PROMPT.format(name=name)
    # The schema goes to Claude too, so a changed field description must miss.
    key = [WRITER_MODEL, WRITER_EFFORT, prompt, CityMatches.model_json_schema()]
    answer = cache.cached("cities", key, lambda: ask(prompt))
    return CityMatches.model_validate(answer).cities


def ask(prompt: str) -> dict:
    model = writer_model().with_structured_output(CityMatches, method="json_schema")
    return model.invoke(prompt).model_dump()
