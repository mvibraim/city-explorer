"""Combine the rankings of many sources into one (BR-001 to BR-006, BR-008,
BR-010, BR-011).

Each source adds 1 / (60 + rank) to every item it recommends, so items ranked
high by many sources rise, and a source that leaves an item out adds nothing to
it. A list with no order gives each of its n items the middle rank, (n + 1) / 2.
Fractions keep the scores exact, so ties are real ties.

Names that mean the same item, such as "The Nine Streets" and "De Negen
Straatjes", are grouped first (see names.py), so their mentions count together.

An item is dropped as permanently closed only when two websites say so. An LGBT
venue, where those are dropped, takes one page.
"""

import re
import unicodedata
from dataclasses import dataclass
from fractions import Fraction
from urllib.parse import urlparse

from langsmith import traceable

from city_explorer.extract import ExtractedItem
from city_explorer.guide import Item

K = 60  # the usual constant for this method, reciprocal rank fusion
# BR-008, A-045: one page may be wrong or hostile, and could remove the
# Rijksmuseum, so a second website has to say the place has closed.
CLOSED_WEBSITES = 2


@dataclass
class Source:
    url: str
    language: str  # the language of the search that found this page
    items: list[ExtractedItem]


@dataclass(frozen=True)
class Name:
    """How an item is shown: its English name and its local name."""

    english: str
    local: str

    def title(self) -> str:
        """Both names, as in "The Nine Streets (De Negen Straatjes)", or one
        name when they are the same (BR-010)."""
        if normalize(self.english) == normalize(self.local):
            return self.english
        return f"{self.english} ({self.local})"


def website(url: str) -> str:
    """The page's domain, without "www.", such as "tripadvisor.com"."""
    return urlparse(url).netloc.lower().removeprefix("www.")


def normalize(name: str) -> str:
    """Lowercase, no accents or punctuation, in any script: "Musée d'Orsay" ->
    "musee dorsay", and "浅草寺" stays "浅草寺"."""
    # BR-017: keep the letters and digits of every script. Dropping all but
    # ASCII turned "浅草寺" into "", so such an item was dropped and never
    # matched its Google entry. NFKD splits an accent off its letter, and the
    # accent is the combining mark we drop.
    split = unicodedata.normalize("NFKD", name)
    plain = "".join(c for c in split if not unicodedata.combining(c)).casefold()
    plain = re.sub(r"[^\w\s]|_", "", plain)
    return " ".join(plain.split())


def name_key(item: ExtractedItem) -> str:
    """The item's two names, normalized: what names.py groups."""
    return f"{normalize(item.english_name)} / {normalize(item.local_name)}"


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


@traceable
def rank_items(
    sources: list[Source],
    limit: int | None,
    groups: dict[str, Name] | None = None,
    drop_lgbt_venues: bool = False,
    drop_traps: bool = True,
    merge_tours: bool = False,
) -> list[Item]:
    """The top `limit` items over all sources (all with None), most relevant first.

    `groups` maps an item's name_key to the name of the group it belongs to.
    An item missing from it is grouped by its English name alone.
    An item is dropped when pages of CLOSED_WEBSITES different websites say it
    has permanently closed (BR-008).
    With `drop_lgbt_venues`, an item any source marks as an LGBT venue is
    dropped (BR-006, bars only). Without `drop_traps`, a warning counts as a
    recommendation, as for practical tips (BR-005 skipped).
    With `merge_tours` (BR-013, stadiums only), a group's description is the
    highest-ranked one that mentions a tour, if any, and the group is a place
    when any of its mentions is, so a stadium keeps its Maps link and photo.
    """
    groups = groups or {}
    score: dict[str, Fraction] = {}
    recommended: dict[str, int] = {}  # number of sources recommending each item
    warned: dict[str, int] = {}  # number of sources warning against it
    closed: dict[str, set[str]] = {}  # websites saying each item has closed
    dropped: set[str] = set()  # LGBT venues, only when asked: one page is enough
    best: dict[str, tuple[Fraction, ExtractedItem, Name]] = {}  # highest rank seen
    tour: dict[str, tuple[Fraction, ExtractedItem]] = {}  # merge_tours only
    places: set[str] = set()  # merge_tours only

    def warns(item: ExtractedItem) -> bool:
        return drop_traps and item.warns_against

    def name_of(item: ExtractedItem) -> Name:
        default = Name(item.english_name, item.local_name)
        return groups.get(name_key(item), default)

    for source in one_per_website(sources):
        # An item counts once per source, as a recommendation or a warning.
        seen = set()
        for item in source.items:
            key = normalize(name_of(item).english)
            if item.permanently_closed:
                # A set, so a website with several such pages counts once (BR-011).
                closed.setdefault(key, set()).add(website(source.url))
            if drop_lgbt_venues and item.lgbt_venue:
                dropped.add(key)
            if key and key not in seen and warns(item):
                seen.add(key)
                warned[key] = warned.get(key, 0) + 1

        recommendations = [item for item in source.items if not warns(item)]
        for item, rank in ranks(recommendations):
            name = name_of(item)
            key = normalize(name.english)
            if key and merge_tours:
                # Every mention counts here, even a source's second name for
                # the group, such as the stadium and then its tour.
                if item.is_place:
                    places.add(key)
                if mentions_tour(item) and (key not in tour or rank < tour[key][0]):
                    tour[key] = (rank, item)
            if not key or key in seen:
                continue
            seen.add(key)
            score[key] = score.get(key, 0) + 1 / (K + rank)
            recommended[key] = recommended.get(key, 0) + 1
            if key not in best or rank < best[key][0]:
                best[key] = (rank, item, name)

    kept = [
        key
        for key in score
        if key not in dropped  # BR-006
        and len(closed.get(key, ())) < CLOSED_WEBSITES  # BR-008
        and warned.get(key, 0) <= recommended[key]  # BR-005
    ]
    order = sorted(kept, key=lambda key: (-score[key], -recommended[key], key))
    items = []
    for key in order[:limit]:
        _, item, name = best[key]  # the source that ranks the item highest
        description = tour[key][1].description if key in tour else item.description
        items.append(
            Item(
                name.title(),
                description,
                name.english,
                local_name=name.local,
                is_place=item.is_place or key in places,
            )
        )
    return items


def mentions_tour(item: ExtractedItem) -> bool:
    """Whether the description mentions a tour; "tourist" doesn't count."""
    return re.search(r"\btours?\b", item.description, re.IGNORECASE) is not None
