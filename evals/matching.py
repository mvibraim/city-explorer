"""Find an expected item among a section's titles, the way a person would.

Names match case-insensitively, ignoring accents and punctuation, and an item
matches when its name or one of its aliases appears in a title as whole words,
so "Rijksmuseum" matches "Rijksmuseum Amsterdam".
"""

from city_explorer.rank import normalize


def includes(titles: list[str], name: str, aliases: tuple[str, ...] = ()) -> bool:
    wanted = [f" {normalize(n)} " for n in (name, *aliases)]
    return any(w in f" {normalize(title)} " for title in titles for w in wanted)


def section_titles(guide, key: str) -> list[str]:
    """The titles of one section's items, in order."""
    part = next(p for p in guide.sections if p.section.key == key)
    return [item.title for item in part.items]


def missing(titles: list[str], expected: dict[str, tuple[str, ...]]) -> list[str]:
    """The expected names (each with its aliases) that no title matches."""
    return [
        name
        for name, aliases in expected.items()
        if not includes(titles, name, aliases)
    ]
