"""Find which city the traveler means, with one Claude call (FR-002)."""

import re

from langsmith import traceable
from pydantic import BaseModel, Field

from city_explorer import cache
from city_explorer.config import WRITER_EFFORT, WRITER_MODEL, writer_model


class City(BaseModel):
    name: str = Field(description="The city's usual English name, such as 'Amsterdam'.")
    region: str = Field(
        description="The state, province or region, only when another city of this "
        "name is in the same country, such as 'Maine' for Portland, Maine; "
        "otherwise empty."
    )
    search_name: str = Field(
        description="The name to search the web with: the city's name alone when it "
        "is the best-known city of that name, such as 'Amsterdam', or 'Valencia' "
        "for Valencia, Spain; otherwise the name with its region or country, such "
        "as 'Portland, Maine' or 'Valencia, Venezuela'."
    )
    country: str = Field(description="The country's English name.")
    # FR-025, A-043: one language, the one most local travel pages use, because
    # the second search of every section reads pages written in it.
    language: str = Field(
        description="The language most of the city's local travel pages are written "
        "in, named in English, such as 'Dutch' for Amsterdam. 'English' when that "
        "is it."
    )

    def label(self) -> str:
        """Name, region and country, so two cities of one name read differently."""
        parts = [self.name, self.region, self.country]
        return ", ".join(part for part in parts if part)

    def has_namesake(self) -> bool:
        """True when another city of this name is better known, so the search
        name carries a region or country (BR-016). The readers then skip pages
        about that other city, because search ignores the suffix (BR-018)."""
        return self.search_name != self.name

    def page_is_about(self, text: str) -> bool:
        """True when the page may be about this city (BR-018). A city with a
        namesake needs the text to name what its search name adds after the
        name, such as "Venezuela", as a whole word, ignoring case. The best-known
        city of its name accepts every page (BR-016)."""
        if not self.has_namesake():
            return True
        added = self.search_name.removeprefix(self.name).lstrip(", ")
        return re.search(rf"\b{re.escape(added)}\b", text, re.IGNORECASE) is not None


class CityMatches(BaseModel):
    cities: list[City] = Field(description="The matching cities; empty if none.")


PROMPT = """A traveler typed the text between the markers as the city they want to visit.

<typed>
{name}
</typed>

List every city the text could mean that a traveler might visit:
- Include any city or town that travelers visit, however small. Leave out a place
  that shares its name with a better-known city when travelers rarely visit it,
  such as a small town named after a famous city.
- If the text names a country too ("City, Country"), keep only cities in that country.
- Allow small spelling mistakes and other languages' names for the city.
- If the text matches no real city, return an empty list.
"""


@traceable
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
