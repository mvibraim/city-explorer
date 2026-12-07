from pathlib import Path

from city_explorer import cli


def test_cli_prints_pdf_location_and_empty_sections(monkeypatch, capsys):
    saved = []

    def fake_write_pdf(guide, folder):
        saved.append(guide)
        return Path("guides/amsterdam-2026-12-07.pdf")

    monkeypatch.setattr(cli, "write_pdf", fake_write_pdf)

    assert cli.main(["Amsterdam"]) == 0

    out = capsys.readouterr().out
    assert saved[0].city == "Amsterdam"
    assert "Guide saved to" in out
    assert "amsterdam-2026-12-07.pdf" in out
    assert "Empty sections:" in out
    assert "- Soccer stadiums" in out
    assert "- Bars, parties, concerts and festivals" in out
