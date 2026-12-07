from city_explorer import city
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
    amsterdam = City(name="Amsterdam", country="Netherlands", language="Dutch")
    model = FakeModel(CityMatches(cities=[amsterdam]))
    monkeypatch.setattr(city, "writer_model", lambda: model)

    assert city.find_cities("Amsterdam") == [amsterdam]
    assert model.calls == [(CityMatches, "json_schema")]
    assert "Amsterdam" in model.structured.prompts[0]


def test_find_cities_returns_an_empty_list_when_nothing_matches(monkeypatch):
    model = FakeModel(CityMatches(cities=[]))
    monkeypatch.setattr(city, "writer_model", lambda: model)

    assert city.find_cities("Zorblaxville") == []
