from datetime import date

from pypdf import PdfReader

from city_explorer import cli
from city_explorer.city import City

HEADINGS = [
    "Touristic attractions",
    "Food",
    "Museums",
    "Sunset spots",
    "Bars, parties, concerts and festivals",
    "Neighborhoods",
    "Soccer stadiums",
    "Practical tips",
]


def test_cli_writes_the_guide_pdf(tmp_path, monkeypatch, capsys):
    # Claude is stubbed; the PDF is really printed with Chromium.
    amsterdam = City(name="Amsterdam", country="Netherlands", language="Dutch")
    monkeypatch.setattr(cli, "find_cities", lambda name: [amsterdam])
    monkeypatch.chdir(tmp_path)

    assert cli.main(["amsterdam"]) == 0

    out = capsys.readouterr().out
    today = date.today()
    pdf = tmp_path / "guides" / f"amsterdam-{today.isoformat()}.pdf"
    assert pdf.exists()
    assert pdf.name in out
    assert "- Soccer stadiums" in out

    text = "\n".join(page.extract_text() for page in PdfReader(pdf).pages)
    assert text.lstrip().startswith("Amsterdam")  # the chosen city's name
    assert f"{today.day} {today:%B %Y}" in text
    positions = [text.index(heading) for heading in HEADINGS]
    assert positions == sorted(positions)
    assert text.count("Nothing found for this section.") == len(HEADINGS)
