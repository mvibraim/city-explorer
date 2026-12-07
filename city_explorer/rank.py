"""Combine the rankings of many sources into one (BR-001, BR-002, BR-011).

Each source adds 1 / (60 + rank) to every item it lists, so items ranked high
by many sources rise, and a source that leaves an item out adds nothing to it.
A list with no order gives each of its n items the middle rank, (n + 1) / 2.
Fractions keep the scores exact, so ties are real ties.
"""

import re
import unicodedata
from dataclasses import dataclass
from fractions import Fraction
from urllib.parse import urlparse

from city_explorer.extract import ExtractedItem
from city_explorer.guide import Item

K = 60  # the usual constant for this method, reciprocal rank fusion


@dataclass
class Source:
    url: str
    language: str  # the language of the search that found this page
    items: list[ExtractedItem]


def website(url: str) -> str:
    """The page's domain, without "www.", such as "tripadvisor.com"."""
    return urlparse(url).netloc.lower().removeprefix("www.")


def normalize(name: str) -> str:
    """Lowercase, no accents or punctuation: "Musée d'Orsay" -> "musee dorsay"."""
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    plain = re.sub(r"[^a-z0-9 ]", "", plain.lower())
    return " ".join(plain.split())


def one_per_website(sources: list[Source]) -> list[Source]:
    """Drop local-language pages from websites also found in English (BR-011)."""
    english = {website(s.url) for s in sources if s.language == "English"}
    return [
        s for s in sources if s.language == "English" or website(s.url) not in english
    ]


def ranks(items: list[ExtractedItem]) -> list[tuple[ExtractedItem, Fraction]]:
    """Each item with its rank in this source's list."""
    if all(item.position is not None for item in items):
        ordered = sorted(items, key=lambda item: item.position)
        return [(item, Fraction(n)) for n, item in enumerate(ordered, start=1)]
    middle = Fraction(len(items) + 1, 2)  # no order: every item ranks the same
    return [(item, middle) for item in items]


def rank_items(sources: list[Source], limit: int) -> list[Item]:
    """The top `limit` items over all sources, most relevant first."""
    score: dict[str, Fraction] = {}
    source_count: dict[str, int] = {}
    best: dict[str, tuple[Fraction, ExtractedItem]] = {}  # highest rank seen

    for source in one_per_website(sources):
        seen = set()
        for item, rank in ranks(source.items):
            key = normalize(item.english_name)
            if not key or key in seen:  # an item counts once per source
                continue
            seen.add(key)
            score[key] = score.get(key, 0) + 1 / (K + rank)
            source_count[key] = source_count.get(key, 0) + 1
            if key not in best or rank < best[key][0]:
                best[key] = (rank, item)

    order = sorted(score, key=lambda key: (-score[key], -source_count[key], key))
    return [
        Item(best[key][1].english_name, best[key][1].description)
        for key in order[:limit]
    ]
