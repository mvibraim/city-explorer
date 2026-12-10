"""The run's log file (NFR-007, AC-030)."""

import logging

import httpx
import pytest

from city_explorer import cli, photos, places
from city_explorer.city import City
from city_explorer.guide import Item
from city_explorer.log import say, start_log, stop_log

AMSTERDAM = City(
    name="Amsterdam",
    region="",
    search_name="Amsterdam",
    country="Netherlands",
    language="Dutch",
)


def fail(*args, **kwargs):
    raise ValueError("boom")


def test_say_prints_the_line_and_logs_it(capsys, caplog):
    caplog.set_level(logging.INFO)

    say("Museums · English · 3 websites read")

    assert capsys.readouterr().out == "Museums · English · 3 websites read\n"
    (record,) = caplog.records
    assert record.getMessage() == "Museums · English · 3 websites read"
    assert record.levelno == logging.INFO
    assert record.exc_info is None


def test_say_with_an_error_logs_its_traceback(capsys, caplog):
    try:
        fail()
    except ValueError as error:
        say("Museums · research failed: boom", error)

    assert capsys.readouterr().out == "Museums · research failed: boom\n"
    (record,) = caplog.records
    assert record.levelno == logging.ERROR
    assert "in fail" in caplog.text  # where it was raised
    assert "ValueError: boom" in caplog.text


@pytest.fixture
def stubbed_run(monkeypatch, tmp_path):
    """`main` with the services stubbed, writing its files under tmp_path."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cli, "find_cities", lambda name: [AMSTERDAM])
    monkeypatch.setattr(cli, "research_section", lambda section, city, shown=None: [])
    monkeypatch.setattr(cli, "research_food", lambda section, city: [])
    monkeypatch.setattr(cli, "write_overview", lambda city: "About Amsterdam.")
    monkeypatch.setattr(cli, "city_photos", lambda city: [])
    monkeypatch.setattr(cli, "write_pdf", lambda guide, folder: folder / "a.pdf")
    return tmp_path


def read_log(folder):
    (path,) = (folder / "logs").glob("*.log")
    return path.read_text(encoding="utf-8")


def test_a_failed_section_leaves_its_traceback_in_the_log(
    monkeypatch, capsys, stubbed_run
):
    # AC-030: the terminal shows one line; the log file has the whole traceback.
    def research_section(section, city, shown=None):
        if shown:
            shown()
        if section.key == "museums":
            fail()
        say(f"{section.heading} · 3 websites read")
        return []

    monkeypatch.setattr(cli, "research_section", research_section)

    assert cli.main(["Amsterdam"]) == 0

    captured = capsys.readouterr()
    assert "Museums · research failed: boom\n" in captured.out
    assert "Traceback" not in captured.out + captured.err
    log = read_log(stubbed_run)
    assert "Sunset spots · 3 websites read" in log
    failed = log[log.index("Museums · research failed: boom") :]
    assert failed.splitlines()[1] == "Traceback (most recent call last):"
    assert "ValueError: boom" in failed


def test_each_line_has_its_time_and_thread(stubbed_run):
    assert cli.main(["Amsterdam"]) == 0

    line = next(
        line for line in read_log(stubbed_run).splitlines() if "Guide for" in line
    )
    day, time, thread, level, name = line.split()[:5]
    assert len(day) == 10 and time.count(":") == 2
    assert (thread, level, name) == ("MainThread", "INFO", "city_explorer:")


def test_the_log_is_named_after_the_city_as_typed(stubbed_run, capsys):
    assert cli.main([" São Paulo "]) == 0

    (path,) = (stubbed_run / "logs").glob("*.log")
    assert path.name.endswith("-sao-paulo.log")
    assert capsys.readouterr().out.splitlines()[-1] == f"Log saved to {path.resolve()}"


@pytest.mark.parametrize("step", ["write_overview", "city_photos"])
def test_a_failed_overview_or_city_photos_leaves_its_traceback(
    monkeypatch, stubbed_run, step
):
    monkeypatch.setattr(cli, step, fail)

    assert cli.main(["Amsterdam"]) == 0

    assert "ValueError: boom" in read_log(stubbed_run)


def test_a_run_that_crashes_leaves_its_traceback_in_the_log(
    monkeypatch, capsys, stubbed_run
):
    monkeypatch.setattr(cli, "write_pdf", fail)

    with pytest.raises(ValueError):
        cli.main(["Amsterdam"])

    assert "ValueError: boom" in read_log(stubbed_run)
    assert "Log saved to" in capsys.readouterr().out


def test_a_city_not_found_is_logged(monkeypatch, stubbed_run):
    monkeypatch.setattr(cli, "find_cities", lambda name: [])

    assert cli.main(["Nowhere"]) == 1

    assert 'No city found for "Nowhere"' in read_log(stubbed_run)


def test_request_lines_stay_out_of_the_log(monkeypatch, tmp_path):
    # NFR-006: httpx logs each URL at INFO, and a photo's URL carries the key.
    monkeypatch.chdir(tmp_path)
    path = start_log("Amsterdam")
    ok = httpx.MockTransport(lambda request: httpx.Response(200))
    httpx.Client(transport=ok).get("https://example.com/photo?key=secret-key")
    logging.getLogger("httpcore.http11").info("secret-key")
    logging.getLogger("anthropic").info("Retrying request")
    stop_log()

    log = path.read_text(encoding="utf-8")
    assert "secret-key" not in log
    assert "Retrying request" in log  # the other libraries' messages do arrive


def test_stop_log_closes_the_file_and_restores_the_levels(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    loggers = [logging.getLogger(name) for name in ("", "httpx", "httpcore")]
    levels = [logger.level for logger in loggers]
    handlers = list(loggers[0].handlers)

    path = start_log("Amsterdam")
    stop_log()
    say("after the run")

    assert [logger.level for logger in loggers] == levels
    assert loggers[0].handlers == handlers
    assert "after the run" not in path.read_text(encoding="utf-8")


def test_a_failed_photo_search_logs_its_traceback(monkeypatch, caplog):
    monkeypatch.setattr(photos, "web_photos", fail)

    photos.add_web_photos(
        [Item("Dam Square", "", english_name="Dam Square")], AMSTERDAM
    )

    assert "ValueError: boom" in caplog.text


@pytest.mark.parametrize(
    "lookup, is_place", [("open_places", True), ("add_google_photos", False)]
)
def test_a_failed_google_lookup_logs_its_traceback(
    monkeypatch, caplog, lookup, is_place
):
    def unreachable(*args, **kwargs):
        raise httpx.ConnectError("no network")

    monkeypatch.setattr(places, "find_place", unreachable)
    monkeypatch.setattr(places, "city_place", unreachable)
    item = Item("Rijksmuseum", "", english_name="Rijksmuseum", is_place=is_place)

    if lookup == "open_places":
        places.open_places([item], AMSTERDAM, limit=1)
    else:
        places.add_google_photos([item], AMSTERDAM)

    assert "httpx.ConnectError: no network" in caplog.text
