from city_explorer.extract import ExtractedItem
from city_explorer.rank import Source, rank_items


def item(name, position=None, description=""):
    return ExtractedItem(
        english_name=name, local_name=name, position=position, description=description
    )


def ranked(*names):
    """A source's list in order: positions 1, 2, 3, ..."""
    return [item(name, position) for position, name in enumerate(names, start=1)]


def source(url, items, language="English"):
    return Source(url=url, language=language, items=items)


def titles(items):
    return [i.title for i in items]


def test_most_sources_agreeing_wins():
    # AC-006, first case
    sources = [
        source("https://s1.com/a", ranked("A", "B")),
        source("https://s2.com/a", ranked("A", "B")),
        source("https://s3.com/a", ranked("B", "A")),
    ]

    assert titles(rank_items(sources, limit=10)) == ["A", "B"]


def test_a_source_that_leaves_an_item_out_adds_nothing_to_it():
    # AC-006, second case
    sources = [
        source("https://s1.com/a", ranked("A", "B")),
        source("https://s2.com/a", ranked("B")),
        source("https://s3.com/a", ranked("C", "B")),
    ]

    assert titles(rank_items(sources, limit=10))[:2] == ["B", "A"]


def test_same_website_in_two_languages_counts_once_with_its_english_page():
    # AC-019: if S1 counted twice, A and B would tie.
    sources = [
        source("https://s1.com/en", ranked("A", "B")),
        source("https://www.s1.com/nl", ranked("A", "B"), language="Dutch"),
        source("https://s2.com/a", ranked("B", "A")),
        source("https://s3.com/a", ranked("B", "A"), language="Dutch"),
    ]

    assert titles(rank_items(sources, limit=10)) == ["B", "A"]


def test_unordered_list_ranks_its_items_equally():
    # 3 items with no order each get rank (3 + 1) / 2 = 2.
    sources = [
        source("https://s1.com/a", [item("A"), item("B"), item("C")]),
        source("https://s2.com/a", ranked("C")),
    ]

    result = titles(rank_items(sources, limit=10))

    assert result[0] == "C"  # 1/62 + 1/61 beats 1/62
    assert result[1:] == ["A", "B"]  # equal score and sources: by name


def test_list_with_some_positions_missing_counts_as_unordered():
    sources = [source("https://s1.com/a", [item("B", 1), item("A")])]

    assert titles(rank_items(sources, limit=10)) == ["A", "B"]


def test_positions_are_sorted_so_countdown_lists_work():
    sources = [source("https://s1.com/a", [item("C", 3), item("B", 2), item("A", 1)])]

    assert titles(rank_items(sources, limit=10)) == ["A", "B", "C"]


def test_equal_scores_break_by_name():
    # C and D both score 1/61, from one source each.
    sources = [
        source("https://s1.com/a", ranked("D")),
        source("https://s2.com/a", ranked("C")),
    ]

    assert titles(rank_items(sources, limit=10)) == ["C", "D"]


def test_equal_scores_break_by_number_of_sources_first():
    # A: rank 1 in one source = 1/61.
    # B: rank 62 in two sources = 2/122 = 1/61, the same score.
    filler = [f"Z{n:03}" for n in range(61)]
    sources = [
        source("https://s1.com/a", ranked("A")),
        source("https://s2.com/a", ranked(*filler, "B")),
        source("https://s3.com/a", ranked(*filler, "B")),
    ]

    result = titles(rank_items(sources, limit=200))

    assert result.index("B") < result.index("A")


def test_names_match_ignoring_case_accents_and_punctuation():
    sources = [
        source("https://s1.com/a", ranked("Musée d'Orsay", "B")),
        source("https://s2.com/a", ranked("musee dorsay")),
    ]

    result = rank_items(sources, limit=10)

    assert titles(result) == ["Musée d'Orsay", "B"]


def test_an_item_counts_once_per_source():
    sources = [
        source("https://s1.com/a", ranked("A", "A", "B")),
        source("https://s2.com/a", ranked("B", "A")),
    ]

    # Counting A twice in s1 would put it first.
    assert titles(rank_items(sources, limit=10)) == ["A", "B"]


def test_limit_keeps_the_top_items():
    sources = [source("https://s1.com/a", ranked(*"ABCDEFGHIJKL"))]

    assert titles(rank_items(sources, limit=10)) == list("ABCDEFGHIJ")


def test_description_comes_from_the_source_that_ranks_the_item_highest():
    sources = [
        source("https://s1.com/a", [item("X", 1), item("A", 2, "second place text")]),
        source("https://s2.com/a", [item("A", 1, "first place text")]),
    ]

    result = {i.title: i.description for i in rank_items(sources, limit=10)}

    assert result["A"] == "first place text"


def test_no_sources_gives_no_items():
    assert rank_items([], limit=10) == []
