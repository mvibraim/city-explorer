import pytest

from city_explorer import config


@pytest.mark.parametrize("model", [config.writer_model, config.reader_model])
def test_langchain_knows_the_model(model, monkeypatch):
    # A LangChain that doesn't know a model falls back to 4,096 output tokens
    # without a word, which cuts long answers off (ADR-0018).
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake-key")

    assert model().max_tokens == 128000
