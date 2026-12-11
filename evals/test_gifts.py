"""The Amsterdam gifts are products a traveler can carry home (AC-054)."""

from judge import judge_gifts


def test_amsterdam_gifts_are_products_to_carry_home(amsterdam):
    guide, _ = amsterdam
    gifts = next(s for s in guide.sections if s.section.key == "gifts").items
    lines = [f"{g.title}: {g.description}" for g in gifts]
    print("\n".join(lines))

    assert 1 <= len(gifts) <= 8
    verdict = judge_gifts(lines, guide.city)
    # at most 1 miss per run: judging what counts as a product has gray areas
    assert len(verdict.misses) <= 1, verdict.misses
