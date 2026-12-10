from city_explorer import city, config
from city_explorer.city import City, CityMatches


class FakeStructuredModel:
    def __init__(self, answer):
        self.answer = answer
        self.prompts = []

    def invoke(self, prompt):
        self.prompts.append(prompt)
        return self.answer


class FakeModel:
    """Stands in for ChatAnthropic: records how structured output is asked for."""

    def __init__(self, answer):
        self.structured = FakeStructuredModel(answer)
        self.calls = []

    def with_structured_output(self, schema, method):
        self.calls.append((schema, method))
        return self.structured


def test_find_cities_asks_opus_with_json_schema_and_returns_the_cities(monkeypatch):
    amsterdam = City(
        name="Amsterdam",
        region="",
        search_name="Amsterdam",
        country="Netherlands",
        language="Dutch",
    )
    model = FakeModel(CityMatches(cities=[amsterdam]))
    monkeypatch.setattr(config, "writer_model", lambda: model)

    assert city.find_cities("Amsterdam") == [amsterdam]
    assert model.calls == [(CityMatches, "json_schema")]
    assert "Amsterdam" in model.structured.prompts[0]


def test_find_cities_returns_an_empty_list_when_nothing_matches(monkeypatch):
    model = FakeModel(CityMatches(cities=[]))
    monkeypatch.setattr(config, "writer_model", lambda: model)

    assert city.find_cities("Zorblaxville") == []


def test_label_shows_the_region_only_when_there_is_one():
    # AC-033: two cities of one name in one country must read differently
    maine = City(
        name="Portland",
        region="Maine",
        search_name="Portland, Maine",
        country="United States",
        language="English",
    )
    amsterdam = City(
        name="Amsterdam",
        region="",
        search_name="Amsterdam",
        country="Netherlands",
        language="Dutch",
    )

    assert maine.label() == "Portland, Maine, United States"
    assert amsterdam.label() == "Amsterdam, Netherlands"


def test_has_namesake_is_true_only_for_a_qualified_search_name():
    # BR-016, BR-018
    amsterdam = City(
        name="Amsterdam",
        region="",
        search_name="Amsterdam",
        country="Netherlands",
        language="Dutch",
    )
    venezuela = City(
        name="Valencia",
        region="",
        search_name="Valencia, Venezuela",
        country="Venezuela",
        language="Spanish",
    )

    assert not amsterdam.has_namesake()
    assert venezuela.has_namesake()


def test_page_is_about_checks_the_region_or_country_only_for_a_namesake():
    # BR-018
    amsterdam = City(
        name="Amsterdam",
        region="",
        search_name="Amsterdam",
        country="Netherlands",
        language="Dutch",
    )
    venezuela = City(
        name="Valencia",
        region="",
        search_name="Valencia, Venezuela",
        country="Venezuela",
        language="Spanish",
    )
    maine = City(
        name="Portland",
        region="Maine",
        search_name="Portland, Maine",
        country="United States",
        language="English",
    )

    assert venezuela.page_is_about("Museums in Valencia, Venezuela")
    assert not venezuela.page_is_about("Museums in Valencia, Spain")
    assert venezuela.page_is_about("VENEZUELA")
    assert not maine.page_is_about("It remained open")  # whole word only
    assert maine.page_is_about("Portland, Maine has lighthouses")
    assert amsterdam.page_is_about("any text at all")
