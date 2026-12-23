"""The Amsterdam places to eat are places where a traveler can eat (AC-068)."""

from judge import judge_places_to_eat


def test_amsterdam_places_to_eat_are_places_to_eat(amsterdam):
    guide, _ = amsterdam
    section = next(s for s in guide.sections if s.section.key == "places_to_eat")
    lines = [f"{p.title}: {p.description}" for p in section.items]
    print("\n".join(lines))

    assert 1 <= len(section.items) <= 10
    verdict = judge_places_to_eat(lines, guide.city)
    assert len(verdict.misses) <= 1, verdict.misses  # AC-068
